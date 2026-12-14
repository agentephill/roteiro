// Reads the text on screen in video frames with macOS Vision. Runs on the Mac, no network.
//   swiftc -O ocr.swift -o ocr     (the installer does this once)
//   ./ocr [--fast] frame1.jpg frame2.jpg ...   ->  "<file>\t<line of text>", top to bottom
//   --fast: quicker, rougher reading, used only to spot when the text on screen changes
import Foundation
import ImageIO
import Vision

var args = Array(CommandLine.arguments.dropFirst())
let fast = args.first == "--fast"
if fast { args.removeFirst() }
for path in args {
    let url = URL(fileURLWithPath: path)
    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
          let image = CGImageSourceCreateImageAtIndex(src, 0, nil) else {
        FileHandle.standardError.write("ocr: nao li \(path)\n".data(using: .utf8)!)
        continue
    }
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = fast ? .fast : .accurate
    request.usesLanguageCorrection = !fast
    if #available(macOS 13.0, *), !fast {
        request.automaticallyDetectsLanguage = true
    }
    do {
        try VNImageRequestHandler(cgImage: image, options: [:]).perform([request])
    } catch {
        FileHandle.standardError.write("ocr: falhou em \(path): \(error)\n".data(using: .utf8)!)
        continue
    }
    // Vision's origin is bottom-left: a higher minY is higher on screen
    let found = (request.results ?? []).sorted { $0.boundingBox.minY > $1.boundingBox.minY }
    for obs in found {
        guard let best = obs.topCandidates(1).first, best.confidence >= 0.4 else { continue }
        let text = best.string.replacingOccurrences(of: "\t", with: " ")
            .replacingOccurrences(of: "\n", with: " ")
        print("\(url.lastPathComponent)\t\(text)")
    }
}
