"""Fotos: importar, achar a pessoa e o rosto, achar a área calma e medir a luz.

Tudo que é devolvido ou guardado é relativo à pasta do projeto (`fotos/x.jpg`).
A análise fica em `fotos/.analise/<arquivo>.json` e o recorte da pessoa em
`fotos/.analise/<arquivo>.recorte.png`, com o mesmo tamanho em pixels da foto.

A pessoa é achada com o MODNet (Apache 2.0), que roda no computador via onnxruntime;
o modelo (25 MB) é baixado na primeira vez para `<dados>/modelos/modnet.onnx`.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

from PIL import Image, ImageOps

from . import dados_dir

URL_MODELO = "https://huggingface.co/Xenova/modnet/resolve/main/onnx/model.onnx"
EXTENSOES = (".jpg", ".jpeg", ".png", ".webp", ".heic")
LADO_MAXIMO = 2400
LADO_MODELO = 512
MINIMO_PESSOA = 0.05            # fração da imagem na máscara abaixo da qual não há pessoa
GRADE_COLUNAS, GRADE_LINHAS = 12, 15
MIN_LARGURA, MIN_ALTURA = 1 / 3.0, 0.15      # 4 de 12 colunas; 15% da altura
COBERTURA_PESSOA = 0.2          # célula da grade conta como pessoa acima de 20% dos pixels na máscara
DETALHE_MAXIMO = 0.3            # detalhe a partir do qual uma região não tem nada de calma
_sessao = None


class ErroFoto(Exception):
    pass


# ---------- importar ----------

def eh_foto(nome):
    return not nome.startswith(".") and nome.lower().endswith(EXTENSOES)


def _abrir(caminho):
    """Abre a imagem inteira na memória. HEIC: Pillow, depois `sips` no Mac."""
    nome = os.path.basename(caminho)
    erro = ErroFoto("não consegui abrir %s: exporte a foto em JPG" % nome)
    try:
        with Image.open(caminho) as img:
            img.load()
            return img
    except (OSError, ValueError, Image.DecompressionBombError):
        pass
    if caminho.lower().endswith(".heic") and sys.platform == "darwin" and shutil.which("sips"):
        with tempfile.TemporaryDirectory() as tmp:
            saida = os.path.join(tmp, "foto.jpg")
            r = subprocess.run(["sips", "-s", "format", "jpeg", caminho, "--out", saida],
                               capture_output=True)
            if r.returncode == 0 and os.path.exists(saida):
                try:
                    with Image.open(saida) as img:
                        img.load()
                        return img
                except (OSError, ValueError):
                    pass
    raise erro


def _tem_transparencia(img):
    if img.mode in ("RGBA", "LA"):
        return img.getchannel("A").getextrema()[0] < 255
    return img.mode == "P" and "transparency" in img.info


def _nome_livre(pasta, stem, ext):
    nome, n = stem + ext, 2
    while os.path.exists(os.path.join(pasta, nome)):
        nome = "%s-%d%s" % (stem, n, ext)
        n += 1
    return nome


def importar(origem, pasta_prj):
    """Copia a foto para `fotos/` (rotação EXIF aplicada, lado maior até 2400). Devolve `fotos/nome`."""
    if not os.path.isdir(pasta_prj):
        raise ErroFoto("não achei a pasta do projeto: %s" % pasta_prj)
    img = _abrir(origem)
    icc = img.info.get("icc_profile")
    img = ImageOps.exif_transpose(img)
    img.info.pop("exif", None)
    if max(img.size) > LADO_MAXIMO:
        esc = LADO_MAXIMO / max(img.size)
        img = img.resize((max(1, round(img.width * esc)), max(1, round(img.height * esc))), Image.LANCZOS)
    png = _tem_transparencia(img)
    img = img.convert("RGBA" if png else "RGB")
    pasta = os.path.join(pasta_prj, "fotos")
    os.makedirs(pasta, exist_ok=True)
    stem = os.path.splitext(os.path.basename(origem))[0].lower()
    nome = _nome_livre(pasta, stem, ".png" if png else ".jpg")
    opcoes = {"icc_profile": icc} if icc else {}
    if png:
        img.save(os.path.join(pasta, nome), "PNG", **opcoes)
    else:
        img.save(os.path.join(pasta, nome), "JPEG", quality=90, **opcoes)
    return "fotos/" + nome


# ---------- modelo ----------

def _baixar_modelo(caminho):
    tmp = caminho + ".baixando"
    try:
        with urllib.request.urlopen(URL_MODELO, timeout=120) as r, open(tmp, "wb") as f:
            esperado = r.headers.get("Content-Length")
            shutil.copyfileobj(r, f)
        if esperado is not None and os.path.getsize(tmp) != int(esperado):
            raise OSError("o download parou no meio (%d de %s bytes)" % (os.path.getsize(tmp), esperado))
        os.replace(tmp, caminho)
    except (urllib.error.URLError, OSError) as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise ErroFoto("não consegui baixar o modelo que acha a pessoa na foto (%s). "
                       "Conecte à internet e tente de novo." % e)


def _modelo():
    global _sessao
    if _sessao is None:
        pasta = os.path.join(dados_dir(), "modelos")
        os.makedirs(pasta, exist_ok=True)
        caminho = os.path.join(pasta, "modnet.onnx")
        if not os.path.exists(caminho):
            _baixar_modelo(caminho)
        import onnxruntime as ort
        opcoes = ort.SessionOptions()
        opcoes.log_severity_level = 3
        opcoes.intra_op_num_threads = max(1, (os.cpu_count() or 4) - 1)
        prefere = [p for p in ("CoreMLExecutionProvider", "CUDAExecutionProvider") if p in ort.get_available_providers()]
        try:
            _sessao = ort.InferenceSession(caminho, opcoes, providers=prefere + ["CPUExecutionProvider"])
        except Exception as e:
            raise ErroFoto("o modelo que acha a pessoa na foto está estragado (%s). Apague o arquivo %s "
                           "e tente de novo para baixar outra vez." % (e, caminho))
    return _sessao


def _tamanho_modelo(largura, altura, lado=LADO_MODELO):
    esc = lado / min(largura, altura)
    esc = min(esc, 1536.0 / max(largura, altura))
    return max(32, int(round(largura * esc / 32)) * 32), max(32, int(round(altura * esc / 32)) * 32)


def _mascara(img):
    """Máscara suave (0 a 1) da pessoa, na resolução do modelo (altura x largura)."""
    import numpy as np
    mw, mh = _tamanho_modelo(*img.size)
    pequena = img.convert("RGB").resize((mw, mh), Image.LANCZOS)
    x = np.asarray(pequena, np.float32) / 127.5 - 1.0
    saida = _modelo().run(None, {"input": x.transpose(2, 0, 1)[None]})[0][0, 0]
    return np.clip(saida, 0.0, 1.0)


# ---------- rosto ----------

def _frac(v):
    return round(float(v), 4)


def rosto_da_mascara(mascara):
    """Caixa da cabeça (frações) a partir da silhueta: topo + largura medida logo abaixo do topo."""
    import numpy as np
    m = np.asarray(mascara) > 0.5
    mh, mw = m.shape
    linhas = np.where(m.sum(axis=1) > max(3, 0.02 * mw))[0]
    if len(linhas) == 0:
        return None
    topo = int(linhas[0])
    lc = 0.1 * mw
    larguras, centros = [], []
    for _ in range(3):                    # repete pra convergir sem pegar os ombros
        ini = topo + int(0.35 * lc)
        larguras, centros = [], []
        for r in range(ini, min(mh, max(ini + 2, topo + int(0.75 * lc)))):
            cols = np.where(m[r])[0]
            if len(cols):
                larguras.append(cols[-1] - cols[0] + 1)
                centros.append((cols[-1] + cols[0]) / 2.0)
        if not larguras:
            return None
        lc = float(np.median(larguras))
    cx = float(np.median(centros))
    x0 = max(0.0, (cx - lc / 2) / mw)
    x1 = min(1.0, (cx + lc / 2) / mw)
    y0 = topo / float(mh)
    y1 = min(1.0, (topo + 1.3 * lc) / mh)
    return {"x": _frac(x0), "y": _frac(y0), "l": _frac(x1 - x0), "a": _frac(y1 - y0)}


def _caixa_da_pessoa(m):
    import numpy as np
    mh, mw = m.shape
    linhas = np.where(m.sum(axis=1) > max(2, 0.01 * mw))[0]
    colunas = np.where(m.sum(axis=0) > max(2, 0.01 * mh))[0]
    if len(linhas) == 0 or len(colunas) == 0:
        return None
    x0, x1 = colunas[0] / float(mw), (colunas[-1] + 1) / float(mw)
    y0, y1 = linhas[0] / float(mh), (linhas[-1] + 1) / float(mh)
    return {"x": _frac(x0), "y": _frac(y0), "l": _frac(x1 - x0), "a": _frac(y1 - y0)}


# ---------- luz e área calma ----------

def _luminancia(img, lado=None):
    import numpy as np
    img = img.convert("RGB")
    if lado:
        img = img.resize(lado, Image.BOX)
    a = np.asarray(img, np.float32) / 255.0
    return 0.299 * a[:, :, 0] + 0.587 * a[:, :, 1] + 0.114 * a[:, :, 2]


def lum_media(img):
    return float(_luminancia(img).mean())


def _iou(a, b):
    ix = max(0.0, min(a["x"] + a["l"], b["x"] + b["l"]) - max(a["x"], b["x"]))
    iy = max(0.0, min(a["y"] + a["a"], b["y"] + b["a"]) - max(a["y"], b["y"]))
    inter = ix * iy
    uniao = a["l"] * a["a"] + b["l"] * b["a"] - inter
    return inter / uniao if uniao > 0 else 0.0


def _tabela_somas(m):
    import numpy as np
    t = np.zeros((m.shape[0] + 1, m.shape[1] + 1), np.float64)
    t[1:, 1:] = m.cumsum(axis=0).cumsum(axis=1)
    return t


def _soma(t, c0, l0, c1, l1):
    return t[l1, c1] - t[l0, c1] - t[l1, c0] + t[l0, c0]


def areas_calmas(img, mascara):
    """Até 5 retângulos (frações da imagem) sem a pessoa, do mais liso pro mais cheio de detalhe."""
    import numpy as np
    nc, nl = GRADE_COLUNAS, GRADE_LINHAS
    lw, lh = nc * 20, nl * 20
    lum = _luminancia(img, (lw, lh))
    gy, gx = np.gradient(lum)
    grad = np.sqrt(gx ** 2 + gy ** 2)
    detalhe = np.zeros((nl, nc))
    brilho = np.zeros((nl, nc))
    for j in range(nl):
        for i in range(nc):
            bloco = (slice(j * 20, (j + 1) * 20), slice(i * 20, (i + 1) * 20))
            detalhe[j, i] = lum[bloco].std() + grad[bloco].mean()
            brilho[j, i] = lum[bloco].mean()
    ocupada = np.zeros((nl, nc), bool)
    if mascara is not None:
        m = np.asarray(mascara) > 0.5
        mh, mw = m.shape
        ls = np.linspace(0, mh, nl + 1).astype(int)
        cs = np.linspace(0, mw, nc + 1).astype(int)
        # a célula é "pessoa" se mais de 20% dos seus pixels estão na máscara (não pela caixa da pessoa)
        dentro = np.add.reduceat(np.add.reduceat(m.astype(np.int64), ls[:-1], axis=0), cs[:-1], axis=1)
        total = np.outer(np.diff(ls), np.diff(cs)).clip(min=1)
        ocupada = dentro / total > COBERTURA_PESSOA
    t_det, t_bri, t_oc = _tabela_somas(detalhe), _tabela_somas(brilho), _tabela_somas(ocupada)
    min_c = int(np.ceil(MIN_LARGURA * nc - 1e-9))
    min_l = int(np.ceil(MIN_ALTURA * nl - 1e-9))
    candidatas = []
    for c0 in range(nc):
        for c1 in range(c0 + min_c, nc + 1):
            for l0 in range(nl):
                for l1 in range(l0 + min_l, nl + 1):
                    if _soma(t_oc, c0, l0, c1, l1) > 0:
                        continue
                    n = (c1 - c0) * (l1 - l0)
                    medio = _soma(t_det, c0, l0, c1, l1) / n
                    nota = 1.0 - min(1.0, medio / DETALHE_MAXIMO)
                    area = n / float(nc * nl)
                    candidatas.append((nota + 0.3 * area, {
                        "x": _frac(c0 / float(nc)), "y": _frac(l0 / float(nl)),
                        "l": _frac((c1 - c0) / float(nc)), "a": _frac((l1 - l0) / float(nl)),
                        "nota": _frac(nota), "lum": _frac(_soma(t_bri, c0, l0, c1, l1) / n)}))
    candidatas.sort(key=lambda p: -p[0])
    escolhidas = []
    for _, cand in candidatas:
        if all(_iou(cand, e) <= 0.5 for e in escolhidas):
            escolhidas.append(cand)
            if len(escolhidas) == 5:
                break
    return escolhidas


# ---------- análise ----------

def _caminhos(pasta_prj, arquivo):
    nome = os.path.basename(arquivo)
    foto_ = os.path.join(pasta_prj, "fotos", nome)
    analise = os.path.join(pasta_prj, "fotos", ".analise")
    return nome, foto_, analise


def _abrir_da_pasta(caminho, nome):
    if not os.path.exists(caminho):
        raise ErroFoto("não achei a foto %s em fotos/" % nome)
    return _abrir(caminho)


def _gravar_json(caminho, dados):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    tmp = caminho + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=2)
    os.replace(tmp, caminho)


def analisar(pasta_prj, arquivo, refazer=False):
    """Onde estão a pessoa, o rosto e as áreas calmas; quão clara é a foto. Guarda em cache."""
    nome, caminho, pasta_analise = _caminhos(pasta_prj, arquivo)
    cache = os.path.join(pasta_analise, nome + ".json")
    if not refazer and os.path.exists(cache) and os.path.exists(caminho) \
            and os.path.getmtime(cache) >= os.path.getmtime(caminho):
        with open(cache, encoding="utf-8") as f:
            return json.load(f)
    img = _abrir_da_pasta(caminho, nome)
    suave = _mascara(img)
    binaria = suave > 0.5
    pessoa = rosto = None
    if binaria.mean() >= MINIMO_PESSOA:
        pessoa = _caixa_da_pessoa(binaria)
        if pessoa:
            rosto = rosto_da_mascara(binaria)
    resultado = {
        "l": img.width, "a": img.height,
        "lum_media": _frac(lum_media(img)),
        "pessoa": pessoa, "rosto": rosto,
        "calma": areas_calmas(img, binaria if pessoa else None),
    }
    _gravar_json(cache, resultado)
    return resultado


def recorte(pasta_prj, arquivo):
    """PNG da pessoa com fundo transparente (mesmo tamanho da foto). None se não há pessoa."""
    import numpy as np
    nome, caminho, pasta_analise = _caminhos(pasta_prj, arquivo)
    if analisar(pasta_prj, nome)["pessoa"] is None:
        return None
    rel = "fotos/.analise/%s.recorte.png" % nome
    destino = os.path.join(pasta_prj, rel)
    if os.path.exists(destino) and os.path.getmtime(destino) >= os.path.getmtime(caminho):
        return rel
    img = _abrir_da_pasta(caminho, nome)
    suave = _mascara(img)
    suave = np.clip((suave - 0.12) / 0.76, 0, 1)      # endurece a borda pra não ficar fantasma
    alfa = Image.fromarray((suave * 255).astype(np.uint8)).resize(img.size, Image.BICUBIC)
    saida = img.convert("RGBA")
    saida.putalpha(alfa)
    os.makedirs(pasta_analise, exist_ok=True)
    tmp = destino + ".tmp"
    saida.save(tmp, format="PNG")
    os.replace(tmp, destino)
    return rel


# ---------- texto legível ----------

def _terco(v, palavras):
    return palavras[0] if v < 1 / 3.0 else palavras[1] if v < 2 / 3.0 else palavras[2]


def _centro(c):
    return c["x"] + c["l"] / 2.0, c["y"] + c["a"] / 2.0


def _luz(lum):
    return "escura" if lum < 0.4 else "clara" if lum > 0.6 else "média"


def descrever(nome, analise):
    """Uma linha legível por foto."""
    partes = [nome]
    if analise["pessoa"] is None:
        partes.append("sem pessoa")
    else:
        partes.append("pessoa " + _terco(_centro(analise["pessoa"])[0], ("à esquerda", "no centro", "à direita")))
        if analise["rosto"] is None:
            partes.append("sem rosto")
        else:
            partes.append("rosto " + _terco(_centro(analise["rosto"])[1], ("no alto", "no meio", "embaixo")))
    if analise["calma"]:
        a = analise["calma"][0]
        cx, cy = _centro(a)
        h = _terco(cx, ("esquerda", "centro", "direita"))
        v = _terco(cy, ("alto", "meio", "embaixo"))
        lugar = h if (v == "meio") else ("%s %s" % (h, v))
        partes.append("melhor área calma: %s, %s" % (lugar, _luz(a["lum"])))
    else:
        partes.append("sem área calma")
    return " · ".join(partes)
