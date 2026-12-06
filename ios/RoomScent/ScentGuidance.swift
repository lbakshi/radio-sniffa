import Foundation
import SceneKit
import SwiftUI
import simd

struct TraceActivity: Sendable {
    let friendly: Float
    let background: Float
    let left: Float
    let right: Float

    var lateral: Float { right - left }
}

struct TraceMotion: Sendable {
    var forward: Float = 0
    var lateral: Float = 0
    var vertical: Float = 0
}

struct ScentSource {
    let position: SIMD2<Float>
    let referenceDBM: Float
    let confidence: Float
    let radius: Float

    init?(origin: Source, readings: [Reading], confidenceLimit: Float = 1) {
        guard !readings.isEmpty else { return nil }
        position = origin.position
        confidence = min(confidenceLimit, ScentReadout.confidence(for: origin.radius))
        radius = max(ScentReadout.dangerRadius, origin.radius)
        let powers = readings.map { hit in
            let distance = simd_distance(origin.position, SIMD2(hit.position.x, hit.position.z))
            return Float(hit.dbm) + 20 * log10(max(0.5, distance))
        }.sorted()
        referenceDBM = powers[powers.count / 2]
    }

    func power(at point: SIMD2<Float>) -> Float {
        referenceDBM - 20 * log10(max(0.5, simd_distance(position, point)))
    }
}

struct ScentReadout: Decodable, Sendable {
    static let dangerRadius: Float = 0.30
    static let tubeThreshold: Float = 2.25
    static func confidence(for radius: Float) -> Float { min(1, max(0.08, 1 - radius / 4)) }
    let leftWeights: [Float]
    let rightWeights: [Float]

    enum CodingKeys: String, CodingKey {
        case leftWeights = "left_weights"
        case rightWeights = "right_weights"
    }

    static func bundled() -> ScentReadout? {
        guard let url = Bundle.main.url(forResource: "FlyAxes", withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let model = try? JSONDecoder().decode(Self.self, from: data),
              model.leftWeights.count == 4, model.rightWeights.count == 4 else { return nil }
        return model
    }

    func activity(targetDBM: Float, background: Float, friendlyConfidence: Float = 1) -> TraceActivity {
        let friendly = friendlyConfidence * min(Float(1), max(Float(0), (targetDBM + 100) / 65))
        let left = friendly * (leftWeights[0] + leftWeights[1]) - background * (leftWeights[2] + leftWeights[3])
        let right = friendly * (rightWeights[0] + rightWeights[1]) - background * (rightWeights[2] + rightWeights[3])
        return TraceActivity(friendly: friendly, background: background, left: left, right: right)
    }

    private static let directions: [SIMD2<Float>] = (0..<36).map { index in
        let angle = Float(index) * 2 * .pi / 36
        return SIMD2(cos(angle), sin(angle))
    }

    static func backgroundActivity(at point: SIMD2<Float>, sources: [ScentSource]) -> Float {
        let edge = exp(Float(-3))
        let stress = sources.reduce(Float.zero) { sum, source in
            let distance = simd_distance(source.position, point) / source.radius
            guard distance < 1 else { return sum }
            let falloff = (exp(-3 * distance * distance) - edge) / (1 - edge)
            let weight = source.confidence * falloff
            return sum + weight * min(1, max(0, (source.power(at: point) + 100) / 60))
        }
        return 1 - exp(-stress)
    }

    func explorationDirection(from point: SIMD2<Float>, ahead: SIMD2<Float>,
                              visited: [SIMD2<Float>], ambient: Float) -> SIMD2<Float> {
        let moment = Self.directions.reduce(SIMD2<Float>.zero) { sum, direction in
            let probe = point + direction * 1.8
            let separation = visited.map { simd_distance(probe, $0) }.min() ?? 1.8
            let novelty = min(1, separation / 1.8)
            let output = activity(targetDBM: -85 + 18 * novelty + 4 * simd_dot(direction, ahead),
                                  background: ambient)
            return sum + direction * (output.left + output.right)
        }
        return simd_length_squared(moment) > 0.0001 ? simd_normalize(moment) : ahead
    }

    /// Decode the first circular moment of the modeled response to virtual smell samples.
    func bearing(from receiver: SIMD2<Float>, forward: SIMD2<Float>, friendly: ScentSource,
                 background: [ScentSource], ambient: Float = 0) -> Float? {
        bearing(from: receiver, forward: forward, background: background, ambient: ambient,
                friendlyConfidence: friendly.confidence, powerAt: friendly.power(at:))
    }

    func bearing(from receiver: SIMD2<Float>, forward: SIMD2<Float>, gradient: SIMD2<Float>,
                 receiverDBM: Float, background: [ScentSource], ambient: Float) -> Float? {
        bearing(from: receiver, forward: forward, background: background, ambient: ambient,
                friendlyConfidence: 1) { receiverDBM + simd_dot(gradient, $0 - receiver) }
    }

    private func bearing(from receiver: SIMD2<Float>, forward: SIMD2<Float>, background: [ScentSource],
                         ambient: Float, friendlyConfidence: Float, powerAt: (SIMD2<Float>) -> Float) -> Float? {
        guard simd_length_squared(forward) >= 0.04 else { return nil }
        let ahead = simd_normalize(forward)
        let right = SIMD2(-ahead.y, ahead.x)
        var attraction = SIMD2<Float>.zero
        var avoidance = SIMD2<Float>.zero
        for direction in Self.directions {
            let point = receiver + ahead * direction.x + right * direction.y
            let friendly = activity(targetDBM: powerAt(point), background: 0,
                                    friendlyConfidence: friendlyConfidence)
            let smoke = activity(targetDBM: -110,
                                 background: min(1, Self.backgroundActivity(at: point, sources: background) + ambient))
            attraction += direction * ((friendly.left + friendly.right) / 2)
            avoidance += direction * ((smoke.left + smoke.right) / 2)
        }
        let pull = simd_length(attraction)
        guard pull / Float(Self.directions.count) > 0.001 else { return nil }
        let push = simd_length(avoidance)
        // Preserve forward progress even when several smoke sources overlap.
        let smokeScale = push > 0 ? min(1, 0.45 * pull / push) : 1
        let moment = attraction + avoidance * smokeScale
        return atan2(moment.y, moment.x)
    }
}

private struct ConnectomeProjection: Decodable {
    struct Node: Decodable {
        let id: String
        let tier: Int
        let kind: String
        let label: String
    }
    struct Edge: Decodable {
        let from: String
        let to: String
        let synapses: Int
        let friendly: Bool
        let background: Bool
    }
    let nodes: [Node]
    let edges: [Edge]

    static let bundled: Self? = {
        guard let file = Bundle.main.url(forResource: "ConnectomeView", withExtension: "json"),
              let data = try? Data(contentsOf: file) else { return nil }
        return try? JSONDecoder().decode(Self.self, from: data)
    }()
}

struct TraceReadout: View {
    let activity: TraceActivity?
    let motion: TraceMotion
    let diagramHeight: CGFloat
    @State private var expanded = false

    var body: some View {
        Button { expanded = true } label: {
            VStack(alignment: .leading, spacing: 4) {
                HStack(spacing: 5) {
                    Text("Connectome").fontWeight(.semibold)
                    Spacer()
                    Image(systemName: "info.circle")
                }
                .foregroundStyle(.white.opacity(0.86))
                graph(showLabels: false).frame(height: diagramHeight)
                HStack(spacing: 4) {
                    Text("DL5").foregroundStyle(.blue)
                    Text("V").foregroundStyle(.red)
                    Spacer()
                    motionMeter(motion.forward)
                    motionMeter(motion.lateral)
                    motionMeter(motion.vertical)
                }
            }
            .font(.system(size: 10, design: .monospaced))
            .padding(7)
            .background(.black.opacity(0.48), in: .rect(cornerRadius: 11))
            .overlay {
                RoundedRectangle(cornerRadius: 11).strokeBorder(.white.opacity(0.16), lineWidth: 1)
                    .allowsHitTesting(false)
            }
        }
        .buttonStyle(.plain)
        .accessibilityLabel("FlyWire connectome")
        .accessibilityHint("Opens neuron labels and the activity legend")
        .accessibilityIdentifier("overlay.connectome")
        .sheet(isPresented: $expanded) {
            NavigationStack {
                ScrollView {
                    VStack(alignment: .leading, spacing: 14) {
                        graph(showLabels: true).frame(height: 240)
                        Label("Blue · friendly DL5 input", systemImage: "circle.fill").foregroundStyle(.blue)
                        Label("Red · background V input", systemImage: "circle.fill").foregroundStyle(.red)
                        Label("White · DNg02 output and measured forward, lateral, and vertical motion", systemImage: "circle.fill")
                        Text("The 3D chevron turns according to right minus left DNg02 model output.")
                        Text("Selected FlyWire FAFB v783 neurons and observed synapses. Brightness shows this model’s inputs and readouts.")
                            .font(.footnote).foregroundStyle(.secondary)
                    }
                    .padding()
                }
                .navigationTitle("FlyWire connectome")
                .navigationBarTitleDisplayMode(.inline)
                .toolbar { ToolbarItem(placement: .confirmationAction) { Button("Done") { expanded = false } } }
            }
        }
    }

    private func graph(showLabels: Bool) -> some View {
        Canvas { context, size in
            guard let graph = ConnectomeProjection.bundled else {
                context.draw(Text("Connectome graph unavailable"), at: CGPoint(x: size.width / 2, y: size.height / 2))
                return
            }
            let groups = Dictionary(grouping: graph.nodes, by: \.tier)
            let margin: CGFloat = showLabels ? 38 : 9
            var positions: [String: CGPoint] = [:]
            for (tier, group) in groups {
                let x = margin + (size.width - 2 * margin) * CGFloat(tier) / 4
                for (index, node) in group.enumerated() {
                    let y = size.height * CGFloat(index + 1) / CGFloat(group.count + 1)
                    positions[node.id] = CGPoint(x: x, y: y)
                }
            }
            for edge in graph.edges {
                guard let a = positions[edge.from], let b = positions[edge.to] else { continue }
                let mid = (a.x + b.x) * 0.5
                var path = Path()
                path.move(to: a)
                path.addCurve(to: b, control1: CGPoint(x: mid, y: a.y), control2: CGPoint(x: mid, y: b.y))
                let friendly = edge.friendly ? Double(activity?.friendly ?? 0) : 0
                let background = edge.background ? Double(activity?.background ?? 0) : 0
                let color: Color = edge.friendly && edge.background ? .white : edge.friendly ? .blue : .red
                let width = min(3, 0.55 + log2(Double(max(1, edge.synapses))) * 0.22)
                context.stroke(path, with: .color(color.opacity(0.27 + 0.68 * max(friendly, background))), lineWidth: width)
            }
            let speed = min(1, Double(hypot(motion.forward, motion.lateral) + abs(motion.vertical)))
            for node in graph.nodes {
                guard let position = positions[node.id] else { continue }
                let color: Color = node.kind == "friendly" ? .blue : node.kind == "background" ? .red : .white
                let wing = node.kind == "left" || node.kind == "right"
                let output = node.kind == "left" ? activity?.left : activity?.right
                let level = wing ? max(speed, Double(min(1, abs(output ?? 0)))) : 0
                let half: CGFloat = wing ? 3.5 + 3 * level : 2.7
                let dot = CGRect(x: position.x - half, y: position.y - half, width: 2 * half, height: 2 * half)
                if wing && level > 0.1 {
                    context.fill(Path(ellipseIn: dot.insetBy(dx: -3, dy: -3)), with: .color(.white.opacity(level * 0.38)))
                }
                context.fill(Path(ellipseIn: dot), with: .color(color.opacity(wing ? 0.59 + 0.41 * level : 0.88)))
                if showLabels {
                    context.draw(Text(node.label).font(.system(size: 8)).foregroundStyle(color),
                        at: CGPoint(x: position.x, y: position.y + 10), anchor: .top)
                }
            }
        }
    }

    private func motionMeter(_ speed: Float) -> some View {
        let flare = Double(min(1, max(0, (abs(speed) - 0.04) / 0.65)))
        return Capsule()
            .fill(.white.opacity(0.25 + 0.75 * flare))
            .frame(width: 3, height: 4 + 9 * flare)
            .frame(width: 12, height: 14, alignment: .bottom)
    }
}

struct ScentArrow: UIViewRepresentable {
    let bearing: Float?
    var exploring = false

    final class Coordinator {
        let arrow = SCNNode()
        var lastBearing: Float?
        var lastExploring = false
    }

    func makeCoordinator() -> Coordinator { Coordinator() }

    func makeUIView(context: Context) -> SCNView {
        let view = SCNView()
        let scene = SCNScene()
        view.scene = scene
        view.backgroundColor = .clear
        view.isUserInteractionEnabled = false
        view.antialiasingMode = .multisampling2X

        let camera = SCNNode()
        camera.camera = SCNCamera()
        camera.camera?.fieldOfView = 42
        camera.position = SCNVector3(0, 2.4, 3.2)
        camera.look(at: SCNVector3Zero)
        scene.rootNode.addChildNode(camera)
        view.pointOfView = camera

        let arrow = context.coordinator.arrow
        arrow.opacity = 0
        let material = SCNMaterial()
        material.diffuse.contents = UIColor.systemBlue
        material.emission.contents = UIColor(red: 0.03, green: 0.12, blue: 0.35, alpha: 1)
        // Lay the extrusion flat with its tip pointing along the scene's forward axis.
        let profile = UIBezierPath()
        profile.move(to: CGPoint(x: -0.89, y: -0.18))
        profile.addLine(to: CGPoint(x: 0, y: 0.55))
        profile.addLine(to: CGPoint(x: 0.89, y: -0.18))
        profile.addLine(to: CGPoint(x: 0.68, y: -0.47))
        profile.addLine(to: CGPoint(x: 0, y: -0.02))
        profile.addLine(to: CGPoint(x: -0.68, y: -0.47))
        profile.close()
        let solid = SCNShape(path: profile, extrusionDepth: 0.19)
        solid.chamferRadius = 0.022
        solid.materials = [material]
        let chevron = SCNNode(geometry: solid)
        chevron.eulerAngles.x = -.pi / 2
        arrow.addChildNode(chevron)
        scene.rootNode.addChildNode(arrow)
        view.autoenablesDefaultLighting = true
        return view
    }

    func updateUIView(_ view: SCNView, context: Context) {
        let coordinator = context.coordinator
        guard coordinator.lastBearing != bearing || coordinator.lastExploring != exploring else { return }
        coordinator.lastBearing = bearing
        coordinator.lastExploring = exploring
        SCNTransaction.begin()
        SCNTransaction.animationDuration = 0.065
        if let bearing {
            // Follow the shortest arc even when the signed bearing crosses ±π.
            let yaw = coordinator.arrow.eulerAngles.y
            let delta = -bearing - yaw
            coordinator.arrow.eulerAngles.y = yaw + atan2(sin(delta), cos(delta))
        }
        coordinator.arrow.opacity = bearing == nil ? 0 : (exploring ? 0.45 : 1)
        SCNTransaction.commit()
    }
}
