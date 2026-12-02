"""Recorte de objeto (`cm recorte objeto`): o produto, a xícara, o livro ou a planta da foto num PNG transparente,
pra ele saltar do card (peça `desenho`) ou entrar numa colagem.

O recorte de pessoa (`foto.recorte`, MODNet) continua só pra gente. Este acha o objeto:

1. no Mac 14 ou mais novo, pelo Vision da Apple (o "recortar objeto" do Fotos): um script Swift pequeno que vem
   no plugin (`recorte_objeto.swift`), compilado uma vez em `<dados>/bin/` com o `swiftc` do computador. Não
   baixa nada. Sem Swift (ou com o Vision falhando), passa pro 2;
2. nos outros casos, pelo U²-Netp (Apache 2.0, 4,6 MB), um modelo de primeiro plano geral que roda no
   onnxruntime e é baixado na primeira vez pra `<dados>/modelos/u2netp.onnx`, como o MODNet: revisão fixa,
   SHA-256 e teto de tamanho.

Por que o U²-Netp e não o IS-Net ou o BiRefNet-lite: é 40 a 50 vezes menor (4,6 MB contra 176 e 224 MB em
fp32; as versões fp16 não rodam em toda CPU), roda em menos de um segundo em qualquer computador, a licença é
limpa (Apache 2.0, a mesma do U²-Net original), e o caso daqui é objeto sobre fundo de foto de produto, onde os
maiores ganham pouco: o que eles fazem melhor é cabelo e detalhe fino. Quem tem Mac usa o Vision, que é melhor
que os três.

A dica: `ponto` (x, y em frações da foto) fica com o objeto que contém o ponto; `caixa` (x, y, l, a) recorta só
dentro dela; sem dica, o objeto principal. A borda sai suave (um pouco de feather), sem halo: a máscara encolhe
um tiquinho antes de suavizar, e a cor da borda vem de dentro do objeto, não do fundo.

O PNG vai pra `recortes/<foto>-<chave>.png` na pasta do projeto, já aparado em volta do objeto. A chave sai do
conteúdo da foto, da dica e do motor: o mesmo pedido não roda de novo. A pasta `recortes/` fica fora da análise
do `conferir`, como `marca/` e `repertorio/`.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFilter

from motor import dados_dir, dentro, foto, gravar_por_troca, sistema
from motor.foto import ErroFoto

PASTA = "recortes"
SWIFT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "recorte_objeto.swift")
VERSAO = 1                      # muda quando o acabamento muda: os recortes guardados são refeitos
# revisão fixa do repositório (o commit) e o SHA-256 do arquivo; o mesmo u2netp.onnx que o rembg publica
URL_U2NETP = ("https://huggingface.co/BritishWerewolf/U-2-Netp/resolve/7112208dbac3a3642496c8d54e2f0f9bb3dc1dc8"
              "/onnx/model.onnx")
SHA256_U2NETP = "309c8469258dda742793dce0ebea8e6dd393174f89934733ecc8b14c76f4ddd8"
LIMITE_U2NETP = 6 * 1024 * 1024
LADO_U2NETP = 320
MEDIA = (0.485, 0.456, 0.406)
DESVIO = (0.229, 0.224, 0.225)
LIMIAR = 0.5                    # da máscara suave pro "é objeto"
MIN_PEDACO = 0.1                # pedaço do objeto menor que isto (do maior) é sujeira e sai
RAIO_DO_PONTO = 0.06            # fração da diagonal: o ponto no fundo pega o objeto mais perto até aqui
TEMPO_SWIFT = 600               # s pra compilar (o swiftc é lento na primeira vez)
TEMPO_VISION = 120
MOTORES = ("auto", "vision", "onnx")
LADO_TRABALHO = 2048            # px: a máscara é achada e acabada neste tamanho (foto de câmera não estoura a memória)
LADO_FINAL = 3000               # px: o PNG do recorte (é pra um card de 1080)
AREA_MINIMA = 0.004             # fração da foto: menos que isto de objeto cheio é "não achei objeto"
LADO_MINIMO_OBJ = 0.03          # fração do lado: objeto mais estreito que isto é uma tira, não um objeto
_sessao = None


# ---------------------------------------------------------------- dica

def _fracoes(texto, n, nome):
    """'0.4,0.5' -> (0.4, 0.5), conferindo que são n números de 0 a 1."""
    try:
        v = tuple(float(p) for p in str(texto).split(","))
    except ValueError:
        v = ()
    if len(v) != n or any(not 0 <= x <= 1 for x in v):
        exemplo = "0.4,0.5" if n == 2 else "0.1,0.2,0.5,0.6"
        raise ErroFoto("--%s: precisa de %d números de 0 a 1 separados por vírgula, em frações da foto (ex.: %s)"
                       % (nome, n, exemplo))
    return v


def ler_ponto(texto):
    return None if texto is None else _fracoes(texto, 2, "ponto")


def ler_caixa(texto):
    if texto is None:
        return None
    x, y, l, a = _fracoes(texto, 4, "caixa")
    if l <= 0 or a <= 0 or x + l > 1 + 1e-9 or y + a > 1 + 1e-9:
        raise ErroFoto("--caixa: x + l e y + a cabem na foto (até 1), com largura e altura maiores que 0")
    return x, y, l, a


# ---------------------------------------------------------------- Vision (Mac)

def _tem_vision():
    if not sistema.mac():
        return False
    try:
        import platform
        return int(platform.mac_ver()[0].split(".")[0]) >= 14
    except (ValueError, IndexError):
        return False


def _swiftc():
    return shutil.which("swiftc") or (shutil.which("xcrun") and "xcrun")


def _programa():
    """O executável do recorte pelo Vision, compilado uma vez (e de novo quando o script muda); None se não dá."""
    if not _tem_vision():
        return None
    with open(SWIFT, "rb") as f:
        chave = hashlib.sha256(f.read()).hexdigest()[:12]
    pasta = os.path.join(dados_dir(), "bin")
    exe = os.path.join(pasta, "recorte-objeto-%s" % chave)
    if os.path.isfile(exe):
        return exe
    compilador = _swiftc()
    if not compilador:
        return None
    os.makedirs(pasta, exist_ok=True)
    # temporário único na mesma pasta e troca atômica: dois recortes ao mesmo tempo não se atropelam, e quem
    # perde a corrida usa o executável que o outro deixou pronto
    fd, tmp = tempfile.mkstemp(prefix=".recorte-objeto-", suffix=".compilando", dir=pasta)
    os.close(fd)
    cmd = ([compilador] if compilador != "xcrun" else ["xcrun", "swiftc"]) + ["-O", SWIFT, "-o", tmp]
    try:
        r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=TEMPO_SWIFT)
        if r.returncode == 0 and os.path.getsize(tmp) > 0:
            os.chmod(tmp, 0o755)
            os.replace(tmp, exe)
    except (OSError, subprocess.SubprocessError):
        pass
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return exe if os.path.isfile(exe) else None


def _mascara_vision(img, ponto):
    """Máscara (numpy float, 0 a 1, do tamanho da imagem) pelo Vision; None se o Vision não está disponível.
    ErroFoto quando ele roda e não acha objeto (no ponto, ou na foto)."""
    import numpy as np
    exe = _programa()
    if exe is None:
        return None
    with tempfile.TemporaryDirectory(prefix="cm-objeto-") as tmp:
        entrada, saida = os.path.join(tmp, "foto.png"), os.path.join(tmp, "mascara.bin")
        img.save(entrada)
        cmd = [exe, entrada, saida] + (["%.6f" % ponto[0], "%.6f" % ponto[1]] if ponto else [])
        try:
            r = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=TEMPO_VISION)
        except (OSError, subprocess.SubprocessError):
            return None
        if r.returncode == 6:
            raise ErroFoto("não achei objeto nesse ponto da foto: aponte pro meio do objeto (--ponto x,y em frações "
                           "da foto) ou marque a caixa em volta dele (--caixa x,y,l,a)")
        if r.returncode == 5:
            raise ErroFoto("não achei objeto nenhum nessa foto pra recortar")
        if r.returncode != 0 or not os.path.isfile(saida):
            return None
        with open(saida, "rb") as f:
            l, a = (int(v) for v in f.readline().split())
            m = np.frombuffer(f.read(), np.float32)
    if m.size != l * a:
        return None
    m = m.reshape(a, l)
    if (l, a) != img.size:
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize(img.size, Image.BILINEAR), np.float32) / 255
    return np.clip(m, 0, 1)


# ---------------------------------------------------------------- U²-Netp (onnxruntime)

def _modelo():
    global _sessao
    if _sessao is None:
        pasta = os.path.join(dados_dir(), "modelos")
        os.makedirs(pasta, exist_ok=True)
        caminho = os.path.join(pasta, "u2netp.onnx")
        if not os.path.exists(caminho):
            foto.baixar_modelo(URL_U2NETP, SHA256_U2NETP, caminho, "o modelo que recorta o objeto da foto",
                               LIMITE_U2NETP)
        import onnxruntime as ort
        opcoes = ort.SessionOptions()
        opcoes.log_severity_level = 3
        try:
            _sessao = ort.InferenceSession(caminho, opcoes, providers=["CPUExecutionProvider"])
        except Exception as e:
            raise ErroFoto("o modelo que recorta o objeto está estragado (%s). Apague o arquivo %s e tente de novo "
                           "pra baixar outra vez." % (e, caminho))
    return _sessao


def _mascara_onnx(img):
    """Máscara (numpy float, 0 a 1, do tamanho da imagem) do primeiro plano, pelo U²-Netp."""
    import numpy as np
    pequena = img.convert("RGB").resize((LADO_U2NETP, LADO_U2NETP), Image.LANCZOS)
    x = np.asarray(pequena, np.float32)
    x = x / max(float(x.max()), 1e-6)
    x = (x - np.array(MEDIA, np.float32)) / np.array(DESVIO, np.float32)
    modelo = _modelo()
    try:
        saida = modelo.run(None, {modelo.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0]
    except Exception as e:
        raise ErroFoto("o modelo que recorta o objeto falhou (%s). Tente de novo; se repetir, exporte a foto em "
                       "JPG menor." % (str(e).splitlines() or [type(e).__name__])[0])
    m = np.asarray(saida, np.float32).reshape(saida.shape[-2], saida.shape[-1])
    menor, maior = float(m.min()), float(m.max())
    m = (m - menor) / (maior - menor) if maior - menor > 1e-6 else np.zeros_like(m)
    grande = Image.fromarray((m * 255).astype(np.uint8)).resize(img.size, Image.BICUBIC)
    return np.asarray(grande, np.float32) / 255


# ---------------------------------------------------------------- pedaços (pra o ponto e a sujeira)

def _pedacos(binaria):
    """(rotulos, areas): cada pedaço ligado da máscara binária ganha um número (1, 2…); 0 é o fundo."""
    import numpy as np
    a, l = binaria.shape
    rotulos = np.zeros((a, l), np.int32)
    areas = [0]
    atual = 0
    for y0 in range(a):
        linha = binaria[y0]
        if not linha.any():
            continue
        for x0 in np.flatnonzero(linha & (rotulos[y0] == 0)):
            if rotulos[y0, x0]:
                continue
            atual += 1
            pilha, area = [(y0, x0)], 0
            rotulos[y0, x0] = atual
            while pilha:
                y, x = pilha.pop()
                area += 1
                for yy, xx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    if 0 <= yy < a and 0 <= xx < l and binaria[yy, xx] and not rotulos[yy, xx]:
                        rotulos[yy, xx] = atual
                        pilha.append((yy, xx))
            areas.append(area)
    return rotulos, areas


def _escolher(m, ponto):
    """A máscara só com o objeto do ponto (ou, sem ponto, sem a sujeira pequena). Os pedaços são achados numa
    versão reduzida da máscara (rápido), e a máscara suave fica onde o pedaço escolhido está."""
    import numpy as np
    a, l = m.shape
    esc = min(1.0, 400.0 / max(a, l))
    pa, pl = max(1, int(round(a * esc))), max(1, int(round(l * esc)))
    pequena = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((pl, pa), Image.BILINEAR)) >= LIMIAR * 255
    rotulos, areas = _pedacos(pequena)
    if len(areas) <= 1:
        raise ErroFoto("não achei objeto nenhum nessa foto pra recortar")
    if ponto is None:
        maior = max(areas[1:])
        fica = [i for i in range(1, len(areas)) if areas[i] >= MIN_PEDACO * maior]
    else:
        px = min(pl - 1, int(ponto[0] * pl))
        py = min(pa - 1, int(ponto[1] * pa))
        r = int(rotulos[py, px])
        if r == 0:
            ys, xs = np.nonzero(rotulos)
            d = (xs - px) ** 2 + (ys - py) ** 2
            k = int(np.argmin(d))
            if d[k] <= (RAIO_DO_PONTO ** 2) * (pl * pl + pa * pa):
                r = int(rotulos[ys[k], xs[k]])
        if r == 0:
            raise ErroFoto("não achei objeto nesse ponto da foto: aponte pro meio do objeto (--ponto x,y em frações "
                           "da foto) ou marque a caixa em volta dele (--caixa x,y,l,a)")
        fica = [r]
    escolhida = Image.fromarray((np.isin(rotulos, fica) * 255).astype(np.uint8))
    # a área escolhida, na escala da foto e com folga pra a borda suave caber
    folga = max(3, int(round(3 / esc)) | 1)
    area = escolhida.resize((l, a), Image.NEAREST).filter(ImageFilter.MaxFilter(min(folga, 31)))
    return m * (np.asarray(area, np.float32) / 255)


# ---------------------------------------------------------------- acabamento

def acabar(img, m):
    """RGBA da foto com a máscara `m` (0 a 1): borda suave e sem halo.

    A parte certa do objeto (máscara de 0,5 pra cima) encolhe uns px e é suavizada com o mesmo raio: a borda
    suave cai em cima da borda de verdade, sem pegar o fundo. Onde o alfa não é cheio, a cor vem de dentro do
    objeto (média da cor do objeto em volta, pesada pela máscara), não da foto: é isso que tira o halo branco."""
    import numpy as np
    rgb = img.convert("RGB")
    lado = min(rgb.size)
    raio = max(1.0, lado / 500.0)
    encolhe = max(1, int(round(raio)))
    certa = Image.fromarray(((m >= LIMIAR) * 255).astype(np.uint8))
    nucleo = certa.filter(ImageFilter.MinFilter(2 * encolhe + 1))
    alfa = np.asarray(nucleo.filter(ImageFilter.GaussianBlur(raio)), np.float32) / 255
    alfa = np.clip((alfa - 0.02) / 0.96, 0, 1)          # o rabo quase zero do borrão vira 0 de verdade
    # cor de dentro: borrão da cor × núcleo dividido pelo borrão do núcleo; a cor vem de mais pra dentro ainda
    # (a borda da foto reduzida já mistura objeto e fundo)
    peso = np.asarray(nucleo.filter(ImageFilter.MinFilter(2 * encolhe + 1)), np.float32) / 255
    cor = np.asarray(rgb, np.float32)
    largo = ImageFilter.GaussianBlur(raio * 3)
    soma = np.stack([np.asarray(Image.fromarray(np.clip(cor[..., k] * peso, 0, 255).astype(np.uint8)).filter(largo),
                                np.float32) for k in range(3)], -1)
    pesos = np.asarray(Image.fromarray((peso * 255).astype(np.uint8)).filter(largo), np.float32)[..., None] / 255
    nucleo_px = peso > 0.5
    media = cor[nucleo_px].mean(axis=0) if nucleo_px.any() else cor.reshape(-1, 3).mean(axis=0)
    # longe do núcleo (o rabo do borrão) a cor é a média do objeto, nunca a do fundo
    de_dentro = np.where(pesos > 0.02, soma / np.maximum(pesos, 1e-3), media)
    cheio = (alfa >= 0.999)[..., None]
    final = np.where(cheio | (peso[..., None] > 0.5), cor, de_dentro)
    saida = np.dstack([np.clip(final, 0, 255).astype(np.uint8), (alfa * 255 + 0.5).astype(np.uint8)])
    return Image.fromarray(saida).convert("RGBA")


def _reduzir(img, lado):
    """A imagem com no máximo `lado` px no lado maior (a mesma, se já cabe)."""
    if max(img.size) <= lado:
        return img
    k = lado / float(max(img.size))
    return img.resize((max(1, round(img.width * k)), max(1, round(img.height * k))), Image.LANCZOS)


def _ampliar(rgba_trab, img):
    """O recorte acabado no tamanho de trabalho levado pro tamanho final: o alfa ampliado, a cor da foto final onde
    o objeto é cheio e a cor de dentro (sem halo) na borda."""
    import numpy as np
    if rgba_trab.size == img.size:
        return rgba_trab
    alfa = rgba_trab.getchannel("A").resize(img.size, Image.BILINEAR)
    a = np.asarray(alfa)
    # a cor da borda ampliada pré-multiplicada pelo alfa: o fundo (alfa 0) não entra na mistura
    t = np.asarray(rgba_trab).astype(np.float32)
    pre = Image.fromarray(np.clip(t[..., :3] * t[..., 3:] / 255.0, 0, 255).astype(np.uint8)).resize(img.size, Image.BILINEAR)
    borda = np.asarray(pre, np.float32) / np.maximum(a[..., None].astype(np.float32) / 255.0, 1e-3)
    cor = np.where((a >= 255)[..., None], np.asarray(img), np.clip(borda, 0, 255).astype(np.uint8))
    return Image.fromarray(np.dstack([cor, a]).astype(np.uint8)).convert("RGBA")


def _conferir_forma(aparado, L, A):
    """Uma máscara quase vazia ou de forma degenerada (uma tira fina) não é objeto: foto lisa, em branco."""
    import numpy as np
    cheio = int((np.asarray(aparado.getchannel("A")) >= 128).sum())
    if cheio < AREA_MINIMA * L * A or min(aparado.width / float(L), aparado.height / float(A)) < LADO_MINIMO_OBJ:
        raise ErroFoto("não achei objeto nenhum nessa foto pra recortar")


def _aparar(rgba, folga):
    """Corta a imagem em volta do que não é transparente, com `folga` px. (imagem, (x, y) do corte na foto)."""
    caixa = rgba.getchannel("A").point(lambda v: 255 if v > 0 else 0).getbbox()
    if caixa is None:
        raise ErroFoto("não sobrou nada do objeto depois do recorte: tente outro ponto ou outra caixa")
    x0, y0 = max(0, caixa[0] - folga), max(0, caixa[1] - folga)
    x1, y1 = min(rgba.width, caixa[2] + folga), min(rgba.height, caixa[3] + folga)
    return rgba.crop((x0, y0, x1, y1)), (x0, y0)


# ---------------------------------------------------------------- tudo junto

def _chave(dados_da_foto, ponto, caixa, motor):
    dica = json.dumps({"ponto": ponto, "caixa": caixa, "motor": motor, "versao": VERSAO}, sort_keys=True)
    return hashlib.sha256(dados_da_foto + b"\0" + dica.encode("utf-8")).hexdigest()[:10]


def _qual_motor(pedido):
    if pedido not in MOTORES:
        raise ErroFoto("--motor: use auto, vision ou onnx")
    if pedido == "vision" and not _tem_vision():
        raise ErroFoto("o recorte pelo Vision só existe no Mac com macOS 14 ou mais novo: use --motor onnx")
    if pedido == "auto":
        return "vision" if _tem_vision() and _swiftc() else "onnx"
    return pedido


def recortar(pasta_prj, arquivo, ponto=None, caixa=None, motor="auto"):
    """Recorta o objeto da foto `arquivo` (de fotos/) e devolve {"arquivo": "recortes/x-<chave>.png", "l", "a",
    "na_foto": {x, y, l, a} em frações, "motor", "novo"}."""
    import numpy as np
    pasta_prj = os.path.abspath(pasta_prj)
    nome, caminho, _ = foto._foto_do_projeto(pasta_prj, arquivo)
    if ponto is not None and caixa is not None and not (caixa[0] <= ponto[0] <= caixa[0] + caixa[2]
                                                         and caixa[1] <= ponto[1] <= caixa[1] + caixa[3]):
        raise ErroFoto("o --ponto está fora da --caixa: ponha o ponto dentro dela, ou use só um dos dois")
    escolhido = _qual_motor(motor)
    with open(caminho, "rb") as f:
        dados = f.read()
    destino_rel = "%s/%s-%s.png" % (PASTA, os.path.splitext(nome)[0], _chave(dados, ponto, caixa, escolhido))
    pasta = os.path.join(pasta_prj, PASTA)
    if os.path.lexists(pasta) and (os.path.islink(pasta) or not dentro(pasta, pasta_prj)):
        raise ErroFoto("a pasta %s/ do projeto é um atalho. Apague esse atalho e rode de novo: o plugin só grava "
                       "dentro da pasta do projeto." % PASTA)
    destino = os.path.join(pasta_prj, destino_rel)
    meta = os.path.join(pasta, "." + os.path.basename(destino) + ".json")   # o que o recorte mediu (escondido)
    if os.path.isfile(destino) and os.path.isfile(meta):
        try:
            with open(meta, encoding="utf-8") as f:
                return dict(json.load(f), novo=False)
        except (OSError, ValueError):
            pass
    # a foto no tamanho do PNG final (até LADO_FINAL) e, pra achar e acabar a máscara, até LADO_TRABALHO
    img = _reduzir(foto.abrir_orientada(caminho, LADO_FINAL).convert("RGB"), LADO_FINAL)
    L, A = img.size
    trab = _reduzir(img, LADO_TRABALHO)
    Lt, At = trab.size
    if caixa is not None:
        cx0, cy0 = int(round(caixa[0] * Lt)), int(round(caixa[1] * At))
        cx1, cy1 = max(cx0 + 1, int(round((caixa[0] + caixa[2]) * Lt))), max(cy0 + 1, int(round((caixa[1] + caixa[3]) * At)))
        pedaco = trab.crop((cx0, cy0, cx1, cy1))
    else:
        cx0, cy0, pedaco = 0, 0, trab
    p_local = None
    if ponto is not None:
        p_local = ((ponto[0] * Lt - cx0) / pedaco.width, (ponto[1] * At - cy0) / pedaco.height)
    m = _mascara_vision(pedaco, p_local) if escolhido == "vision" else None
    if m is None:
        if motor == "vision":
            raise ErroFoto("o Vision não conseguiu recortar (falta o Swift? rode xcode-select --install): use "
                           "--motor onnx")
        escolhido = "onnx"
        m = _mascara_onnx(pedaco)
    if escolhido == "onnx" or ponto is None:
        m = _escolher(m, p_local)
    cheia = np.zeros((At, Lt), np.float32)
    cheia[cy0:cy0 + pedaco.height, cx0:cx0 + pedaco.width] = m
    rgba = _ampliar(acabar(trab, cheia), img)
    folga = max(2, int(round(min(L, A) / 250)))
    aparado, (ox, oy) = _aparar(rgba, folga)
    _conferir_forma(aparado, L, A)
    resultado = {"arquivo": destino_rel, "l": aparado.width, "a": aparado.height, "motor": escolhido,
                 "na_foto": {"x": round(ox / L, 4), "y": round(oy / A, 4), "l": round(aparado.width / L, 4),
                             "a": round(aparado.height / A, 4)}}
    os.makedirs(pasta, exist_ok=True)
    gravar_por_troca(destino, lambda t: aparado.save(t, format="PNG"))

    def escrever(t):
        with open(t, "w", encoding="utf-8") as f:
            json.dump(resultado, f, ensure_ascii=False)
    gravar_por_troca(meta, escrever)
    return dict(resultado, novo=True)


def descrever(r):
    """A linha que o `cm recorte objeto` imprime depois do caminho."""
    return "%d × %d px (%s)%s: use numa peça desenho com a proporção dele, ou na colagem" % (
        r["l"], r["a"], "Vision" if r["motor"] == "vision" else "modelo U²-Netp", "" if r["novo"] else ", já estava pronto")


if __name__ == "__main__":  # pragma: no cover
    sys.exit("use pelo cli.py")
