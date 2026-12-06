import ARKit
import CoreGraphics
import ImageIO
import SwiftUI
import simd

struct LiveSplat: Sendable {
    let position: SIMD3<Float>
    let palette: Int
}

struct LiveSplatSnapshot: Sendable {
    let points: [LiveSplat]
    let total: Int
}

struct LiveSurveyEvidence: Codable, Sendable {
    let seconds: Double
    let cameraPosition: SIMD3<Float>?
    let gaussians: Int
    let signalIDs: Int
    let readings: Int
    let provisionalOrigins: [Source]
}

/// Incremental, LiDAR-seeded preview in ARKit's metric frame.
actor LiveSplatCloud {
    private let capacity = 60_000
    private var cells: [SIMD3<Int>: LiveSplat] = [:]

    private func snapshot() -> LiveSplatSnapshot {
        let strideBy = max(1, (cells.count + 4_999) / 5_000)
        let points = cells.values.enumerated().compactMap { index, point in
            index % strideBy == 0 ? point : nil
        }
        return LiveSplatSnapshot(points: points, total: cells.count)
    }

    func append(_ frame: SurfaceFrame) -> LiveSplatSnapshot {
        guard cells.count < capacity,
              let width = frame.depthWidth, let height = frame.depthHeight,
              let depth = frame.depthMetersFloat32LE, depth.count == width * height * 4,
              let source = CGImageSourceCreateWithData(frame.jpeg as CFData, nil),
              let image = CGImageSourceCreateImageAtIndex(source, 0, nil) else {
            return snapshot()
        }
        var rgba = [UInt8](repeating: 0, count: width * height * 4)
        let valid = rgba.withUnsafeMutableBytes { bytes -> Bool in
            guard let context = CGContext(data: bytes.baseAddress, width: width, height: height,
                bitsPerComponent: 8, bytesPerRow: width * 4, space: CGColorSpaceCreateDeviceRGB(),
                bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue) else { return false }
            context.interpolationQuality = .low
            context.draw(image, in: CGRect(x: 0, y: 0, width: width, height: height))
            return true
        }
        guard valid else { return snapshot() }
        let sx = Float(frame.imageWidth) / Float(width)
        let sy = Float(frame.imageHeight) / Float(height)
        let k = frame.intrinsics
        let pose = frame.cameraToWorld
        let transform = simd_float4x4(columns: (
            SIMD4(pose[0], pose[1], pose[2], pose[3]), SIMD4(pose[4], pose[5], pose[6], pose[7]),
            SIMD4(pose[8], pose[9], pose[10], pose[11]), SIMD4(pose[12], pose[13], pose[14], pose[15])
        ))
        let spacing = cells.count < 2_000 ? 7 : 9
        depth.withUnsafeBytes { bytes in
            for v in stride(from: spacing / 2, to: height, by: spacing) {
                for u in stride(from: spacing / 2, to: width, by: spacing) {
                    if cells.count == capacity { return }
                    let index = v * width + u
                    if let confidence = frame.confidenceUInt8, confidence.count == width * height,
                       confidence[index] < 1 { continue }
                    if let mask = frame.personMaskUInt8, let mw = frame.personMaskWidth,
                       let mh = frame.personMaskHeight, mask.count == mw * mh,
                       mask[v * mh / height * mw + u * mw / width] != 0 { continue }
                    let d = bytes.loadUnaligned(fromByteOffset: index * 4, as: Float.self)
                    guard d.isFinite, (0.20...5.5).contains(d) else { continue }
                    let p = transform * SIMD4((Float(u) * sx - k[6]) * d / k[0],
                                              -(Float(v) * sy - k[7]) * d / k[4], -d, 1)
                    let world = SIMD3(p.x, p.y, p.z)
                    let voxel = SIMD3<Int>(Int(floor(world.x / 0.10)), Int(floor(world.y / 0.10)),
                                           Int(floor(world.z / 0.10)))
                    let i = index * 4
                    let palette = Int(rgba[i] >> 6) * 16 + Int(rgba[i + 1] >> 6) * 4 + Int(rgba[i + 2] >> 6)
                    cells[voxel] = LiveSplat(position: world, palette: palette)
                }
            }
        }
        return snapshot()
    }
}

enum MiniMapLayer: String, CaseIterable, Identifiable {
    case lidar = "LiDAR", gaussian = "Splat", none = "None"
    var id: Self { self }
}

struct NavigationLayers: View {
    let camera: ARCamera
    let orientation: UIInterfaceOrientation
    let path: [SIMD3<Float>]
    let origins: [Source]
    let confirmedDangerIDs: Set<Int>
    let target: Int?
    let showPath: Bool
    let showPheromones: Bool

    var body: some View {
        Canvas { context, size in
            let view = camera.viewMatrix(for: orientation)
            let projection = camera.projectionMatrix(for: orientation, viewportSize: size, zNear: 0.06, zFar: 60)
            let matrix = projection * view
            func project(_ position: SIMD3<Float>) -> (point: CGPoint, distance: Float)? {
                let clip = matrix * SIMD4(position.x, position.y, position.z, 1)
                guard clip.w > 0.06 else { return nil }
                let x = CGFloat(clip.x / clip.w)
                let y = CGFloat(clip.y / clip.w)
                return (CGPoint(x: (1 + x) * size.width / 2, y: (1 - y) * size.height / 2), clip.w)
            }
            let viewport = CGRect(origin: .zero, size: size).insetBy(dx: -42, dy: -42)
            if showPath {
                var trail = Path()
                var connected = false
                for position in path {
                    guard let p = project(position - SIMD3(0, 1.15, 0)) else { connected = false; continue }
                    if connected { trail.addLine(to: p.point) } else { trail.move(to: p.point) }
                    connected = true
                }
                context.stroke(trail, with: .color(.mint), style: StrokeStyle(lineWidth: 2, lineCap: .round))
            }
            if showPheromones {
                let orbHeight = camera.transform.columns.3.y - 1.524
                for origin in origins {
                    let point = SIMD3(origin.position.x, orbHeight, origin.position.y)
                    guard let marker = project(point) else { continue }
                    let friendly = origin.id == target
                    let confidence = Double(ScentReadout.confidence(for: origin.radius))
                    let opacity = min(friendly || confirmedDangerIDs.contains(origin.id) ? 1 : 0.35,
                                      0.10 + 0.90 * confidence / 0.875)
                    if friendly {
                        let top = point + SIMD3<Float>(0, 1.8288, 0)
                        let right = view.columns
                        let horizontal = SIMD3<Float>(right.0.x, 0, right.2.x)
                        let flagOffset = simd_length_squared(horizontal) > 0.01
                            ? 0.85 * simd_normalize(horizontal) : SIMD3<Float>(0.85, 0, 0)
                        guard let tip = project(top + flagOffset - SIMD3(0, 0.29, 0))?.point,
                              let peak = project(top)?.point,
                              let lower = project(top - SIMD3(0, 0.58, 0))?.point else { continue }
                        var flag = Path()
                        flag.move(to: peak)
                        flag.addLine(to: tip)
                        flag.addLine(to: lower)
                        flag.closeSubpath()
                        var pole = Path()
                        pole.move(to: marker.point)
                        pole.addLine(to: peak)
                        context.stroke(pole, with: .color(.blue.opacity(opacity)),
                                       style: StrokeStyle(lineWidth: 3, lineCap: .round))
                        context.fill(flag, with: .color(.blue.opacity(opacity)))
                        continue
                    }
                    guard viewport.contains(marker.point) else { continue }
                    let radius = min(18, max(5, size.width * 0.022 / CGFloat(marker.distance)))
                    let rect = CGRect(x: marker.point.x - radius, y: marker.point.y - radius,
                                      width: radius * 2, height: radius * 2)
                    let highlight = Color(red: 1, green: 0.42, blue: 0.34)
                    let edge = Color.red
                    if let foot = project(point - SIMD3(0, 0.30, 0))?.point {
                        var stem = Path()
                        stem.move(to: marker.point)
                        stem.addLine(to: foot)
                        context.stroke(stem, with: .color(edge.opacity(opacity)),
                                       style: StrokeStyle(lineWidth: 1.6, lineCap: .round))
                    }
                    context.fill(Path(ellipseIn: rect), with: .radialGradient(
                        Gradient(colors: [highlight.opacity(opacity), edge.opacity(opacity)]),
                        center: CGPoint(x: marker.point.x - radius * 0.3, y: marker.point.y - radius * 0.3),
                        startRadius: 0, endRadius: radius * 1.4))
                }
            }
        }
        .allowsHitTesting(false)
        .accessibilityHidden(true)
    }

}

struct WorldMiniMap: View {
    let layer: MiniMapLayer
    let points: [LiveSplat]
    var body: some View {
        Canvas { context, size in
            guard !points.isEmpty else { return }
            let projected = points.map { point -> (SIMD2<Float>, Float, Int) in
                let p = point.position
                let screen = SIMD2((p.x - p.z) * 0.707, (p.x + p.z) * 0.4 - p.y * 0.82)
                return (screen, (p.x + p.z) * 0.58 + p.y * 0.57, point.palette)
            }
            let lower = projected.reduce(SIMD2<Float>(repeating: .infinity)) { min($0, $1.0) }
            let upper = projected.reduce(SIMD2<Float>(repeating: -.infinity)) { max($0, $1.0) }
            let extent = max(upper - lower, SIMD2<Float>(repeating: 0.25))
            let scale = min((size.width - 14) / CGFloat(extent.x), (size.height - 14) / CGFloat(extent.y))
            let center = (lower + upper) / 2
            let visible = projected.map { point, depth, palette in
                (CGPoint(x: size.width / 2 + CGFloat(point.x - center.x) * scale,
                         y: size.height / 2 + CGFloat(point.y - center.y) * scale), depth, palette)
            }
            if layer == .lidar {
                var dots = Path()
                for (pixel, _, _) in visible {
                    dots.addEllipse(in: CGRect(x: pixel.x - 0.8, y: pixel.y - 0.8, width: 1.6, height: 1.6))
                }
                context.fill(dots, with: .color(.cyan.opacity(0.8)))
            } else {
                let stamps = Self.stamps.map { context.resolve(Image(uiImage: $0)) }
                for (pixel, _, palette) in visible.sorted(by: { $0.1 < $1.1 }) {
                    let radius = min(4, max(1.3, scale * 0.08))
                    context.draw(stamps[palette], in: CGRect(x: pixel.x - radius, y: pixel.y - radius,
                                                             width: radius * 2, height: radius * 2))
                }
            }
        }
        .background(Color(red: 0.03, green: 0.06, blue: 0.09))
        .clipShape(.rect(cornerRadius: 9))
        .accessibilityLabel("\(layer.rawValue) minimap")
        .accessibilityIdentifier("world.minimap")
    }

    private static let stamps: [UIImage] = (0..<64).map { (index: Int) -> UIImage in
        let levels: [Int] = [index / 16, (index / 4) % 4, index % 4]
        let rgb: [CGFloat] = levels.map { CGFloat(32 + 64 * $0) / CGFloat(255) }
        let format = UIGraphicsImageRendererFormat()
        format.scale = 1
        return UIGraphicsImageRenderer(size: CGSize(width: 32, height: 32), format: format).image { image in
            let stops: [CGFloat] = [0, 0.33, 0.67, 1]
            let opacities: [CGFloat] = [0.90, 0.55, 0.12, 0]
            let colors: [CGFloat] = opacities.flatMap { rgb + [$0] }
            if let gradient = CGGradient(colorSpace: CGColorSpaceCreateDeviceRGB(), colorComponents: colors,
                                         locations: stops, count: stops.count) {
                let center = CGPoint(x: 16, y: 16)
                image.cgContext.drawRadialGradient(gradient, startCenter: center, startRadius: 0,
                                                   endCenter: center, endRadius: 16, options: [])
            }
        }
    }
}
