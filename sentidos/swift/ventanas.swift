// ventanas.swift — lista las ventanas visibles (app, título, id, posición) para capturar solo una. Sin permisos especiales
// salvo «Grabación de pantalla» si se quieren los títulos.
import Foundation
import CoreGraphics

let info = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID) as? [[String: Any]] ?? []
var lista: [[String: Any]] = []
for w in info {
    guard (w[kCGWindowLayer as String] as? Int) == 0 else { continue }
    let b = w[kCGWindowBounds as String] as? [String: Double] ?? [:]
    lista.append(["id": w[kCGWindowNumber as String] as? Int ?? 0, "app": w[kCGWindowOwnerName as String] as? String ?? "",
                  "titulo": w[kCGWindowName as String] as? String ?? "",
                  "x": Int(b["X"] ?? 0), "y": Int(b["Y"] ?? 0), "ancho": Int(b["Width"] ?? 0), "alto": Int(b["Height"] ?? 0)])
}
print(String(data: try! JSONSerialization.data(withJSONObject: lista), encoding: .utf8)!)
