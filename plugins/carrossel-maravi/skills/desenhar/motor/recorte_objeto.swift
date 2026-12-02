// carrossel maravi: a máscara do objeto da foto pelo Vision da Apple (o "recortar objeto" do Fotos, macOS 14+).
//
//   recorte-objeto <foto> <saida> [x y]
//
// Grava em <saida> a máscara do tamanho da foto: uma linha "largura altura\n" e depois largura × altura floats de
// 32 bits (little-endian), de 0 (fundo) a 1 (objeto), linha a linha de cima pra baixo. Com x y (frações da foto,
// a partir do canto de cima à esquerda), fica com o objeto que contém o ponto (ou o mais perto dele); sem ponto,
// com o objeto principal (o maior, mais os que têm pelo menos um quarto do tamanho dele).
// Saída: 0 deu certo; 3 macOS antigo; 4 o Vision falhou; 5 nenhum objeto na foto; 6 nenhum objeto no ponto.
// Não baixa nada e não usa a internet.

import CoreVideo
import Foundation
import Vision

func sair(_ msg: String, _ codigo: Int32) -> Never {
    FileHandle.standardError.write((msg + "\n").data(using: .utf8)!)
    exit(codigo)
}

let args = CommandLine.arguments
if args.count != 3 && args.count != 5 {
    sair("uso: recorte-objeto <foto> <saida> [x y]", 2)
}
var ponto: (Double, Double)? = nil
if args.count == 5 {
    guard let x = Double(args[3]), let y = Double(args[4]) else { sair("ponto inválido", 2) }
    ponto = (x, y)
}

guard #available(macOS 14.0, *) else { sair("o recorte de objeto do Vision pede o macOS 14 ou mais novo", 3) }

let handler = VNImageRequestHandler(url: URL(fileURLWithPath: args[1]), options: [:])
let pedido = VNGenerateForegroundInstanceMaskRequest()
do {
    try handler.perform([pedido])
} catch {
    sair("o Vision falhou: \(error.localizedDescription)", 4)
}
guard let obs = pedido.results?.first, !obs.allInstances.isEmpty else { sair("nenhum objeto na foto", 5) }

// os rótulos de cada instância (0 = fundo), numa grade menor que a foto
let rotulos = obs.instanceMask
CVPixelBufferLockBaseAddress(rotulos, .readOnly)
let w = CVPixelBufferGetWidth(rotulos)
let h = CVPixelBufferGetHeight(rotulos)
let passo = CVPixelBufferGetBytesPerRow(rotulos)
let base = CVPixelBufferGetBaseAddress(rotulos)!.assumingMemoryBound(to: UInt8.self)
var area = [Int](repeating: 0, count: 256)
for yy in 0..<h {
    for xx in 0..<w { area[Int(base[yy * passo + xx])] += 1 }
}
var escolhidos = IndexSet()
if let (fx, fy) = ponto {
    let px = min(w - 1, max(0, Int(fx * Double(w))))
    let py = min(h - 1, max(0, Int(fy * Double(h))))
    var rotulo = Int(base[py * passo + px])
    if rotulo == 0 {
        // o ponto caiu no fundo: o objeto mais perto, até 6% da diagonal da grade
        let raio = Int(0.06 * Double(w * w + h * h).squareRoot())
        var melhor = Int.max
        for yy in max(0, py - raio)...min(h - 1, py + raio) {
            for xx in max(0, px - raio)...min(w - 1, px + raio) {
                let r = Int(base[yy * passo + xx])
                let d = (xx - px) * (xx - px) + (yy - py) * (yy - py)
                if r != 0 && d < melhor && d <= raio * raio {
                    melhor = d
                    rotulo = r
                }
            }
        }
    }
    if rotulo == 0 {
        CVPixelBufferUnlockBaseAddress(rotulos, .readOnly)
        sair("nenhum objeto no ponto", 6)
    }
    escolhidos.insert(rotulo)
} else {
    let maior = obs.allInstances.map { area[$0] }.max() ?? 0
    for i in obs.allInstances where area[i] * 4 >= maior { escolhidos.insert(i) }
}
CVPixelBufferUnlockBaseAddress(rotulos, .readOnly)

let mascara: CVPixelBuffer
do {
    mascara = try obs.generateScaledMaskForImage(forInstances: escolhidos, from: handler)
} catch {
    sair("o Vision falhou: \(error.localizedDescription)", 4)
}
CVPixelBufferLockBaseAddress(mascara, .readOnly)
let mw = CVPixelBufferGetWidth(mascara)
let mh = CVPixelBufferGetHeight(mascara)
let mpasso = CVPixelBufferGetBytesPerRow(mascara)
let mbase = CVPixelBufferGetBaseAddress(mascara)!
var dados = Data("\(mw) \(mh)\n".utf8)
for yy in 0..<mh {
    dados.append(Data(bytes: mbase + yy * mpasso, count: mw * 4))   // OneComponent32Float
}
CVPixelBufferUnlockBaseAddress(mascara, .readOnly)
do {
    try dados.write(to: URL(fileURLWithPath: args[2]))
} catch {
    sair("não consegui gravar a máscara: \(error.localizedDescription)", 4)
}
