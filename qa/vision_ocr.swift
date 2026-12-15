import Foundation
import Vision
import AppKit

func ocrImage(at path: String) -> [String] {
    guard let image = NSImage(contentsOfFile: path),
          let tiff = image.tiffRepresentation,
          let bitmap = NSBitmapImageRep(data: tiff),
          let cgImage = bitmap.cgImage else {
        return []
    }
    var lines: [String] = []
    let request = VNRecognizeTextRequest { req, _ in
        guard let obs = req.results as? [VNRecognizedTextObservation] else { return }
        for o in obs {
            if let top = o.topCandidates(1).first {
                lines.append(top.string)
            }
        }
    }
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = false
    let handler = VNImageRequestHandler(cgImage: cgImage, options: [:])
    try? handler.perform([request])
    return lines
}

var out: [String: [String]] = [:]
for arg in CommandLine.arguments.dropFirst() {
    out[arg] = ocrImage(at: arg)
}
if let data = try? JSONSerialization.data(withJSONObject: out, options: []),
   let s = String(data: data, encoding: .utf8) {
    print(s)
}
