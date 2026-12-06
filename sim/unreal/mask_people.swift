import CoreVideo
import Foundation
import Vision

guard CommandLine.arguments.count == 3 else {
    fatalError("Usage: mask_people JPEG_FOLDER MASK_FOLDER")
}
let input = URL(fileURLWithPath: CommandLine.arguments[1])
let output = URL(fileURLWithPath: CommandLine.arguments[2])
try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
let pictures = try FileManager.default.contentsOfDirectory(at: input, includingPropertiesForKeys: nil)
    .filter { $0.pathExtension.lowercased() == "jpg" }.sorted { $0.lastPathComponent < $1.lastPathComponent }
let request = VNGeneratePersonSegmentationRequest()
request.qualityLevel = .balanced
request.usesCPUOnly = true
request.outputPixelFormat = kCVPixelFormatType_OneComponent8
for image in pictures {
    try autoreleasepool {
        try VNImageRequestHandler(url: image, orientation: .up).perform([request])
        guard let mask = request.results?.first?.pixelBuffer,
              CVPixelBufferLockBaseAddress(mask, .readOnly) == kCVReturnSuccess else { return }
        defer { CVPixelBufferUnlockBaseAddress(mask, .readOnly) }
        let width = CVPixelBufferGetWidth(mask), height = CVPixelBufferGetHeight(mask)
        let stride = CVPixelBufferGetBytesPerRow(mask)
        guard let address = CVPixelBufferGetBaseAddress(mask) else { return }
        var pgm = Data("P5\n\(width) \(height)\n255\n".utf8)
        for row in 0..<height {
            pgm.append(address.advanced(by: row * stride).assumingMemoryBound(to: UInt8.self), count: width)
        }
        try pgm.write(to: output.appending(path: image.deletingPathExtension().lastPathComponent + ".pgm"))
    }
}
print("Processed \(pictures.count) camera frames.")
