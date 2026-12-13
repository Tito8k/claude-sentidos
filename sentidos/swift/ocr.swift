// ocr.swift — texto de una imagen con Vision (local, gratis). Uso: swift ocr.swift imagen.png [es-ES,en-US]
import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
guard args.count > 1, let img = NSImage(contentsOfFile: args[1]),
      let cg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    print("{\"error\":\"no se pudo abrir la imagen\"}"); exit(1)
}
let idiomas = args.count > 2 ? args[2].split(separator: ",").map(String.init) : ["es-ES", "en-US"]
let req = VNRecognizeTextRequest()
req.recognitionLevel = .accurate
req.usesLanguageCorrection = true
req.recognitionLanguages = idiomas
try? VNImageRequestHandler(cgImage: cg, options: [:]).perform([req])
var lineas: [[String: Any]] = []
for obs in req.results ?? [] {
    guard let top = obs.topCandidates(1).first else { continue }
    let b = obs.boundingBox
    lineas.append(["texto": top.string, "confianza": (top.confidence * 100).rounded() / 100,
                   "caja": [Int(b.minX * Double(cg.width)), Int((1 - b.maxY) * Double(cg.height)),
                            Int(b.width * Double(cg.width)), Int(b.height * Double(cg.height))]])
}
let out = try! JSONSerialization.data(withJSONObject: ["ancho": cg.width, "alto": cg.height, "lineas": lineas])
print(String(data: out, encoding: .utf8)!)
