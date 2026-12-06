import ARKit
import AVFoundation
import CoreBluetooth
import CoreImage
import RoomPlan
import SceneKit
import SwiftUI

@main
struct RoomScentApp: App {
    var body: some Scene {
        WindowGroup { SurveyView() }
    }
}

struct MeterReading: Identifiable {
    let id: Int
    let dbm: Int
    let at: Double
}

@MainActor
final class Survey: NSObject, ObservableObject, RoomCaptureSessionDelegate, @preconcurrency CBCentralManagerDelegate {
    enum Phase { case ready, collecting, processing, preview }
    @Published var phase = Phase.ready
    @Published var strongest: [MeterReading] = []
    @Published var notice = ""
    @Published var bluetoothStatus = "Bluetooth starting"
    @Published var room: CapturedRoom?
    @Published var sources: [Source] = []
    @Published var movements: [Movement] = []
    @Published var exports: [URL] = []
    @Published var surfaceFrameCount = 0
    @Published private(set) var depthFrameCount = 0
    @Published var liveSplats: [LiveSplat] = []
    @Published var liveGaussianCount = 0
    @Published var livePath: [SIMD3<Float>] = []
    @Published var liveOrigins: [Source] = []
    private var targetGradient: SIMD2<Float>?
    var confirmedDangerIDs: Set<Int> {
        Set(tracks.values.compactMap { $0.stationary ? $0.certainty.displayed?.id : nil })
    }

    @Published var liveSignalCount = 0
    @Published var liveReadingCount = 0
    @Published var guideTarget: Int?
    @Published private(set) var seeedStatus = "Find Seeed"
    @Published private(set) var lookingForSeeed = false
    @Published private(set) var seeedIdentified = false
    @Published var nearbyTargets: [MeterReading] = []
    @Published private(set) var rememberedBeacon = UserDefaults.standard.string(forKey: "RoomScent.SeeedUUID")
    private static let seeedService = CBUUID(string: "7B6864FA-8ED7-4D7B-A2F3-A729EAC0293A")
    private var seeedSearchTimeout: Task<Void, Never>?
    private var lastSeeedAdvertisement: Double?
    @Published private(set) var seeedProbeResult = ""
    private var seeedProbeSamples: [Int]?
    private let scentReadout = ScentReadout.bundled()
    private var liveCloud = LiveSplatCloud()
    private var liveCloudTask: Task<Void, Never>?
    private var liveFitTask: Task<Void, Never>?
    private var nextEvidenceSnapshot = 0.0
    private var recentPositioned: [Int: [Reading]] = [:]
    private var lastFitAttempt: [Int: Double] = [:]
    private struct PeripheralTrack {
        var certainty = SourceCertainty()
        var latestFit: Source?
        var stationary = false
        var anchoredSmoke: ScentSource?
    }

    private var tracks: [UUID: PeripheralTrack] = [:]
    private var peerOrder: [UUID] = []
    private var nextMaintenance = 0.0

    private func track(for id: Int) -> PeripheralTrack? {
        guard peerOrder.indices.contains(id - 1) else { return nil }
        return tracks[peerOrder[id - 1]]
    }
    private let liveSampleWindow = 24.0
    private let targetSampleWindow = 45.0
    private var targetLastSupported: Double?
    private var liveEvidence: [LiveSurveyEvidence] = []
    private let surfaceContext = CIContext()
    private var surfaceWriter: SurfaceWriter?
    private var surveyFolder: URL?
    private var meshURL: URL?
    private var surfacesURL: URL?
    private var captureIssue: String?
    private var lastSurfaceTimestamp = -Double.infinity
    private var retriedDepthConfiguration = false
    let arSession = ARSession()
    @Published private(set) var cameraReady = false
    @Published private(set) var isTracing = true
    private var explorationAnchor: SIMD2<Float>?
    private var explorationHeading: SIMD2<Float>?
    private var exploredPositions: [SIMD2<Float>] = []
    var explorationBearing: Float? {
        guard let camera = navigationCamera else {
            guard let output = scentReadout?.explorationDirection(from: .zero, ahead: [1, 0],
                                                                  visited: [], ambient: ambientStress(excluding: guideTarget))
            else { return nil }
            return atan2(output.y, output.x)
        }
        let ahead = SIMD2(-camera.transform.columns.2.x, -camera.transform.columns.2.z)
        guard let heading = explorationHeading, simd_length_squared(ahead) > 0.04 else { return 0 }
        let right = SIMD2(-ahead.y, ahead.x)
        return atan2(simd_dot(heading, right), simd_dot(heading, ahead))
    }
    var anchoredSmokeCount: Int {
        liveOrigins.filter { $0.id != guideTarget && track(for: $0.id)?.stationary == true &&
            $0.radius <= ScentReadout.tubeThreshold }.count
    }

    @Published private(set) var navigationCamera: ARCamera?
    @Published private(set) var interfaceOrientation: UIInterfaceOrientation = .portrait
    var worldReady: Bool { depthFrameCount >= 3 && liveGaussianCount > 0 && liveReadingCount > 0 }
    @Published private(set) var traceActivity: TraceActivity?
    var displayedTraceActivity: TraceActivity? {
        guard isTracing else { return nil }
        return traceActivity ?? scentReadout?.activity(targetDBM: -110, background: ambientStress(excluding: guideTarget))
    }
    @Published private(set) var traceMotion = TraceMotion()
    var traceBearing: Float? {
        guard isTracing, traceActivity != nil, let navigationCamera, let scentReadout,
              let guideTarget
        else { return nil }
        let transform = navigationCamera.transform
        let receiver = SIMD2(transform.columns.3.x, transform.columns.3.z)
        let ahead = SIMD2(-transform.columns.2.x, -transform.columns.2.z)
        let background = backgroundSources(excluding: guideTarget)
        let ambient = ambientStress(excluding: guideTarget)
        if let target = track(for: guideTarget)?.latestFit,
           let friendly = ScentSource(origin: target, readings: recentPositioned[guideTarget] ?? []) {
            return scentReadout.bearing(from: receiver, forward: ahead, friendly: friendly,
                                        background: background, ambient: ambient)
        }
        guard let targetGradient, let reading = latest[guideTarget] else { return nil }
        return scentReadout.bearing(from: receiver, forward: ahead, gradient: targetGradient,
                                    receiverDBM: Float(reading.dbm), background: background, ambient: ambient)
    }

    private func ambientStress(excluding target: Int?) -> Float {
        let total = latest.values.reduce(Float.zero) { sum, reading in
            guard reading.id != target, track(for: reading.id)?.stationary != true else { return sum }
            return sum + min(1, max(0.02, Float(reading.dbm + 110) / 90))
        }
        return 0.08 * (1 - exp(-total / 8))
    }
    private func backgroundSources(excluding target: Int) -> [ScentSource] {
        let anchored = tracks.values.compactMap { track in
            track.certainty.displayed?.id != target ? track.anchoredSmoke : nil
        }
        return anchored + nearbyTargets.compactMap { reading in
            guard reading.id != target, let track = track(for: reading.id), track.anchoredSmoke == nil,
                  let origin = track.latestFit else { return nil }
            return ScentSource(origin: origin, readings: recentPositioned[reading.id] ?? [],
                               confidenceLimit: track.stationary ? 1 : 0.15)
        }
    }
    @Published private(set) var measuredFloor: Float?
    private var previousTracePose: (time: Double, position: SIMD3<Float>)?
    private var strongestPositioned: [Int: Reading] = [:]
    private var sawCameraFrame = false
    private var resetWhenSaved = false
    private var capture: RoomCaptureSession?
    private var openingCamera = false
    private var lastTraceActivity = -Double.infinity
    private var central: CBCentralManager?
    private var readings: [Reading] = []
    private var signals: [UUID: Int] = [:]
    private var latest: [Int: MeterReading] = [:]
    private var lastLogged: [Int: Double] = [:]
    private var timer: Timer?
    private var started = 0.0

    override init() { super.init() }
    nonisolated init?(coder: NSCoder) { return nil }
    nonisolated func encode(with coder: NSCoder) {}

    func openCamera() async {
        guard !cameraReady, !openingCamera else { return }
        openingCamera = true
        defer { openingCamera = false }
        guard ARWorldTrackingConfiguration.isSupported else {
            notice = "ARKit requires a physical iPhone."
            return
        }
        guard await AVCaptureDevice.requestAccess(for: .video) else {
            notice = "Allow Camera access in Settings."
            return
        }
        let config = ARWorldTrackingConfiguration()
        arSession.run(config)
        cameraReady = true
        findSeeed()
        timer = Timer.scheduledTimer(withTimeInterval: 1.0 / 30, repeats: true) { [weak self] _ in
            Task { @MainActor [weak self] in
                guard let self else { return }
                self.refreshNavigationCamera()
                let now = ProcessInfo.processInfo.systemUptime
                guard now >= self.nextMaintenance else { return }
                self.nextMaintenance = now + 0.125
                self.refreshMeter()
                self.captureSurfaceFrame()
                self.refreshLiveEvidence()
                self.expireTraceActivity()
            }
        }
    }

    private func refreshNavigationCamera() {
        let now = ProcessInfo.processInfo.systemUptime
        guard let frame = arSession.currentFrame, abs(now - frame.timestamp) < 0.3,
              case .normal = frame.camera.trackingState else {
            if navigationCamera != nil {
                navigationCamera = nil
                previousTracePose = nil
                traceMotion = TraceMotion()
            }
            return
        }
        if let orientation = UIApplication.shared.connectedScenes.compactMap({ ($0 as? UIWindowScene)?.interfaceOrientation }).first,
           orientation != .unknown, interfaceOrientation != orientation {
            interfaceOrientation = orientation
        }
        navigationCamera = frame.camera
        if !sawCameraFrame {
            sawCameraFrame = true
            print("ROOM_SCENT camera live: \(frame.camera.imageResolution.width)x\(frame.camera.imageResolution.height)")
        }
        let p = frame.camera.transform.columns.3
        let position = SIMD3(p.x, p.y, p.z)
        let receiver = SIMD2(p.x, p.z)
        let ahead = SIMD2(-frame.camera.transform.columns.2.x, -frame.camera.transform.columns.2.z)
        if isTracing, simd_length_squared(ahead) > 0.04,
           explorationAnchor.map({ simd_distance($0, receiver) >= 1 }) ?? true {
            explorationAnchor = receiver
            exploredPositions.append(receiver)
            if exploredPositions.count > 48 { exploredPositions.removeFirst() }
            explorationHeading = scentReadout?.explorationDirection(from: receiver, ahead: simd_normalize(ahead),
                                                                     visited: exploredPositions, ambient: ambientStress(excluding: guideTarget))
        }
        if let previous = previousTracePose {
            let interval = frame.timestamp - previous.time
            if interval > 0, interval < 0.5 {
                let delta = position - previous.position
                if simd_length(delta) < 0.65 {
                    let field = delta / Float(interval)
                    let local = frame.camera.viewMatrix(for: interfaceOrientation) * SIMD4(field.x, field.y, field.z, 0)
                    traceMotion = TraceMotion(forward: 0.62 * traceMotion.forward - 0.38 * local.z,
                        lateral: 0.62 * traceMotion.lateral + 0.38 * local.x,
                        vertical: 0.62 * traceMotion.vertical + 0.38 * field.y)
                }
            }
        }
        previousTracePose = (frame.timestamp, position)
    }

    private func beginRadioIfNeeded() {
        // Keep the phone in the central role. Only remote peripherals enter the scent field.
        if central == nil { central = CBCentralManager(delegate: self, queue: nil) }
        updateBluetooth()
    }

    func toggleTracing() {
        isTracing.toggle()
        traceActivity = nil
        traceMotion = TraceMotion()
        previousTracePose = nil
        if isTracing {
            explorationAnchor = nil
        explorationHeading = nil
        exploredPositions.removeAll()
            beginRadioIfNeeded()
        } else {
            updateBluetooth()
        }
    }

    func start() {
        guard cameraReady, phase != .collecting, phase != .processing else { return }
        guard RoomCaptureSession.isSupported else {
            notice = "Room building requires an iPhone with LiDAR."
            return
        }
        if isTracing { toggleTracing() }
        room = nil
        sources = []
        movements = []
        exports = []
        do {
            let documents = try FileManager.default.url(for: .documentDirectory, in: .userDomainMask,
                                                       appropriateFor: nil, create: true)
            let folder = documents.appending(path: "Surveys").appending(path: UUID().uuidString)
            surfaceWriter = try SurfaceWriter(folder: folder)
            surveyFolder = folder
        } catch {
            notice = "Could not start visual capture: \(error.localizedDescription)"
            return
        }
        meshURL = nil
        surfacesURL = nil
        captureIssue = nil
        surfaceFrameCount = 0
        depthFrameCount = 0
        retriedDepthConfiguration = false
        liveCloud = LiveSplatCloud()
        liveSplats = []
        liveGaussianCount = 0
        livePath = []
        liveOrigins = []
        recentPositioned.removeAll()
        lastFitAttempt.removeAll()
        tracks.removeAll()
        targetLastSupported = nil
        targetGradient = nil
        measuredFloor = nil
        strongestPositioned = [:]
        liveSignalCount = 0
        liveReadingCount = 0
        nextEvidenceSnapshot = 0
        liveEvidence = []
        lastSurfaceTimestamp = -.infinity
        readings.removeAll()
        started = ProcessInfo.processInfo.systemUptime
        notice = ""
        let config = ARWorldTrackingConfiguration()
        for semantic: ARConfiguration.FrameSemantics in [.sceneDepth, .personSegmentationWithDepth] {
            if ARWorldTrackingConfiguration.supportsFrameSemantics(semantic) {
                config.frameSemantics.insert(semantic)
            }
        }
        if ARWorldTrackingConfiguration.supportsSceneReconstruction(.meshWithClassification) {
            config.sceneReconstruction = .meshWithClassification
        }
        arSession.run(config)
        phase = .collecting
        let session = RoomCaptureSession(arSession: arSession)
        capture = session
        session.delegate = self
        session.run(configuration: .init())
        isTracing = true
        explorationAnchor = nil
        explorationHeading = nil
        exploredPositions.removeAll()
        beginRadioIfNeeded()
        print("ROOM_SCENT world building started")
    }



    private func captureSurfaceFrame() {
        guard phase == .collecting, let writer = surfaceWriter,
              let frame = arSession.currentFrame,
              frame.timestamp - lastSurfaceTimestamp >= 0.5,
              case .normal = frame.camera.trackingState else { return }
        lastSurfaceTimestamp = frame.timestamp
        if frame.sceneDepth == nil, frame.smoothedSceneDepth == nil, frame.timestamp - started > 2,
           !retriedDepthConfiguration, let config = arSession.configuration as? ARWorldTrackingConfiguration,
           ARWorldTrackingConfiguration.supportsFrameSemantics(.sceneDepth) {
            retriedDepthConfiguration = true
            let updated = config.copy() as? ARWorldTrackingConfiguration ?? config
            updated.frameSemantics.insert(.sceneDepth)
            if ARWorldTrackingConfiguration.supportsSceneReconstruction(.meshWithClassification) {
                updated.sceneReconstruction = .meshWithClassification
            }
            arSession.run(updated)
        }
        let pose = frame.camera.transform.columns.3
        let position = SIMD3(pose.x, pose.y, pose.z)
        if livePath.last.map({ simd_distance($0, position) >= 0.12 }) ?? true {
            livePath.append(position)
            if livePath.count > 360 { livePath.removeFirst(livePath.count - 360) }
        }
        guard let sample = SurfaceFrame(frame: frame, seconds: frame.timestamp - started,
                                        context: surfaceContext) else { return }
        do {
            try writer.append(sample)
            surfaceFrameCount = writer.count
            if depthFrameCount == 0, writer.depthCount > 0 { print("ROOM_SCENT LiDAR depth live") }
            depthFrameCount = writer.depthCount
            if liveCloudTask == nil {
                let cloud = liveCloud
                liveCloudTask = Task { [weak self] in
                    let snapshot = await cloud.append(sample)
                    guard !Task.isCancelled else { return }
                    self?.liveSplats = snapshot.points
                    self?.liveGaussianCount = snapshot.total
                    self?.liveCloudTask = nil
                }
            }
        } catch {
            captureIssue = "Visual capture stopped: \(error.localizedDescription)"
            surfaceWriter = nil
        }
    }

    private func refreshLiveEvidence() {
        guard phase == .collecting || isTracing else { return }
        let now = ProcessInfo.processInfo.systemUptime
        if let guideTarget, let targetLastSupported, now - targetLastSupported > 8 {
            if peerOrder.indices.contains(guideTarget - 1) { tracks[peerOrder[guideTarget - 1]]?.latestFit = nil }
            self.targetLastSupported = nil
            publishLiveOrigins()
        }
        if now >= nextEvidenceSnapshot {
            nextEvidenceSnapshot = now + 2
            recentPositioned = recentPositioned.filter { now - ($0.value.last?.seconds ?? 0) <= liveSampleWindow }
            lastFitAttempt = lastFitAttempt.filter { recentPositioned[$0.key] != nil }
            if phase == .collecting {
                liveReadingCount = readings.count
                liveSignalCount = signals.count
                publishLiveOrigins()
                liveEvidence.append(LiveSurveyEvidence(seconds: now - started, cameraPosition: livePath.last,
                    gaussians: liveGaussianCount, signalIDs: liveSignalCount, readings: liveReadingCount,
                    provisionalOrigins: liveOrigins))
            }
        }
        guard liveFitTask == nil, let navigationCamera else { return }
        let camera = navigationCamera.transform.columns.3
        let receiver = SIMD2(camera.x, camera.z)
        let due = recentPositioned.compactMap { id, hits -> (id: Int, due: Double)? in
            guard hits.count >= 3, let last = hits.last, now - last.seconds <= 2.5 else { return nil }
            if id == guideTarget {
                return now - (lastFitAttempt[id] ?? 0) >= 0.4 ? (id, -.infinity) : nil
            }
            let proxy = strongestPositioned[id]?.position ?? last.position
            let anchor = track(for: id)?.latestFit?.position ?? SIMD2(proxy.x, proxy.z)
            guard let interval = SignalFit.liveRefreshInterval(distance: simd_distance(receiver, anchor))
            else { return nil }
            let deadline = (lastFitAttempt[id] ?? 0) + (track(for: id)?.anchoredSmoke == nil ? interval : 2)
            return now >= deadline ? (id, deadline) : nil
        }.sorted { ($0.due, $0.id) < ($1.due, $1.id) }.prefix(8)
        guard !due.isEmpty else { return }
        let target = guideTarget
        let batches = due.compactMap { item -> (Int, [Reading])? in
            lastFitAttempt[item.id] = now
            guard let hits = recentPositioned[item.id] else { return nil }
            let window = item.id == target ? targetSampleWindow : liveSampleWindow
            return (item.id, hits.filter { now - $0.seconds <= window })
        }
        liveFitTask = Task { [weak self] in
            let fits = await Task.detached(priority: .utility) {
                batches.map { id, hits in
                    let fit = id == target ? SignalFit.previewTarget(hits) : SignalFit.previewOrigin(hits)
                    let provisional = fit == nil ? SignalFit.previewOrigin(hits, early: true) : nil
                    let stationary = id != target && (fit.map {
                        SignalFit.supportsStationaryOrigin($0, readings: hits)
                    } ?? false)
                    return (id, fit, stationary, provisional, id == target ? SignalFit.recentGradient(hits) : nil,
                            hits.last?.seconds ?? 0)
                }
            }.value
            guard !Task.isCancelled, let self else { return }
            self.liveFitTask = nil
            guard self.phase == .collecting || self.isTracing else { return }
            for (id, fit, stationary, provisional, gradient, sampleTime) in fits {
                guard (id == target) == (id == self.guideTarget) else { continue }
                guard self.peerOrder.indices.contains(id - 1) else { continue }
                let peer = self.peerOrder[id - 1]
                var track = self.tracks[peer] ?? PeripheralTrack()
                let presented = fit ?? provisional
                let accepted = if let presented {
                    track.certainty.consider(presented, at: sampleTime)
                } else { false }
                if id == target {
                    self.targetGradient = gradient
                    if let fit {
                        track.latestFit = fit
                        self.targetLastSupported = now
                    }
                } else {
                    if let presented, track.anchoredSmoke == nil || accepted { track.latestFit = presented }
                    if stationary { track.stationary = true }
                    if track.stationary, accepted || track.anchoredSmoke == nil {
                        if let pinned = track.certainty.displayed, pinned.radius <= ScentReadout.tubeThreshold {
                            track.anchoredSmoke = ScentSource(origin: pinned, readings: self.recentPositioned[id] ?? [])
                        }
                    }
                }
                self.tracks[peer] = track
            }
            if !fits.isEmpty { self.publishLiveOrigins() }
        }
    }

    private func publishLiveOrigins() {
        liveOrigins = tracks.values.compactMap { $0.certainty.displayed }.sorted { $0.id < $1.id }
    }

    private func stopLivePreview() {
        liveCloudTask?.cancel()
        liveFitTask?.cancel()
        liveCloudTask = nil
        liveFitTask = nil
    }

    func finish() {
        guard phase == .collecting else { return }
        phase = .processing
        notice = "Building room and estimating sources…"
        updateBluetooth()
        stopLivePreview()
        guard let capture else { fail("The camera session did not start."); return }
        finalizeCaptureFiles()
        capture.stop(pauseARSession: false)
        print("ROOM_SCENT world building stopped: \(surfaceFrameCount) frames, \(readings.count) positioned readings")
    }

    private func finalizeCaptureFiles() {
        if let writer = surfaceWriter {
            do {
                try writer.finish()
                surfacesURL = writer.count > 0 ? writer.url : nil
            } catch {
                captureIssue = "Could not finalize visual capture: \(error.localizedDescription)"
            }
        }
        surfaceWriter = nil
        if meshURL == nil, let folder = surveyFolder, let frame = arSession.currentFrame {
            let url = folder.appending(path: "RoomMesh.obj")
            do {
                if try writeRoomMesh(from: frame.anchors, to: url) { meshURL = url }
            } catch {
                captureIssue = "Dense mesh export failed: \(error.localizedDescription)"
            }
        }
    }

    func stopAndReset() {
        isTracing = false
        traceActivity = nil
        traceMotion = TraceMotion()
        previousTracePose = nil
        if phase == .collecting || phase == .processing {
            resetWhenSaved = true
            if phase == .collecting { finish() }
            return
        }
        clearLiveWorld()
    }

    private func clearLiveWorld() {
        resetWhenSaved = false
        stopLivePreview()
        liveCloud = LiveSplatCloud()
        liveSplats = []
        liveGaussianCount = 0
        livePath = []
        liveOrigins = []
        recentPositioned.removeAll()
        lastFitAttempt.removeAll()
        tracks.removeAll()
        targetLastSupported = nil
        targetGradient = nil
        measuredFloor = nil
        liveSignalCount = 0
        liveReadingCount = 0
        surfaceFrameCount = 0
        depthFrameCount = 0
        liveEvidence = []
        room = nil
        sources = []
        movements = []
        signals.removeAll()
        peerOrder.removeAll()
        latest.removeAll()
        readings.removeAll()
        strongestPositioned.removeAll()
        lastLogged.removeAll()
        strongest = []
        nearbyTargets = []
        stopSeeedSearch()
        guideTarget = nil
        navigationCamera = nil
        surveyFolder = nil
        phase = .ready
        updateBluetooth()
        if cameraReady {
            arSession.run(ARWorldTrackingConfiguration(), options: [.resetTracking, .removeExistingAnchors])
        }
        print("ROOM_SCENT live world reset; saved exports=\(exports.count)")
    }

    func centralManagerDidUpdateState(_ central: CBCentralManager) {
        updateBluetooth()
    }

    private func updateBluetooth() {
        switch central?.state {
        case .poweredOn:
            bluetoothStatus = "Listening for BLE"
            if phase == .collecting || isTracing || lookingForSeeed {
                if central?.isScanning == false {
                    central?.scanForPeripherals(withServices: nil,
                        options: [CBCentralManagerScanOptionAllowDuplicatesKey: true])
                }
            } else {
                central?.stopScan()
            }
        case .poweredOff: bluetoothStatus = "Bluetooth is off"
        case .unauthorized: bluetoothStatus = "Allow Bluetooth in Settings"
        case .unsupported: bluetoothStatus = "Bluetooth unavailable"
        default: bluetoothStatus = "Bluetooth starting"
        }
    }

    private func refreshMeter() {
        let now = ProcessInfo.processInfo.systemUptime
        if phase == .collecting || isTracing, seeedIdentified,
           now - (lastSeeedAdvertisement ?? 0) > 3 {
            seeedIdentified = false
            seeedStatus = "Waiting for Seeed"
        }
        latest = latest.filter { now - $0.value.at < 1.5 }
        let ranked = latest.values.sorted { $0.dbm == $1.dbm ? $0.id < $1.id : $0.dbm > $1.dbm }
        strongest = Array(ranked.prefix(3))
        nearbyTargets = Array(ranked.prefix(16))
    }

    func selectGuideTarget(_ id: Int?) {
        for signal in [id, guideTarget].compactMap({ $0 }) where peerOrder.indices.contains(signal - 1) {
            tracks.removeValue(forKey: peerOrder[signal - 1])
        }
        guideTarget = id
        targetLastSupported = nil
        targetGradient = nil
        publishLiveOrigins()
        traceActivity = nil
    }

    func findSeeed(measureSignal: Bool = false) {
        guard !lookingForSeeed else { return }
        lookingForSeeed = true
        seeedIdentified = false
        seeedStatus = "Looking for Seeed…"
        var measure = measureSignal
        #if DEBUG
        measure = measure || ProcessInfo.processInfo.environment["ROOM_SCENT_SEEED_PROBE"] == "1"
        #endif
        if measure {
            seeedProbeResult = ""
            seeedProbeSamples = []
        }
        beginRadioIfNeeded()
        seeedSearchTimeout = Task { [weak self] in
            do { try await Task.sleep(for: .seconds(10)) } catch { return }
            guard let self else { return }
            if let samples = self.seeedProbeSamples {
                let sorted = samples.sorted()
                if sorted.isEmpty {
                    self.seeedProbeResult = "0 packets in 10 s"
                } else {
                    self.seeedProbeResult = "\(sorted.count) packets in 10 s, median \(sorted[sorted.count / 2]) dBm, IQR \(sorted[sorted.count / 4]) to \(sorted[sorted.count * 3 / 4]) dBm"
                }
                self.seeedProbeSamples = nil
                print("ROOM_SCENT radio check: \(self.seeedProbeResult)")
            }
            self.stopSeeedSearch()
            guard !self.seeedIdentified else { return }
            self.seeedStatus = self.central?.state == .poweredOn
                ? "Seeed not detected" : self.bluetoothStatus
        }
    }

    private func stopSeeedSearch() {
        guard lookingForSeeed else { return }
        seeedSearchTimeout?.cancel()
        seeedSearchTimeout = nil
        seeedProbeSamples = nil
        lookingForSeeed = false
        updateBluetooth()
    }

    private func expireTraceActivity() {
        guard traceActivity != nil, ProcessInfo.processInfo.systemUptime - lastTraceActivity > 2.5 else { return }
        traceActivity = nil
    }

    func centralManager(_ central: CBCentralManager, didDiscover peripheral: CBPeripheral,
                        advertisementData: [String: Any], rssi RSSI: NSNumber) {
        let dbm = RSSI.intValue
        let recording = phase == .collecting || isTracing
        let isSeeed = (advertisementData[CBAdvertisementDataServiceUUIDsKey] as? [CBUUID])?
            .contains(Self.seeedService) == true
        // Core Bluetooth uses 127 for unavailable RSSI.
        guard (recording || lookingForSeeed && isSeeed), dbm != 127 else { return }
        let now = ProcessInfo.processInfo.systemUptime
        let peer = peripheral.identifier
        if signals[peer] == nil {
            peerOrder.append(peer)
            signals[peer] = peerOrder.count
        }
        guard let id = signals[peer] else { return }
        if isSeeed {
            seeedProbeSamples?.append(dbm)
            lastSeeedAdvertisement = now
            if rememberedBeacon != peripheral.identifier.uuidString {
                rememberedBeacon = peripheral.identifier.uuidString
                UserDefaults.standard.set(rememberedBeacon, forKey: "RoomScent.SeeedUUID")
            }
            if !seeedIdentified {
                seeedIdentified = true
                seeedStatus = "Seeed identified"
                print("ROOM_SCENT Seeed BLE target identified")
            }
            if guideTarget != id { selectGuideTarget(id) }
            if seeedProbeSamples == nil { stopSeeedSearch() }
        }
        guard recording, (-110 ... -1).contains(dbm) else { return }
        latest[id] = MeterReading(id: id, dbm: dbm, at: now)
        if isTracing, isSeeed, now - lastTraceActivity >= 0.05 {
            let stress = navigationCamera.map { camera in
                let p = camera.transform.columns.3
                return ScentReadout.backgroundActivity(at: SIMD2(p.x, p.z), sources: backgroundSources(excluding: id))
            }
            traceActivity = scentReadout?.activity(targetDBM: Float(dbm),
                                                  background: min(1, (stress ?? 0) + ambientStress(excluding: id)))
            lastTraceActivity = now
        }
        guard now - (lastLogged[id] ?? -.infinity) >= 0.1 else { return }
        lastLogged[id] = now
        guard let frame = arSession.currentFrame, abs(now - frame.timestamp) < 0.25,
              case .normal = frame.camera.trackingState else { return }
        let p = frame.camera.transform.columns.3
        let position = SIMD3(p.x, p.y, p.z)
        let hit = Reading(signal: id, seconds: now, position: position, dbm: dbm)
        recentPositioned[id, default: []].append(hit)
        let window = isSeeed ? targetSampleWindow : liveSampleWindow
        recentPositioned[id]?.removeAll { now - $0.seconds > window }
        if phase == .collecting {
            let reading = Reading(signal: id, seconds: now - started, position: position, dbm: dbm)
            readings.append(reading)
            if dbm > (strongestPositioned[id]?.dbm ?? .min) { strongestPositioned[id] = hit }
        }

    }

    nonisolated func captureSession(_ session: RoomCaptureSession, didEndWith data: CapturedRoomData,
                                    error: (any Error)?) {
        Task { @MainActor in
            guard self.capture === session else { return }
            if let error { fail(error.localizedDescription); return }
            do {
                let result = try await RoomBuilder(options: [.beautifyObjects]).capturedRoom(from: data)
                guard self.capture === session else { return }
                complete(result, error: nil)
            } catch {
                if self.capture === session { fail(error.localizedDescription) }
            }
        }
    }

    private func complete(_ processedResult: CapturedRoom, error: (any Error)?) {
        guard phase == .processing else { return }
        if let error { fail(error.localizedDescription); return }
        guard let bounds = roomBounds(processedResult) else {
            fail("No room boundary was captured. Visual frames are still saved under Surveys in Files.")
            return
        }
        measuredFloor = bounds.floorY ?? measuredFloor
        let samples = readings
        guard let folder = surveyFolder else { fail("The capture folder is unavailable."); return }
        Task {
            let (analysis, stationary, anchors) = await Task.detached(priority: .userInitiated) {
                let analysis = SignalFit.analyze(samples, in: bounds)
                let grouped = Dictionary(grouping: samples, by: \.signal)
                let stationary = analysis.sources.filter {
                    SignalFit.supportsStationaryOrigin($0, readings: grouped[$0.id] ?? [])
                }
                let anchors = stationary.compactMap { source -> (Int, ScentSource)? in
                    guard source.radius <= ScentReadout.tubeThreshold,
                          let smoke = ScentSource(origin: source, readings: grouped[source.id] ?? [])
                    else { return nil }
                    return (source.id, smoke)
                }
                return (analysis, Set(stationary.map(\.id)), anchors)
            }.value
            do {
                try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
                let geometry = folder.appending(path: "Room.usdz")
                try processedResult.export(to: geometry)
                let radio = folder.appending(path: "Signals.json")
                let data = RadioExport(geometry: RoomGeometry(processedResult), readings: samples, sources: analysis.sources, movements: analysis.movements)
                try JSONEncoder().encode(data).write(to: radio, options: .atomic)
                exports = [geometry, radio]
                notice = captureIssue ?? ""
                if let surfacesURL { exports.append(surfacesURL) }
                else if notice.isEmpty { notice = "No visual frames were saved. Try a slower scan." }
                if let meshURL { exports.append(meshURL) }
                let evidenceURL = folder.appending(path: "LiveSurvey.json")
                try JSONEncoder().encode(liveEvidence).write(to: evidenceURL, options: .atomic)
                exports.append(evidenceURL)
                let manifest = SurveyManifest(files: exports.map(\.lastPathComponent),
                                              visualFrames: surfaceFrameCount)
                try JSONEncoder().encode(manifest).write(to: folder.appending(path: "Survey.json"), options: .atomic)

            } catch {
                notice = "Export unavailable: \(error.localizedDescription)"
            }
            capture = nil
            arSession.run(ARWorldTrackingConfiguration())
            sources = analysis.sources
            let finalAnchors = Dictionary(uniqueKeysWithValues: anchors)
            let finishedAt = ProcessInfo.processInfo.systemUptime
            for source in analysis.sources where source.id != guideTarget && peerOrder.indices.contains(source.id - 1) {
                let peer = peerOrder[source.id - 1]
                var track = tracks[peer] ?? PeripheralTrack()
                if track.anchoredSmoke == nil {
                    track.latestFit = source
                    if track.certainty.consider(source, at: finishedAt) {
                        track.stationary = stationary.contains(source.id)
                        track.anchoredSmoke = finalAnchors[source.id]
                    }
                }
                tracks[peer] = track
            }
            publishLiveOrigins()
            movements = analysis.movements
            room = processedResult
            phase = .preview
            if resetWhenSaved { clearLiveWorld() }
        }
    }

    private func fail(_ message: String) {
        stopLivePreview()
        finalizeCaptureFiles()
        if let folder = surveyFolder, surfaceFrameCount > 0 || !readings.isEmpty {
            exports = [surfacesURL, meshURL].compactMap { $0 }
            let encoder = JSONEncoder()
            let evidence = folder.appending(path: "LiveSurvey.json")
            let radio = folder.appending(path: "PartialBLEReadings.json")
            do {
                try encoder.encode(liveEvidence).write(to: evidence, options: .atomic)
                try encoder.encode(readings).write(to: radio, options: .atomic)
                exports += [evidence, radio]
            } catch {
                print("ROOM_SCENT could not export partial survey: \(error.localizedDescription)")
            }
        }
        capture = nil
        if cameraReady { arSession.run(ARWorldTrackingConfiguration()) }
        notice = message.localizedCaseInsensitiveContains("tracking failure")
            ? "Tracking stopped. Aim at a textured wall and build again."
            : message
        phase = .ready
        updateBluetooth()
        if resetWhenSaved { clearLiveWorld() }
    }
}

private struct SurveyManifest: Encodable {
    let version = 1
    let files: [String]
    let visualFrames: Int
    let units = "meters"
    let frame = "ARKit world, Y up"
    let visualPipeline = "Atlas posed RGB-D"
    let collisionReference = "RoomMesh.obj"
}

private struct RoomGeometry: Encodable {
    struct Box: Encodable {
        let dimensions: SIMD3<Float>
        let transform: [Float]

        init(_ dimensions: SIMD3<Float>, _ pose: simd_float4x4) {
            self.dimensions = dimensions
            transform = [pose.columns.0, pose.columns.1, pose.columns.2, pose.columns.3]
                .flatMap { [$0.x, $0.y, $0.z, $0.w] }
        }
    }

    let walls: [Box]
    let floors: [Box]
    let objects: [Box]

    init(_ room: CapturedRoom) {
        walls = room.walls.map { Box($0.dimensions, $0.transform) }
        floors = room.floors.map { Box($0.dimensions, $0.transform) }
        objects = room.objects.map { Box($0.dimensions, $0.transform) }
    }
}

private struct RadioExport: Encodable {
    let coordinateFrame = "ARKit world, meters, Y up. Source position is [X,Z]."
    let radio = "Foreground BLE RSSI, session-local signal numbers"
    let radiusMethod = "Heuristic radius of grid positions within 2 dB RMSE of best fit"
    let geometry: RoomGeometry
    let readings: [Reading]
    let sources: [Source]
    let movements: [Movement]
}

struct CaptureCamera: UIViewRepresentable {
    let session: ARSession

    func makeUIView(context: Context) -> ARSCNView {
        let view = ARSCNView(frame: .zero)
        view.session = session
        return view
    }

    func updateUIView(_ view: ARSCNView, context: Context) {}
}

struct SurveyView: View {
    @StateObject private var survey = Survey()
    @State private var mapLayer = MiniMapLayer.lidar
    @State private var showWalkedPath = false
    @State private var showPheromones = false
    @State private var showCamera = true

    var body: some View {
        ZStack {
            Color.black.ignoresSafeArea()
            if survey.cameraReady {
                CaptureCamera(session: survey.arSession)
                    .opacity(showCamera ? 1 : 0)
                    .accessibilityHidden(!showCamera)
                    .ignoresSafeArea()
            }
            if let camera = survey.navigationCamera, showPheromones || showWalkedPath {
                NavigationLayers(camera: camera, orientation: survey.interfaceOrientation,
                    path: survey.livePath, origins: survey.liveOrigins,
                    confirmedDangerIDs: survey.confirmedDangerIDs,
                    target: survey.guideTarget,
                    showPath: showWalkedPath, showPheromones: showPheromones)
                    .ignoresSafeArea()
            }
            GeometryReader { layout in
                ZStack(alignment: .bottom) {
                    VStack {
                        HStack(alignment: .top, spacing: 10) {
                            mapControls.frame(width: 172)
                            Spacer(minLength: 0)
                            targetControls
                        }
                        GeometryReader { space in
                            if space.size.height >= 90 {
                                TraceReadout(activity: survey.displayedTraceActivity, motion: survey.traceMotion,
                                             diagramHeight: min(78, space.size.height - 52))
                                    .frame(width: 146)
                                    .frame(maxHeight: .infinity, alignment: .center)
                            }
                        }
                        HStack(alignment: .bottom, spacing: 10) {
                            worldControls.frame(maxWidth: 210, alignment: .leading)
                            Spacer(minLength: 0)
                            overlayControls
                        }
                    }
                    .padding(.horizontal, 12)
                    .padding(.vertical, 6)
                    if survey.isTracing {
                        waypoint.frame(width: max(170, min(390, layout.size.width - 415)))
                            .padding(.bottom, 6)
                    }
                }
            }
        }
        .task { await survey.openCamera() }
        .preferredColorScheme(.dark)
        .tint(.mint)
    }

    private var targetControls: some View {
        VStack(alignment: .leading, spacing: 5) {
            Button { survey.findSeeed() } label: {
                Label(survey.seeedStatus, systemImage: survey.seeedIdentified ? "checkmark.circle.fill" : "dot.radiowaves.left.and.right")
                    .font(.subheadline.weight(.semibold))
                    .frame(minHeight: 36)
            }
            .disabled(survey.lookingForSeeed)
            .accessibilityIdentifier("seeed.status")
            .accessibilityValue(survey.seeedProbeResult)
            .contextMenu {
                Button("Measure reception for 10 seconds") { survey.findSeeed(measureSignal: true) }
            }
            if !survey.seeedProbeResult.isEmpty {
                Text(survey.seeedProbeResult)
                    .font(.caption2.monospacedDigit())
                    .lineLimit(3)
                    .frame(maxWidth: 175, alignment: .leading)
            }

            if survey.cameraReady {
                Button(survey.isTracing ? "Stop trace" : "Trace Seeed") { survey.toggleTracing() }
                    .font(.caption.weight(.semibold)).buttonStyle(.bordered)
                    .accessibilityIdentifier("seeed.trace")
            }
        }
        .padding(.horizontal, 10).padding(.vertical, 6)
        .background(.regularMaterial, in: .rect(cornerRadius: 14))
    }

    private var mapControls: some View {
        VStack(spacing: 4) {
            Picker("Minimap", selection: $mapLayer) {
                ForEach(MiniMapLayer.allCases) { layer in Text(layer.rawValue).tag(layer) }
            }
            .pickerStyle(.segmented)
            .accessibilityIdentifier("world.view")
            if mapLayer != .none {
                WorldMiniMap(layer: mapLayer, points: survey.liveSplats)
                    .frame(height: 80)
            }
        }
        .padding(5)
        .background(.regularMaterial, in: .rect(cornerRadius: 12))
    }

    private var worldControls: some View {
        VStack(alignment: .leading, spacing: 6) {
            Button {
                if survey.phase == .collecting {
                    survey.finish()
                } else {
                    survey.start()
                    if survey.phase == .collecting {
                        showPheromones = true
                        showWalkedPath = true
                    }
                }
            } label: {
                Label(survey.phase == .collecting ? "Stop world build" : "Build world",
                      systemImage: survey.phase == .collecting ? "stop.fill" : "viewfinder")
                    .font(.subheadline.weight(.semibold))
            }
            .buttonStyle(.borderedProminent)
            .disabled(!survey.cameraReady || survey.phase == .processing)
            .accessibilityIdentifier("world.build")
            HStack(spacing: 5) {
                Button("Stop / reset", role: .destructive) {
                    showPheromones = false
                    showWalkedPath = false
                    survey.stopAndReset()
                }.buttonStyle(.bordered).accessibilityIdentifier("world.reset")
                if !survey.exports.isEmpty {
                    Menu("Export") {
                        ForEach(survey.exports, id: \.self) { url in
                            ShareLink(url.lastPathComponent, item: url)
                        }
                    }.buttonStyle(.bordered)
                }
            }.font(.caption)
            if !survey.notice.isEmpty {
                Text(survey.notice).font(.caption2).foregroundStyle(.secondary)
            } else if survey.phase == .collecting {
                Text("\(survey.depthFrameCount) depth · \(survey.liveGaussianCount) splats · \(survey.liveReadingCount) BLE")
                    .font(.caption2.monospacedDigit()).foregroundStyle(.secondary)
            }
        }
        .padding(8).background(.regularMaterial, in: .rect(cornerRadius: 12))
    }

    private var overlayControls: some View {
        VStack(alignment: .trailing, spacing: 3) {
            Toggle("Pheromones", isOn: $showPheromones).accessibilityIdentifier("overlay.pheromones")
            Toggle("Path", isOn: $showWalkedPath).accessibilityIdentifier("overlay.path")
            Toggle("Camera", isOn: $showCamera).accessibilityIdentifier("overlay.camera")
            if showPheromones {
                Text("\(survey.anchoredSmokeCount) anchored smoke\nOpacity · confidence")
                    .font(.caption2).foregroundStyle(.secondary)
                    .frame(maxWidth: 128, alignment: .trailing)
            }
        }
        .toggleStyle(.button).font(.caption.weight(.semibold))
        .padding(7).background(.regularMaterial, in: .rect(cornerRadius: 12))
    }

    private var waypoint: some View {
        Group {
            if let bearing = survey.traceBearing {
                ScentArrow(bearing: bearing).frame(width: 130, height: 72)
                    .accessibilityLabel("Suggested smell bearing")
            } else {
                ScentArrow(bearing: survey.explorationBearing, exploring: true).frame(width: 130, height: 72)
                    .accessibilityLabel("Exploratory heading")
            }
        }
        .frame(maxWidth: 390)
        .accessibilityIdentifier("overlay.waypoint")
        .allowsHitTesting(false)
    }
}
