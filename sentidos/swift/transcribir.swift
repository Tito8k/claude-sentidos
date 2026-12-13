// transcribir.swift — voz a texto EN EL DISPOSITIVO con Speech (sin nube, sin costo). Uso: transcribir audio.wav [es-ES]
import Foundation
import Speech

let args = CommandLine.arguments
guard args.count > 1 else { print("{\"error\":\"falta el audio\"}"); exit(1) }
let url = URL(fileURLWithPath: args[1])
let idioma = args.count > 2 ? args[2] : "es-ES"
let sem = DispatchSemaphore(value: 0)
var permiso = SFSpeechRecognizerAuthorizationStatus.notDetermined
SFSpeechRecognizer.requestAuthorization { s in permiso = s; sem.signal() }
_ = sem.wait(timeout: .now() + 30)
guard permiso == .authorized else {
    print("{\"error\":\"sin permiso de Reconocimiento de voz (Ajustes → Privacidad → Reconocimiento de voz)\"}"); exit(2)
}
guard let rec = SFSpeechRecognizer(locale: Locale(identifier: idioma)) else { print("{\"error\":\"idioma no disponible\"}"); exit(3) }
let req = SFSpeechURLRecognitionRequest(url: url)
req.requiresOnDeviceRecognition = rec.supportsOnDeviceRecognition
req.shouldReportPartialResults = false
req.addsPunctuation = true
var salida: [String: Any] = ["idioma": idioma, "en_dispositivo": rec.supportsOnDeviceRecognition]
let fin = DispatchSemaphore(value: 0)
rec.recognitionTask(with: req) { res, err in
    if let r = res, r.isFinal {
        salida["texto"] = r.bestTranscription.formattedString
        salida["segmentos"] = r.bestTranscription.segments.map { ["t": ($0.timestamp * 100).rounded() / 100, "dur": ($0.duration * 100).rounded() / 100, "palabra": $0.substring] }
        fin.signal()
    } else if let e = err {
        salida["error"] = e.localizedDescription
        fin.signal()
    }
}
while fin.wait(timeout: .now() + 0.1) == .timedOut { RunLoop.current.run(until: Date().addingTimeInterval(0.1)) }
print(String(data: try! JSONSerialization.data(withJSONObject: salida), encoding: .utf8)!)
