"""Fotos: importar, achar a pessoa e o rosto, achar a área calma e medir a luz.

Tudo que é devolvido ou guardado é relativo à pasta do projeto (`fotos/x.jpg`).
A análise fica em `fotos/.analise/<arquivo>.json` e o recorte da pessoa em
`fotos/.analise/<arquivo>.recorte.png`, com o mesmo tamanho em pixels da foto.

A análise automática pode errar (achar "pessoa" numa planta, tomar o topo da silhueta pelo
rosto). `conferencia` desenha numa folha o que foi achado, pra quem compõe olhar; `corrigir`
grava a pessoa e o rosto certos no mesmo JSON (chave `correcao`, que sobrevive ao refazer) e
`descartar_correcao` volta à análise automática.

A pessoa é achada com o MODNet (Apache 2.0), que roda no computador via onnxruntime;
o modelo (25 MB) é baixado na primeira vez para `<dados>/modelos/modnet.onnx`.
"""

import hashlib
import json
import os
import shutil
import ssl
import subprocess
import tempfile
import urllib.error
import urllib.request

from PIL import Image, ImageOps

from . import dados_dir, dentro, gravar_por_troca, sistema, trocar

# revisão fixa do repositório do modelo (o commit, não o "main", que pode mudar) e o SHA-256 do arquivo
URL_MODELO = ("https://huggingface.co/Xenova/modnet/resolve/fa2fa546052fba4c08921230a26cc69a333fca12"
              "/onnx/model.onnx")
SHA256_MODELO = "07c308cf0fc7e6e8b2065a12ed7fc07e1de8febb7dc7839d7b7f15dd66584df9"
EXTENSOES = (".jpg", ".jpeg", ".png", ".webp", ".heic")
LADO_MAXIMO = 2400
LADO_MODELO = 512
MINIMO_PESSOA = 0.05            # fração da imagem na máscara abaixo da qual não há pessoa
GRADE_COLUNAS, GRADE_LINHAS = 12, 15
MIN_LARGURA, MIN_ALTURA = 1 / 3.0, 0.15      # 4 de 12 colunas; 15% da altura
COBERTURA_PESSOA = 0.2          # célula da grade conta como pessoa acima de 20% dos pixels na máscara
DETALHE_MAXIMO = 0.3            # detalhe a partir do qual uma região não tem nada de calma
CONFERENCIA = "fotos/.analise/conferencia.jpg"
CONFERENCIA_LARGURA = 400       # px de cada foto na folha de conferência
CONFERENCIA_POR_LINHA = 4
CONFERENCIA_FAIXA = 40          # faixa do nome embaixo de cada foto
CHAVES_INTERNAS = ("correcao", "automatica")   # guardadas no JSON, fora do que `analisar` devolve
_sessao = None


class ErroFoto(Exception):
    pass


# ---------- importar ----------

def _e_video(nome):
    from motor.projeto import EXTENSOES_VIDEO
    return nome.lower().endswith(EXTENSOES_VIDEO)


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
    if caminho.lower().endswith(".heic") and not sistema.mac():
        raise ErroFoto("não consegui abrir %s: foto HEIC (do iPhone) só se converte no Mac; exporte em JPG "
                       "(no iPhone: Ajustes > Câmera > Formatos > Mais Compatível)" % nome)
    if caminho.lower().endswith(".heic") and shutil.which("sips"):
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


def abrir_orientada(caminho, lado=None):
    """A imagem como ela aparece (o navegador e o card seguem a orientação do EXIF), com o HEIC convertido.

    Com `lado`, o JPEG grande já é lido reduzido (pelo menos `lado` px no lado maior): foto de câmera não ocupa a
    memória inteira."""
    if lado:
        try:
            with Image.open(caminho) as bruta:
                if bruta.format == "JPEG":
                    bruta.draft("RGB", (lado, lado))
                    bruta.load()
                    try:
                        return ImageOps.exif_transpose(bruta)
                    except Exception:
                        return bruta.copy()
        except (OSError, ValueError, Image.DecompressionBombError):
            pass
    img = _abrir(caminho)
    try:
        return ImageOps.exif_transpose(img)
    except Exception:   # EXIF quebrado: fica como está
        return img


def tamanho_orientado(caminho):
    """(largura, altura) como a imagem aparece, lendo só o cabeçalho (o EXIF 5 a 8 troca os lados); HEIC abre."""
    try:
        with Image.open(caminho) as img:
            l, a = img.size
            orientacao = img.getexif().get(274)
        return (a, l) if orientacao in (5, 6, 7, 8) else (l, a)
    except (OSError, ValueError, Image.DecompressionBombError):
        return abrir_orientada(caminho).size


def _tem_transparencia(img):
    if img.mode in ("RGBA", "LA"):
        return img.getchannel("A").getextrema()[0] < 255
    return img.mode == "P" and "transparency" in img.info


def _nome_livre(pasta, stem, ext):
    nome, n = stem + ext, 2
    while os.path.lexists(os.path.join(pasta, nome)):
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
    pasta = _pasta_do_projeto(pasta_prj, "fotos")
    os.makedirs(pasta, exist_ok=True)
    stem = sistema.fora_do_reservado(os.path.splitext(os.path.basename(origem))[0].lower())
    nome = _nome_livre(pasta, stem, ".png" if png else ".jpg")
    opcoes = {"icc_profile": icc} if icc else {}
    if png:
        img.save(os.path.join(pasta, nome), "PNG", **opcoes)
    else:
        img.save(os.path.join(pasta, nome), "JPEG", quality=90, **opcoes)
    return "fotos/" + nome


# ---------- modelo ----------

def _contexto_ssl():
    """Conexão segura com os certificados do certifi: o Python do python.org no Mac vem sem nenhum."""
    try:
        import certifi
    except ImportError:  # ambiente antigo, de antes do certifi entrar no instalador
        return ssl.create_default_context()
    return ssl.create_default_context(cafile=certifi.where())


def _eh_certificado(e):
    motivo = getattr(e, "reason", e)
    return isinstance(motivo, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(e) \
        or "certificate verify failed" in str(e)


def baixar_modelo(url, sha256, caminho, o_que, limite=None):
    """Baixa um modelo de revisão fixa em `caminho`, conferindo o tamanho anunciado, o teto `limite` (bytes) e o
    SHA-256; qualquer falha vira ErroFoto com a frase do que fazer (`o_que`: "o modelo que acha a pessoa na foto")."""
    import http.client
    pasta = os.path.dirname(caminho) or "."
    fd, tmp = tempfile.mkstemp(prefix="." + os.path.basename(caminho) + "-", suffix=".baixando", dir=pasta)
    os.close(fd)   # temporário único: dois downloads ao mesmo tempo não escrevem no mesmo arquivo
    try:
        soma = hashlib.sha256()
        with urllib.request.urlopen(url, timeout=120, context=_contexto_ssl()) as r, open(tmp, "wb") as f:
            esperado = r.headers.get("Content-Length")
            if limite and esperado is not None and esperado.isdigit() and int(esperado) > limite:
                raise ErroFoto("%s anunciou %s bytes, mais que o esperado (até %d). Não baixei." % (o_que, esperado, limite))
            total = 0
            while True:
                pedaco = r.read(1 << 20)
                if not pedaco:
                    break
                total += len(pedaco)
                if limite and total > limite:
                    raise ErroFoto("%s passou de %d bytes no download, mais que o esperado. Parei e apaguei."
                                   % (o_que, limite))
                soma.update(pedaco)
                f.write(pedaco)
        if esperado is not None and os.path.getsize(tmp) != int(esperado):
            raise OSError("o download parou no meio (%d de %s bytes)" % (os.path.getsize(tmp), esperado))
        if soma.hexdigest() != sha256:
            os.remove(tmp)
            raise ErroFoto("%s veio diferente do esperado (o conteúdo não é o esperado, SHA-256 %s). Não usei o "
                           "arquivo: tente de novo mais tarde." % (o_que, soma.hexdigest()))
        trocar(tmp, caminho)
    except ErroFoto:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    except (urllib.error.URLError, OSError, http.client.HTTPException, ValueError) as e:
        if os.path.exists(tmp):
            os.remove(tmp)
        if _eh_certificado(e):
            raise ErroFoto("não consegui baixar %s: o Python deste computador não reconheceu o certificado do "
                           "site (%s). Rode o instalador de novo, que ele traz os certificados, e tente outra vez."
                           % (o_que, e))
        raise ErroFoto("não consegui baixar %s (%s). Conecte à internet e tente de novo." % (o_que, e))


def _baixar_modelo(caminho):
    baixar_modelo(URL_MODELO, SHA256_MODELO, caminho, "o modelo que acha a pessoa na foto")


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
    modelo = _modelo()
    try:
        saida = modelo.run(None, {"input": x.transpose(2, 0, 1)[None]})[0][0, 0]
    except Exception as e:  # erro do onnxruntime (memória, provedor de GPU)
        nome = os.path.basename(getattr(img, "filename", "") or "") or "a foto"
        raise ErroFoto("o modelo que acha a pessoa na foto falhou em %s (%s). Tente de novo; se repetir, "
                       "exporte a foto em JPG menor." % (nome, (str(e).splitlines() or [type(e).__name__])[0]))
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

def _pasta_do_projeto(pasta_prj, rel):
    """<projeto>/<rel>, desde que o caminho real fique dentro do projeto (não é atalho pra fora)."""
    caminho = os.path.join(pasta_prj, rel)
    if not dentro(caminho, pasta_prj):
        raise ErroFoto("a pasta %s/ do projeto aponta pra fora dele (é um atalho). Apague esse atalho e rode "
                       "de novo: o plugin só grava dentro da pasta do projeto." % rel)
    return caminho


def _caminhos(pasta_prj, arquivo):
    nome = os.path.basename(arquivo)
    analise = _pasta_do_projeto(pasta_prj, os.path.join("fotos", ".analise"))
    foto_ = os.path.join(pasta_prj, "fotos", nome)
    if os.path.lexists(foto_) and not dentro(foto_, pasta_prj):
        raise ErroFoto("a foto %s em fotos/ é um atalho pra um arquivo de fora do projeto. Copie a foto de "
                       "verdade pra dentro de fotos/: o plugin só lê o que está na pasta do projeto." % nome)
    return nome, foto_, analise


def _abrir_da_pasta(caminho, nome):
    if not os.path.exists(caminho):
        raise ErroFoto("não achei a foto %s em fotos/" % nome)
    return _abrir(caminho)


def _gravar(caminho, gravar):
    """Grava por troca na pasta da análise; disco cheio ou sem permissão vira ErroFoto."""
    try:
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        gravar_por_troca(caminho, gravar)
    except OSError as e:
        raise ErroFoto("não consegui gravar %s (%s)" % (caminho, e.strerror or e))


def _gravar_json(caminho, dados):
    def escrever(tmp):
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
    _gravar(caminho, escrever)


def _ler_json(caminho):
    """O JSON guardado, ou None se não existe ou está quebrado (aí a análise é refeita)."""
    try:
        with open(caminho, encoding="utf-8") as f:
            dados = json.load(f)
    except (OSError, ValueError):
        return None
    return dados if isinstance(dados, dict) else None


def _publica(analise):
    return {k: v for k, v in analise.items() if k not in CHAVES_INTERNAS}


def _automatica(guardada):
    """A análise automática de dentro do JSON guardado (com ou sem correção por cima)."""
    auto = {k: v for k, v in guardada.items() if k not in CHAVES_INTERNAS + ("manual",)}
    auto.update(guardada.get("automatica") or {})
    return auto


def _analise_automatica(img):
    suave = _mascara(img)
    binaria = suave > 0.5
    pessoa = rosto = None
    if binaria.mean() >= MINIMO_PESSOA:
        pessoa = _caixa_da_pessoa(binaria)
        if pessoa:
            rosto = rosto_da_mascara(binaria)
    return {
        "l": img.width, "a": img.height,
        "lum_media": _frac(lum_media(img)),
        "pessoa": pessoa, "rosto": rosto,
        "calma": areas_calmas(img, binaria if pessoa else None),
    }


def _mascara_do_retangulo(ret):
    """Máscara (0 ou 1) com a zona da pessoa sendo o retângulo (frações da imagem)."""
    import numpy as np
    alt, larg = GRADE_LINHAS * 20, GRADE_COLUNAS * 20
    m = np.zeros((alt, larg), np.float32)
    y0, y1 = int(round(ret["y"] * alt)), int(round((ret["y"] + ret["a"]) * alt))
    x0, x1 = int(round(ret["x"] * larg)), int(round((ret["x"] + ret["l"]) * larg))
    m[y0:max(y1, y0 + 1), x0:max(x1, x0 + 1)] = 1.0
    return m


def _com_correcao(img, auto, correcao):
    """A análise automática com a pessoa e o rosto da correção e as áreas calmas refeitas."""
    pessoa, rosto = correcao["pessoa"], correcao["rosto"]
    r = dict(auto)
    r["pessoa"], r["rosto"] = pessoa, rosto
    r["calma"] = areas_calmas(img, _mascara_do_retangulo(pessoa) if pessoa else None)
    r["manual"] = True
    r["correcao"] = {"pessoa": pessoa, "rosto": rosto}
    r["automatica"] = {k: auto[k] for k in ("pessoa", "rosto", "calma")}
    return r


def analisar(pasta_prj, arquivo, refazer=False):
    """Onde estão a pessoa, o rosto e as áreas calmas; quão clara é a foto. Guarda em cache.

    Com correção manual guardada, devolve a versão corrigida (com `manual: true`), mesmo com refazer."""
    nome, caminho, pasta_analise = _caminhos(pasta_prj, arquivo)
    cache = os.path.join(pasta_analise, nome + ".json")
    guardada = _ler_json(cache)
    if not refazer and guardada is not None and os.path.exists(caminho) \
            and os.path.getmtime(cache) >= os.path.getmtime(caminho):
        return _publica(guardada)
    if _e_video(nome):
        from motor import video
        if not os.path.exists(caminho):
            raise ErroFoto("não achei o vídeo %s em fotos/" % nome)
        img = video.imagem_do_meio(pasta_prj, nome)   # a análise do vídeo é a do quadro do meio
    else:
        img = _abrir_da_pasta(caminho, nome)
    resultado = _analise_automatica(img)
    if _e_video(nome):
        dados = video.info(caminho)
        resultado.update({"video": True, "duracao": dados["duracao"], "som": dados["som"]})
    correcao = (guardada or {}).get("correcao")
    if isinstance(correcao, dict) and "pessoa" in correcao and "rosto" in correcao:
        resultado = _com_correcao(img, resultado, correcao)
    _gravar_json(cache, resultado)
    return _publica(resultado)


def analise_guardada(pasta_prj, arquivo):
    """O mesmo que `analisar` devolve (com a correção manual), lido do que já foi guardado, sem abrir o modelo.
    None se a foto ainda não foi analisada, ou se mudou depois da análise."""
    try:
        nome, caminho, pasta_analise = _caminhos(pasta_prj, arquivo)
        cache = os.path.join(pasta_analise, nome + ".json")
        if not os.path.isfile(caminho) or os.path.getmtime(cache) < os.path.getmtime(caminho):
            return None
    except (ErroFoto, OSError):
        return None
    guardada = _ler_json(cache)
    return None if guardada is None else _publica(guardada)


def _foto_do_projeto(pasta_prj, arquivo):
    """(nome, caminho da foto, caminho do JSON) de uma foto que está em fotos/; senão ErroFoto."""
    nome, caminho, pasta_analise = _caminhos(pasta_prj, arquivo)
    if not eh_foto(nome) or not os.path.isfile(caminho):
        raise ErroFoto("não achei a foto %s em fotos/ do projeto (use o nome de um arquivo de fotos/)" % arquivo)
    return nome, caminho, os.path.join(pasta_analise, nome + ".json")


def _retangulo(ret, campo):
    """Confere um retângulo {x, y, l, a} em frações (0 a 1) da imagem; None passa (não tem)."""
    if ret is None:
        return None
    msg = ErroFoto('%s: precisa ser null ou {"x", "y", "l", "a"} em frações da imagem (0 a 1), com tamanho' % campo)
    if not isinstance(ret, dict) or any(k not in ret for k in ("x", "y", "l", "a")):
        raise msg
    if not all(isinstance(ret[k], (int, float)) and not isinstance(ret[k], bool) for k in ("x", "y", "l", "a")):
        raise msg
    x, y, l, a = (float(ret[k]) for k in ("x", "y", "l", "a"))
    if l <= 0 or a <= 0 or x < 0 or y < 0 or x + l > 1 + 1e-9 or y + a > 1 + 1e-9:
        raise msg
    return {"x": _frac(x), "y": _frac(y), "l": _frac(l), "a": _frac(a)}


def _apagar_recorte(pasta_prj, nome):
    destino = os.path.join(pasta_prj, "fotos", ".analise", nome + ".recorte.png")
    if os.path.exists(destino):
        os.remove(destino)


def corrigir(pasta_prj, arquivo, pessoa, rosto):
    """Grava a pessoa e o rosto certos (retângulo em frações, ou None = não tem) e devolve a análise corrigida.

    Não roda o modelo de novo se a foto já foi analisada."""
    nome, caminho, cache = _foto_do_projeto(pasta_prj, arquivo)
    pessoa, rosto = _retangulo(pessoa, "pessoa"), _retangulo(rosto, "rosto")
    analisar(pasta_prj, nome)                     # garante a análise automática guardada
    auto = _automatica(_ler_json(cache))
    r = _com_correcao(_abrir_da_pasta(caminho, nome), auto, {"pessoa": pessoa, "rosto": rosto})
    _gravar_json(cache, r)
    if pessoa is None:
        _apagar_recorte(pasta_prj, nome)          # sem pessoa não há recorte
    return _publica(r)


def descartar_correcao(pasta_prj, arquivo):
    """Tira a correção manual e devolve a análise automática."""
    nome, _, cache = _foto_do_projeto(pasta_prj, arquivo)
    guardada = _ler_json(cache)
    if guardada is not None and "correcao" in guardada:
        _gravar_json(cache, _automatica(guardada))
    return analisar(pasta_prj, nome)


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
    _gravar(destino, lambda t: saida.save(t, format="PNG"))
    return rel


# ---------- folha de conferência ----------

FONTE_DA_FOLHA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fontes",
                              "WorkSans[wght].ttf")


def _fonte_da_folha(tam):
    """A Work Sans que vem com a skill (tem acento); se faltar, a fonte padrão do Pillow."""
    from PIL import ImageFont
    try:
        return ImageFont.truetype(FONTE_DA_FOLHA, tam)
    except OSError:
        pass
    try:
        return ImageFont.load_default(size=tam)
    except TypeError:                     # Pillow antigo: só a fonte bitmap
        return ImageFont.load_default()


def _caixa_px(ret, larg, alt):
    x0, y0 = ret["x"] * larg, ret["y"] * alt
    return [x0, y0, max(x0, x0 + ret["l"] * larg - 1), max(y0, y0 + ret["a"] * alt - 1)]


def _desenhar_analise(img, analise):
    """A foto (já reduzida) com a pessoa em ciano, o rosto em vermelho e as áreas calmas em verde."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    fonte = _fonte_da_folha(18)
    contorno = {"stroke_width": 2, "stroke_fill": (255, 255, 255)}
    for n, area in enumerate(analise.get("calma") or [], 1):
        caixa = _caixa_px(area, img.width, img.height)
        d.rectangle(caixa, outline=(0, 220, 0), width=3)
        d.text((caixa[0] + 6, caixa[1] + 4), str(n), fill=(0, 220, 0), font=fonte, **contorno)
    if analise.get("pessoa"):
        d.rectangle(_caixa_px(analise["pessoa"], img.width, img.height), outline=(0, 255, 255), width=3)
    if analise.get("rosto"):
        caixa = _caixa_px(analise["rosto"], img.width, img.height)
        d.rectangle(caixa, outline=(255, 0, 0), width=3)
        d.text((caixa[0] + 6, caixa[1] + 4), "rosto", fill=(255, 0, 0), font=fonte, **contorno)


def conferencia(pasta_prj):
    """Folha com as fotos do projeto e o que a análise achou em cada uma. Devolve `fotos/.analise/conferencia.jpg`.

    Usa a análise guardada (o modelo só roda pra foto que ainda não foi analisada)."""
    from PIL import ImageDraw
    pasta = os.path.join(pasta_prj, "fotos")
    nomes = sorted(n for n in os.listdir(pasta) if eh_foto(n)) if os.path.isdir(pasta) else []
    if not nomes:
        raise ErroFoto("não há fotos em fotos/ pra conferir: traga as fotos antes")
    itens = []
    for n in nomes:
        analise = analisar(pasta_prj, n)
        img = _abrir(os.path.join(pasta, n)).convert("RGB")
        alt = max(1, int(round(img.height * CONFERENCIA_LARGURA / float(img.width))))
        mini = img.resize((CONFERENCIA_LARGURA, alt), Image.LANCZOS)
        _desenhar_analise(mini, analise)
        rotulo = [n] + (["sem pessoa"] if analise.get("pessoa") is None else []) + \
            (["(corrigida à mão)"] if analise.get("manual") else [])
        itens.append((" · ".join(rotulo), mini))
    colunas = min(CONFERENCIA_POR_LINHA, len(itens))
    linhas = [itens[i:i + CONFERENCIA_POR_LINHA] for i in range(0, len(itens), CONFERENCIA_POR_LINHA)]
    alturas = [max(m.height for _, m in linha) + CONFERENCIA_FAIXA for linha in linhas]
    folha = Image.new("RGB", (colunas * CONFERENCIA_LARGURA, sum(alturas)), (255, 255, 255))
    d = ImageDraw.Draw(folha)
    fonte = _fonte_da_folha(16)
    topo = 0
    for linha, altura in zip(linhas, alturas):
        for k, (rotulo, mini) in enumerate(linha):
            x = k * CONFERENCIA_LARGURA
            folha.paste(mini, (x, topo))
            d.text((x + 8, topo + altura - CONFERENCIA_FAIXA + 10), rotulo, fill=(0, 0, 0), font=fonte)
        topo += altura
    destino = os.path.join(_pasta_do_projeto(pasta_prj, os.path.join("fotos", ".analise")), "conferencia.jpg")
    _gravar(destino, lambda t: folha.save(t, "JPEG", quality=90))
    return CONFERENCIA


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
    if analise.get("video"):
        partes.insert(1, "vídeo de %.1f s %s" % (analise.get("duracao") or 0, "com som" if analise.get("som")
                                                 else "sem som"))
    linha = " · ".join(partes)
    return linha + " (corrigida à mão)" if analise.get("manual") else linha
