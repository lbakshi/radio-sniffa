import RoomPlan
import SceneKit
import SwiftUI

func roomBounds(_ room: CapturedRoom) -> SurveyBounds? {
    let corners = room.walls.flatMap { wall in
        [-0.5, 0.5].map { (side: Float) in
            let point = wall.transform * SIMD4(side * wall.dimensions.x, 0, 0, 1)
            return SIMD2(point.x, point.z)
        }
    }
    guard let first = corners.first else { return nil }
    let floor = room.floors.map { $0.transform.columns.3.y }.min()
    let top = room.walls.map { $0.transform.columns.3.y + $0.dimensions.y / 2 }.max()
    return SurveyBounds(lower: corners.reduce(first) { min($0, $1) },
                        upper: corners.reduce(first) { max($0, $1) }, floorY: floor, ceilingY: top)
}

struct RoomPreview: UIViewRepresentable {
    let room: CapturedRoom
    let sources: [Source]
    let movements: [Movement]

    func makeCoordinator() -> WalkCamera { WalkCamera() }

    func makeUIView(context: Context) -> SCNView {
        let view = SCNView()
        view.backgroundColor = UIColor(red: 0.08, green: 0.13, blue: 0.17, alpha: 1)
        view.autoenablesDefaultLighting = true
        view.antialiasingMode = .multisampling4X
        let scene = SCNScene()
        view.scene = scene
        guard let bounds = roomBounds(room) else { return view }
        let center = (bounds.lower + bounds.upper) / 2
        let floorY = room.floors.first?.transform.columns.3.y ??
            (room.walls.map { $0.transform.columns.3.y - $0.dimensions.y / 2 }.min() ?? -1.5)

        for wall in room.walls {
            addBox(to: scene, dimensions: wall.dimensions, transform: wall.transform,
                   color: UIColor(red: 0.39, green: 0.49, blue: 0.51, alpha: 1))
        }
        for object in room.objects {
            addBox(to: scene, dimensions: object.dimensions, transform: object.transform,
                   color: UIColor(red: 0.25, green: 0.41, blue: 0.43, alpha: 1))
        }
        if room.floors.isEmpty {
            let size = bounds.upper - bounds.lower
            let floor = SCNBox(width: CGFloat(size.x), height: 0.04, length: CGFloat(size.y), chamferRadius: 0)
            floor.firstMaterial?.diffuse.contents = UIColor(white: 0.20, alpha: 1)
            let node = SCNNode(geometry: floor)
            node.simdPosition = SIMD3(center.x, floorY - 0.02, center.y)
            scene.rootNode.addChildNode(node)
        } else {
            for floor in room.floors {
                addBox(to: scene, dimensions: floor.dimensions, transform: floor.transform,
                       color: UIColor(white: 0.20, alpha: 1))
            }
        }
        for source in sources { addSource(source, floorY: floorY, to: scene) }
        for movement in movements {
            addSource(movement.earlier, floorY: floorY, to: scene, timeLabel: "early")
            addSource(movement.later, floorY: floorY, to: scene, timeLabel: "late")
            for index in 1..<14 {
                let fraction = Float(index) / 14
                let point = movement.earlier.position + fraction * (movement.later.position - movement.earlier.position)
                let geometry = SCNSphere(radius: 0.035)
                geometry.firstMaterial?.emission.contents = UIColor.systemOrange
                let dot = SCNNode(geometry: geometry)
                dot.simdPosition = SIMD3(point.x, floorY + 0.13, point.y)
                scene.rootNode.addChildNode(dot)
            }
        }

        let camera = context.coordinator
        camera.bounds = bounds
        camera.node.camera = SCNCamera()
        camera.node.camera?.zNear = 0.05
        camera.node.camera?.fieldOfView = 74
        camera.node.simdPosition = SIMD3(center.x, floorY + 1.55, center.y)
        scene.rootNode.addChildNode(camera.node)
        view.pointOfView = camera.node
        let look = UIPanGestureRecognizer(target: camera, action: #selector(WalkCamera.look(_:)))
        look.maximumNumberOfTouches = 1
        view.addGestureRecognizer(look)
        let move = UIPanGestureRecognizer(target: camera, action: #selector(WalkCamera.move(_:)))
        move.minimumNumberOfTouches = 2
        view.addGestureRecognizer(move)
        view.addGestureRecognizer(UIPinchGestureRecognizer(target: camera, action: #selector(WalkCamera.walk(_:))))
        view.accessibilityLabel = "3D room. Drag to look. Drag with two fingers to walk."
        return view
    }

    func updateUIView(_ uiView: SCNView, context: Context) {}

    private func addBox(to scene: SCNScene, dimensions: SIMD3<Float>, transform: simd_float4x4,
                        color: UIColor) {
        let box = SCNBox(width: CGFloat(max(0.04, dimensions.x)),
                         height: CGFloat(max(0.04, dimensions.y)),
                         length: CGFloat(max(0.04, dimensions.z)), chamferRadius: 0)
        box.firstMaterial?.diffuse.contents = color
        let node = SCNNode(geometry: box)
        node.simdTransform = transform
        scene.rootNode.addChildNode(node)
    }

    private func addSource(_ source: Source, floorY: Float, to scene: SCNScene, timeLabel: String? = nil) {
        let hue = CGFloat((Double(source.id) * 0.61803398875).truncatingRemainder(dividingBy: 1))
        let color = timeLabel == nil ? UIColor(hue: hue, saturation: 0.65, brightness: 1, alpha: 1) : .systemOrange
        let ring = SCNTorus(ringRadius: CGFloat(source.radius), pipeRadius: 0.023)
        ring.firstMaterial?.diffuse.contents = color
        ring.firstMaterial?.emission.contents = color
        let ringNode = SCNNode(geometry: ring)
        ringNode.simdPosition = SIMD3(source.position.x, floorY + 0.08, source.position.y)
        scene.rootNode.addChildNode(ringNode)

        let marker = SCNSphere(radius: 0.10)
        marker.firstMaterial?.diffuse.contents = color
        marker.firstMaterial?.emission.contents = color
        let markerNode = SCNNode(geometry: marker)
        let markerY = source.height ?? floorY + 0.86
        markerNode.simdPosition = SIMD3(source.position.x, markerY, source.position.y)
        if let range = source.heightRange {
            let vertical = SCNCylinder(radius: 0.017, height: CGFloat(max(0.04, range.y - range.x)))
            vertical.firstMaterial?.emission.contents = color
            let bar = SCNNode(geometry: vertical)
            bar.simdPosition = SIMD3(source.position.x, (range.x + range.y) / 2, source.position.y)
            scene.rootNode.addChildNode(bar)
        }
        scene.rootNode.addChildNode(markerNode)
        let suffix = timeLabel.map { " · " + $0 } ?? ""
        let altitude = source.height.map { String(format: " · %.1f m high", $0 - floorY) } ?? " · height unknown"
        let label = SCNText(string: String(format: "BLE %d · %.1f m", source.id, source.radius) + suffix + altitude,
                            extrusionDepth: 0)
        label.font = .systemFont(ofSize: 10, weight: .bold)
        label.firstMaterial?.diffuse.contents = color
        label.firstMaterial?.lightingModel = .constant
        let text = SCNNode(geometry: label)
        let (min, max) = text.boundingBox
        text.pivot = SCNMatrix4MakeTranslation((min.x + max.x) / 2, 0, 0)
        text.simdScale = SIMD3(repeating: 0.015)
        text.simdPosition = SIMD3(source.position.x, markerY + 0.18, source.position.y)
        text.constraints = [SCNBillboardConstraint()]
        scene.rootNode.addChildNode(text)
    }
}

final class WalkCamera: NSObject {
    let node = SCNNode()
    var bounds: SurveyBounds?
    private var yaw: Float = 0
    private var pitch: Float = -0.15

    @objc func look(_ gesture: UIPanGestureRecognizer) {
        guard gesture.numberOfTouches == 1 else { return }
        let delta = gesture.translation(in: gesture.view)
        gesture.setTranslation(.zero, in: gesture.view)
        yaw -= Float(delta.x) * 0.008
        pitch = min(1.3, max(-1.3, pitch - Float(delta.y) * 0.008))
        node.simdEulerAngles = SIMD3(pitch, yaw, 0)
    }

    @objc func walk(_ gesture: UIPinchGestureRecognizer) {
        guard gesture.state == .changed, let bounds else { return }
        let distance = Float(log(gesture.scale)) * 2.4
        gesture.scale = 1
        translate(distance, sideways: 0, bounds: bounds)
    }

    @objc func move(_ gesture: UIPanGestureRecognizer) {
        guard gesture.state == .changed, let bounds else { return }
        let delta = gesture.translation(in: gesture.view)
        gesture.setTranslation(.zero, in: gesture.view)
        translate(-Float(delta.y) * 0.012, sideways: Float(delta.x) * 0.012, bounds: bounds)
    }

    private func translate(_ distance: Float, sideways: Float, bounds: SurveyBounds) {
        let forward = SIMD2(-sin(yaw), -cos(yaw))
        let right = SIMD2(cos(yaw), -sin(yaw))
        let position = node.simdPosition
        let next = max(bounds.lower + SIMD2(repeating: 0.12),
                       min(bounds.upper - SIMD2(repeating: 0.12),
                           SIMD2(position.x, position.z) + distance * forward + sideways * right))
        node.simdPosition = SIMD3(next.x, position.y, next.y)
    }
}
