import ARKit
import CoreImage

struct SurfaceFrame: Encodable, Sendable {
    let seconds: Double
    let cameraToWorld: [Float]
    let intrinsics: [Float]
    let imageWidth: Int
    let imageHeight: Int
    let jpeg: Data
    let depthWidth: Int?
    let depthHeight: Int?
    let depthMetersFloat32LE: Data?
    let confidenceUInt8: Data?
    let personMaskWidth: Int?
    let personMaskHeight: Int?
    let personMaskUInt8: Data?

    init?(frame: ARFrame, seconds: Double, context: CIContext) {
        let image = CIImage(cvPixelBuffer: frame.capturedImage)
        let scale = min(1, 960 / image.extent.width)
        let reduced = image.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
        guard let bytes = context.jpegRepresentation(
            of: reduced, colorSpace: CGColorSpaceCreateDeviceRGB(),
            options: [CIImageRepresentationOption(rawValue: "kCGImageDestinationLossyCompressionQuality"): 0.75]
        ) else { return nil }
        jpeg = bytes
        self.seconds = seconds
        imageWidth = Int(reduced.extent.integral.width)
        imageHeight = Int(reduced.extent.integral.height)
        let pose = frame.camera.transform.columns
        cameraToWorld = [pose.0, pose.1, pose.2, pose.3].flatMap { [$0.x, $0.y, $0.z, $0.w] }
        let k = frame.camera.intrinsics.columns
        let sx = Float(imageWidth) / Float(image.extent.width)
        let sy = Float(imageHeight) / Float(image.extent.height)
        intrinsics = [k.0.x * sx, k.0.y * sy, k.0.z,
                      k.1.x * sx, k.1.y * sy, k.1.z,
                      k.2.x * sx, k.2.y * sy, k.2.z]

        let mask = frame.segmentationBuffer
        personMaskWidth = mask.map(CVPixelBufferGetWidth)
        personMaskHeight = mask.map(CVPixelBufferGetHeight)
        personMaskUInt8 = mask.flatMap { Self.pack($0, bytesPerPixel: 1) }

        if let depth = frame.sceneDepth ?? frame.smoothedSceneDepth {
            depthWidth = CVPixelBufferGetWidth(depth.depthMap)
            depthHeight = CVPixelBufferGetHeight(depth.depthMap)
            depthMetersFloat32LE = Self.pack(depth.depthMap, bytesPerPixel: 4)
            confidenceUInt8 = depth.confidenceMap.flatMap { Self.pack($0, bytesPerPixel: 1) }
        } else {
            depthWidth = nil
            depthHeight = nil
            depthMetersFloat32LE = nil
            confidenceUInt8 = nil
        }
    }

    private static func pack(_ buffer: CVPixelBuffer, bytesPerPixel: Int) -> Data? {
        guard CVPixelBufferLockBaseAddress(buffer, .readOnly) == kCVReturnSuccess else { return nil }
        defer { CVPixelBufferUnlockBaseAddress(buffer, .readOnly) }
        guard let base = CVPixelBufferGetBaseAddress(buffer) else { return nil }
        let width = CVPixelBufferGetWidth(buffer) * bytesPerPixel
        let stride = CVPixelBufferGetBytesPerRow(buffer)
        let height = CVPixelBufferGetHeight(buffer)
        var result = Data(capacity: width * height)
        for row in 0..<height {
            result.append(base.advanced(by: row * stride).assumingMemoryBound(to: UInt8.self), count: width)
        }
        return result
    }
}

// Stream the export so longer walks do not accumulate image and depth buffers in memory.
final class SurfaceWriter {
    let url: URL
    private let handle: FileHandle
    private let encoder = JSONEncoder()
    private(set) var count = 0
    private(set) var depthCount = 0
    private(set) var peopleMaskCount = 0

    init(folder: URL) throws {
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        url = folder.appending(path: "RoomSurfaces.json")
        try Data("""
            {"version":2,"coordinateFrame":"ARKit world meters, Y up, column-major matrices; native sensor image orientation","frames":[
            """.utf8).write(to: url, options: .atomic)
        handle = try FileHandle(forWritingTo: url)
        try handle.seekToEnd()
    }

    func append(_ frame: SurfaceFrame) throws {
        var data = try encoder.encode(frame)
        if count > 0 { data.insert(UInt8(ascii: ","), at: 0) }
        try handle.write(contentsOf: data)
        count += 1
        depthCount += frame.depthMetersFloat32LE == nil ? 0 : 1
        peopleMaskCount += frame.personMaskUInt8 == nil ? 0 : 1
    }

    func finish() throws {
        try handle.write(contentsOf: Data("]}".utf8))
        try handle.close()
    }

    deinit { try? handle.close() }
}

func writeRoomMesh(from anchors: [ARAnchor], to url: URL) throws -> Bool {
    let meshes = anchors.compactMap { $0 as? ARMeshAnchor }
    guard !meshes.isEmpty else { return false }
    var obj = "# ARKit world coordinates, meters, Y up\n"
    var vertexOffset = 1
    for mesh in meshes {
        let geometry = mesh.geometry
        let vertices = geometry.vertices
        var part = ""
        for index in 0..<vertices.count {
            let bytes = vertices.buffer.contents().advanced(by: vertices.offset + index * vertices.stride)
            let x = bytes.loadUnaligned(fromByteOffset: 0, as: Float.self)
            let y = bytes.loadUnaligned(fromByteOffset: 4, as: Float.self)
            let z = bytes.loadUnaligned(fromByteOffset: 8, as: Float.self)
            let world = mesh.transform * SIMD4(x, y, z, 1)
            part += "v \(world.x) \(world.y) \(world.z)\n"
        }
        let faces = geometry.faces
        guard faces.indexCountPerPrimitive == 3,
              faces.bytesPerIndex == 2 || faces.bytesPerIndex == 4 else { continue }
        let buffer = faces.buffer.contents()
        for triangle in 0..<faces.count {
            let indices = (0..<3).map { corner in
                let offset = (triangle * 3 + corner) * faces.bytesPerIndex
                if faces.bytesPerIndex == 2 {
                    return Int(buffer.loadUnaligned(fromByteOffset: offset, as: UInt16.self)) + vertexOffset
                }
                return Int(buffer.loadUnaligned(fromByteOffset: offset, as: UInt32.self)) + vertexOffset
            }
            part += "f \(indices[0]) \(indices[1]) \(indices[2])\n"
        }
        obj += part
        vertexOffset += vertices.count
    }
    guard vertexOffset > 1 else { return false }
    try obj.write(to: url, atomically: true, encoding: .utf8)
    return true
}
