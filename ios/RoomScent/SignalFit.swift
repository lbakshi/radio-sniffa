import Foundation
import simd

struct Reading: Codable, Sendable {
    let signal: Int
    let seconds: Double
    let position: SIMD3<Float>
    let dbm: Int
}

struct Source: Codable, Identifiable, Sendable {
    let id: Int
    let position: SIMD2<Float>
    let radius: Float
    /// Estimated ARKit world Y in meters, if the survey constrains it.
    let height: Float?
    /// Lower and upper world Y with plausible fits. This is a sensitivity range.
    let heightRange: SIMD2<Float>?

    init(id: Int, position: SIMD2<Float>, radius: Float,
         height: Float? = nil, heightRange: SIMD2<Float>? = nil) {
        self.id = id
        self.position = position
        self.radius = radius
        self.height = height
        self.heightRange = heightRange
    }
}

struct SourceCertainty {
    private var lastObservation = -Double.infinity
    private(set) var displayed: Source?

    @discardableResult
    mutating func consider(_ source: Source, at time: Double) -> Bool {
        guard source.radius.isFinite, source.radius > 0, time > lastObservation else { return false }
        lastObservation = time
        guard displayed.map({ source.radius < $0.radius }) ?? true else { return false }
        displayed = source
        return true
    }
}

struct SurveyBounds: Sendable {
    let lower: SIMD2<Float>
    let upper: SIMD2<Float>
    let floorY: Float?
    let ceilingY: Float?

    init(lower: SIMD2<Float>, upper: SIMD2<Float>,
         floorY: Float? = nil, ceilingY: Float? = nil) {
        self.lower = lower
        self.upper = upper
        self.floorY = floorY
        self.ceilingY = ceilingY
    }
}

struct Movement: Codable, Identifiable, Sendable {
    let id: Int
    let earlier: Source
    let later: Source
}

struct SignalAnalysis: Sendable {
    let sources: [Source]
    let movements: [Movement]
}

enum SignalFit {
    private typealias Sample = (position: SIMD2<Float>, dbm: Float)
    private typealias SpatialSample = (position: SIMD3<Float>, dbm: Float)
    private typealias HeightCandidate = (position: SIMD3<Float>, error: Float)

    static func recentGradient(_ readings: [Reading]) -> SIMD2<Float>? {
        guard let newest = readings.last?.seconds,
              let points = samples(readings.filter { newest - $0.seconds <= 12 }, minimumCells: 5) else { return nil }
        let n = Float(points.count)
        let center = points.reduce(SIMD2<Float>.zero) { $0 + $1.position } / n
        let power = points.reduce(Float.zero) { $0 + $1.dbm } / n
        var covariance = simd_float2x2(diagonal: SIMD2<Float>(repeating: 0.02))
        var moment = SIMD2<Float>.zero
        for sample in points {
            let offset = sample.position - center
            covariance.columns.0 += offset * (offset.x / n)
            covariance.columns.1 += offset * (offset.y / n)
            moment += offset * ((sample.dbm - power) / n)
        }
        let gradient = covariance.inverse * moment
        let strength = simd_length(gradient)
        guard strength >= 0.65 else { return nil }
        return gradient * min(1, 10 / strength)
    }

    static func estimate(_ readings: [Reading], in bounds: SurveyBounds) -> [Source] {
        analyze(readings, in: bounds).sources
    }

    static func liveRefreshInterval(distance: Float) -> Double? {
        guard distance.isFinite, (0...6).contains(distance) else { return nil }
        return 0.25 + Double(distance / 6) * 1.75
    }

    static func previewTarget(_ readings: [Reading]) -> Source? {
        guard let newest = readings.last?.seconds else { return nil }
        let fast = readings.filter { newest - $0.seconds <= 8 }
        let recent = readings.filter { newest - $0.seconds <= 16 }
        return previewOrigin(fast, requireSupportedTarget: true)
            ?? previewOrigin(recent, requireSupportedTarget: true)
            ?? previewOrigin(readings, requireSupportedTarget: true)
    }

    static func previewOrigin(_ readings: [Reading], requireSupportedTarget: Bool = false,
                              early: Bool = false) -> Source? {
        guard let first = readings.first,
              let points = samples(readings, minimumCells: requireSupportedTarget ? 7 : early ? 3 : 5)
        else { return nil }
        let positions = points.map(\.position)
        let lower = positions.reduce(SIMD2<Float>(repeating: .infinity)) { min($0, $1) } - 1
        let upper = positions.reduce(SIMD2<Float>(repeating: -.infinity)) { max($0, $1) } + 1
        let extent = upper - lower
        let step = max(0.4, max(extent.x, extent.y) / 20)
        let grid = (0...Int(ceil(extent.x / step))).flatMap { x in
            (0...Int(ceil(extent.y / step))).map { z in
                min(upper, lower + SIMD2(Float(x), Float(z)) * step)
            }
        }
        guard let candidate = fit(first.signal, points, grid, step) else { return nil }
        if requireSupportedTarget {
            guard candidate.radius <= 3,
                  improvesOnConstantSignal(points, at: candidate.position) else { return nil }
        } else {
            guard improvesOnConstantSignal(points, at: candidate.position) else { return nil }
        }
        return early ? Source(id: candidate.id, position: candidate.position, radius: max(2.5, candidate.radius)) : candidate
    }

    static func supportsStationaryOrigin(_ origin: Source, readings: [Reading]) -> Bool {
        guard let start = readings.first?.seconds, let end = readings.last?.seconds, end - start >= 6,
              let points = samples(readings), improvesOnConstantSignal(points, at: origin.position)
        else { return false }
        let midpoint = (start + end) / 2
        let windows = [readings.filter { $0.seconds < midpoint }, readings.filter { $0.seconds >= midpoint }]
            .compactMap { samples($0) }
        // An ordinary pass may cover each area once. Use both halves when each has enough geometry.
        if windows.count == 2 {
            return windows.allSatisfy { improvesOnConstantSignal($0, at: origin.position) }
        }
        return origin.radius <= 3
    }

    private static func improvesOnConstantSignal(_ points: [Sample], at position: SIMD2<Float>) -> Bool {
        let mean = points.reduce(Float.zero) { $0 + $1.dbm } / Float(points.count)
        let constantError = points.reduce(Float.zero) { $0 + pow($1.dbm - mean, 2) } / Float(points.count)
        return sqrt(squaredError(points, at: position)) + 1 < sqrt(constantError)
    }

    static func analyze(_ readings: [Reading], in bounds: SurveyBounds) -> SignalAnalysis {
        let extent = bounds.upper - bounds.lower
        guard extent.x > 0.5, extent.y > 0.5 else { return SignalAnalysis(sources: [], movements: []) }
        let step = max(0.25, max(extent.x, extent.y) / 48)
        let grid = (0...Int(ceil(extent.x / step))).flatMap { x in
            (0...Int(ceil(extent.y / step))).map { z in
                min(bounds.upper, bounds.lower + SIMD2(Float(x), Float(z)) * step)
            }
        }
        var sources: [Source] = []
        var movements: [Movement] = []
        let groups = Dictionary(grouping: readings, by: \.signal)
        let ranked = groups.sorted {
            if $0.value.count == $1.value.count { return $0.key < $1.key }
            return $0.value.count > $1.value.count
        }
        let end = readings.map(\.seconds).max() ?? 0
        for (id, hits) in ranked.prefix(24) {
            let early = hits.filter { $0.seconds < end * 0.45 }
            let late = hits.filter { $0.seconds > end * 0.55 }
            // Require substantial, independent receiver coverage in both time windows.
            if end >= 16, spans(early, atLeast: 5), spans(late, atLeast: 5),
               let a = samples(early), let b = samples(late),
               let first = fit(id, a, grid, step), let last = fit(id, b, grid, step),
               simd_distance(first.position, last.position) > max(1.5, first.radius + last.radius) {
                // Let each window have its own power offset even under the fixed-origin model.
                let fixed = grid.map { (squaredError(a, at: $0) + squaredError(b, at: $0)) / 2 }.min() ?? .infinity
                let moving = (squaredError(a, at: first.position) + squaredError(b, at: last.position)) / 2
                if sqrt(fixed) - sqrt(moving) >= 2 {
                    movements.append(Movement(id: id,
                                              earlier: fitHeight(early, in: bounds, fallback: first),
                                              later: fitHeight(late, in: bounds, fallback: last)))
                    continue
                }
            }
            if let points = samples(hits), let origin = fit(id, points, grid, step) {
                sources.append(fitHeight(hits, in: bounds, fallback: origin))
            }
        }
        return SignalAnalysis(sources: sources.sorted { $0.id < $1.id },
                              movements: movements.sorted { $0.id < $1.id })
    }

    private static func spans(_ readings: [Reading], atLeast seconds: Double) -> Bool {
        let times = readings.map(\.seconds)
        guard let first = times.min(), let last = times.max() else { return false }
        return last - first >= seconds
    }

    private static func samples(_ readings: [Reading], minimumCells: Int = 6) -> [Sample]? {
        let bins = Dictionary(grouping: readings) { hit in
            SIMD2(Int(floor(hit.position.x / 0.5)), Int(floor(hit.position.z / 0.5)))
        }
        guard bins.count >= minimumCells else { return nil }
        let points: [Sample] = bins.keys.sorted { ($0.x, $0.y) < ($1.x, $1.y) }.compactMap { key in
            guard let bin = bins[key] else { return nil }
            let sum = bin.reduce(SIMD2<Float>.zero) { $0 + SIMD2($1.position.x, $1.position.z) }
            let values = bin.map(\.dbm).sorted()
            return (sum / Float(bin.count), Float(values[values.count / 2]))
        }
        let center = points.reduce(SIMD2<Float>.zero) { $0 + $1.position } / Float(points.count)
        let deltas = points.map { $0.position - center }
        let xx = deltas.reduce(Float(0)) { $0 + $1.x * $1.x }
        let zz = deltas.reduce(Float(0)) { $0 + $1.y * $1.y }
        let xz = deltas.reduce(Float(0)) { $0 + $1.x * $1.y }
        let minor = (xx + zz - hypot(xx - zz, 2 * xz)) / (2 * Float(points.count))
        let powers = points.map(\.dbm)
        guard minor > 0.10, let low = powers.min(), let high = powers.max(), high - low >= 5 else { return nil }
        return points
    }

    private static func squaredError(_ points: [Sample], at position: SIMD2<Float>) -> Float {
        var mean: Float = 0
        var sumSquares: Float = 0
        for (index, point) in points.enumerated() {
            let offset = point.dbm + 20 * log10(max(0.5, simd_distance(point.position, position)))
            let delta = offset - mean
            mean += delta / Float(index + 1)
            sumSquares += delta * (offset - mean)
        }
        return max(0, sumSquares) / Float(points.count)
    }

    private static func fit(_ id: Int, _ points: [Sample], _ grid: [SIMD2<Float>], _ step: Float) -> Source? {
        let scores = grid.map { ($0, sqrt(squaredError(points, at: $0))) }
        guard let best = scores.min(by: { $0.1 < $1.1 }), best.1 <= 10 else { return nil }
        let radius = scores.filter { $0.1 <= best.1 + 2 }
            .map { simd_distance($0.0, best.0) }.max() ?? 0
        return Source(id: id, position: best.0, radius: max(0.5, radius + step / 2))
    }

    private static func spatialSamples(_ readings: [Reading]) -> [SpatialSample]? {
        let heights = readings.map { $0.position.y }.sorted()
        guard heights.count >= 12 else { return nil }
        let lower = heights[heights.count / 10]
        let upper = heights[heights.count * 9 / 10]
        guard upper - lower >= 0.55 else { return nil }

        // Matched X/Z cells separate a change in height from simply walking toward the source.
        let bins = Dictionary(grouping: readings) { hit in
            SIMD2(Int(floor(hit.position.x / 0.5)), Int(floor(hit.position.z / 0.5)))
        }
        var pairedCells = 0
        var points: [SpatialSample] = []
        for key in bins.keys.sorted(by: { ($0.x, $0.y) < ($1.x, $1.y) }) {
            guard let rows = bins[key] else { continue }
            let strata = Dictionary(grouping: rows) { Int(floor($0.position.y / 0.25)) }
            var cell: [SpatialSample] = []
            for level in strata.keys.sorted() {
                guard let group = strata[level], group.count >= 2 else { continue }
                let center = group.reduce(SIMD3<Float>.zero) { $0 + $1.position } / Float(group.count)
                let power = group.map(\.dbm).sorted()
                cell.append((center, Float(power[power.count / 2])))
            }
            if let low = cell.first, let high = cell.last, high.position.y - low.position.y >= 0.5 {
                pairedCells += 1
            }
            points.append(contentsOf: cell)
        }
        guard pairedCells >= 3, points.count >= 12 else { return nil }
        return points
    }

    private static func spatialError(_ points: [SpatialSample], at position: SIMD3<Float>,
                                     loss: Float) -> Float {
        // Fit unknown reference power as a nuisance parameter, so RSSI does not imply absolute range.
        var mean: Float = 0
        var sumSquares: Float = 0
        for (index, point) in points.enumerated() {
            let value = point.dbm + loss * log10(max(0.25, simd_distance(point.position, position)))
            let delta = value - mean
            mean += delta / Float(index + 1)
            sumSquares += delta * (value - mean)
        }
        return sqrt(max(0, sumSquares) / Float(points.count))
    }

    private static func heightProfile(_ points: [SpatialSample], in bounds: SurveyBounds,
                                      heights: [Float], loss: Float) -> [HeightCandidate] {
        let extent = bounds.upper - bounds.lower
        let step = max(0.45, max(extent.x, extent.y) / 28)
        let xCount = Int(ceil(extent.x / step))
        let zCount = Int(ceil(extent.y / step))
        return heights.map { y in
            var best: HeightCandidate = (.zero, .infinity)
            for z in 0...zCount {
                let zz = min(bounds.upper.y, bounds.lower.y + Float(z) * step)
                for x in 0...xCount {
                    let xx = min(bounds.upper.x, bounds.lower.x + Float(x) * step)
                    let position = SIMD3(xx, y, zz)
                    let error = spatialError(points, at: position, loss: loss)
                    if error < best.error { best = (position, error) }
                }
            }
            // Remove coarse horizontal quantization from the vertical profile.
            let coarse = best.position
            for z in -3...3 {
                let zz = min(bounds.upper.y, max(bounds.lower.y, coarse.z + Float(z) * step / 4))
                for x in -3...3 {
                    let xx = min(bounds.upper.x, max(bounds.lower.x, coarse.x + Float(x) * step / 4))
                    let position = SIMD3(xx, y, zz)
                    let error = spatialError(points, at: position, loss: loss)
                    if error < best.error { best = (position, error) }
                }
            }
            return best
        }
    }

    private static func fitHeight(_ readings: [Reading], in bounds: SurveyBounds, fallback: Source) -> Source {
        guard let points = spatialSamples(readings),
              let minY = points.map({ $0.position.y }).min(),
              let maxY = points.map({ $0.position.y }).max() else { return fallback }
        let lower = bounds.floorY ?? (minY - 1.1)
        let upper = bounds.ceilingY ?? (maxY + 1.1)
        let span = upper - lower
        guard span.isFinite, span >= 0.8 else { return fallback }
        let count = Int(min(40, ceil(span / 0.15)))
        let step = span / Float(count)
        let heights = (0...count).map { lower + Float($0) * step }

        let profile = heightProfile(points, in: bounds, heights: heights, loss: 20)
        guard let best = profile.min(by: { $0.error < $1.error }), best.error <= 4 else { return fallback }
        let tolerance = max(0.45, best.error * 0.20)
        let plausible = profile.filter { $0.error <= best.error + tolerance }
        guard let low = plausible.first?.position.y, let high = plausible.last?.position.y,
              low > lower + step / 2, high < upper - step / 2,
              high - low + step <= 0.85 else { return fallback }

        // A different plausible indoor path-loss exponent should not imply a contradictory height.
        var range = SIMD2(low, high)
        for loss: Float in [17, 23] {
            let alternative = heightProfile(points, in: bounds, heights: heights, loss: loss)
            guard let nearest = alternative.min(by: { $0.error < $1.error }),
                  nearest.error <= best.error + 1,
                  abs(nearest.position.y - best.position.y) <= 0.35 else { return fallback }
            for candidate in alternative where candidate.error <= nearest.error + tolerance {
                range.x = min(range.x, candidate.position.y)
                range.y = max(range.y, candidate.position.y)
            }
        }
        guard range.x > lower + step / 2, range.y < upper - step / 2,
              range.y - range.x + step <= 1.0 else { return fallback }
        range += SIMD2(-step / 2, step / 2)
        let horizontal = SIMD2(best.position.x, best.position.z)
        let radius = fallback.radius + simd_distance(fallback.position, horizontal)
        return Source(id: fallback.id, position: horizontal, radius: radius,
                      height: best.position.y, heightRange: range)
    }
}
