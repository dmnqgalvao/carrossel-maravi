"""projeto.json: esquema (versão 1), validação e operações de card e peça."""

import contextlib
import copy
import functools
import hashlib
import json
import math
import os
import re
import tempfile
import threading
import time
import unicodedata

from motor import dentro, ler_bytes, sistema, trocar

try:
    import fcntl
except ImportError:   # Windows
    fcntl = None
    import msvcrt

VERSAO = 1
ARQUIVO = "projeto.json"
ARQUIVO_TRAVA = ".projeto.trava"   # só no Windows

PAPEIS_CARD = ("capa", "meio", "fecho")
TIPOS_PECA = ("texto", "foto", "recorte", "forma", "tarja", "desenho", "video")
EXTENSOES_VIDEO = (".mp4", ".mov", ".m4v", ".webm")   # as mesmas de motor/video.py
PAPEIS_TEXTO = ("titulo", "corpo", "detalhe", "assinatura")
VOZES = ("grita", "conversa", "extra")
ALINHAMENTOS = ("esq", "centro", "dir")
CAIXAS = ("normal", "alta")
FORMAS = ("ret", "elipse", "linha")
LADOS_DEGRADE = ("baixo", "cima", "esq", "dir")   # a borda da caixa da foto de onde o degradê parte
NOMES_CAMINHO = ("seguro", "ousado", "fora")   # os três caminhos (rascunhos de capa e card 2) antes de compor
CARDS_DO_CAMINHO = 2
CAMINHO_MISTURADO = "misturado"   # composto direto, sem `escolher` (ela pediu pra misturar os caminhos)
NOMES_PALETA = ("fundo_claro", "fundo_escuro", "texto_claro", "texto_escuro", "acento", "acento2")

_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
# id de card e de peça: vira nome de arquivo (previa/<id>.jpg) e seletor na página, então só isto
_ID = re.compile(r"\A[A-Za-z0-9_-]{1,40}\Z")   # \Z e não $: o $ aceitaria uma quebra de linha no fim
ID_RESERVADO_CARD = "folha"   # previa/folha.jpg é a folha de contato
MSG_ID = "precisa ter de 1 a 40 letras sem acento, números, - ou _ (e não ser con, nul, aux, prn, com1… nem lpt1…)"

# ajustes de cor de foto em `trat`: campo -> (menor, maior, padrão); no padrão a foto fica como é
ZOOM_MAXIMO = 20
DESFOQUE_MAXIMO = 200
CURVA_MAXIMA = 180     # graus do arco do texto em curva: positivo sorri, negativo franze
CAIXA_MAXIMA = 10000   # px de largura ou altura de uma caixa de imagem ou forma (o card tem 1080 x 1350)
AJUSTES_COR = {
    "saturacao": (0, 2, 1),
    "contraste": (0, 2, 1),
    "brilho": (0, 2, 1),
    "realces": (-1, 1, 0),
    "sombras": (-1, 1, 0),
}


class ErroProjeto(Exception):
    """Erro do projeto, com mensagem pronta pra mostrar à pessoa."""


class ErroConflito(ErroProjeto):
    """O projeto mudou depois da versão em que a gravação se baseou. `.dados` é o projeto de agora
    (com os padrões) e `.versao`, a versão dele."""

    def __init__(self, dados, versao):
        super().__init__("o projeto mudou enquanto a tela gravava")
        self.dados = dados
        self.versao = versao


# ---------------------------------------------------------------- trava

_travas = threading.local()   # por thread: caminho real da trava -> [fd, quantas vezes entrou]


def _travar(fd):
    if fcntl is not None:
        fcntl.flock(fd, fcntl.LOCK_EX)
        return
    while True:   # Windows: msvcrt.LK_LOCK desiste depois de 10 s; aqui espera o quanto for
        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_LOCK, 1)
            return
        except OSError:
            time.sleep(0.05)


def _soltar(fd):
    if fcntl is not None:
        fcntl.flock(fd, fcntl.LOCK_UN)
    else:
        os.lseek(fd, 0, os.SEEK_SET)
        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)


def _abrir_trava_do_windows(caminho):
    """O arquivo da trava, criado escondido (o Explorer não mostra) na primeira vez."""
    novo = not os.path.exists(caminho)
    fd = os.open(caminho, os.O_RDWR | os.O_CREAT, 0o644)
    if novo:
        try:
            import ctypes
            ctypes.windll.kernel32.SetFileAttributesW(caminho, 0x2)   # FILE_ATTRIBUTE_HIDDEN
        except (ImportError, AttributeError, OSError):
            pass
    return fd


@contextlib.contextmanager
def trava(pasta):
    """Trava exclusiva do projeto (a da pasta; no Windows, `<pasta>/.projeto.trava`): quem lê e grava o
    projeto.json faz isso dentro dela, então a tela e o `cm` nunca intercalam leitura e gravação.
    Reentrante na mesma thread.

    Pasta que não existe não trava nada: a leitura que vem depois é que diz que o projeto não existe."""
    real = os.path.realpath(pasta)
    # no Mac e no Linux a trava é a da própria pasta (flock num descritor dela): não deixa arquivo nenhum;
    # no Windows, que não abre pasta, é a de um arquivo escondido de 1 byte
    caminho = real if fcntl is not None else os.path.join(real, ARQUIVO_TRAVA)
    abertas = getattr(_travas, "abertas", None)
    if abertas is None:
        abertas = _travas.abertas = {}
    if caminho in abertas:
        abertas[caminho][1] += 1
        try:
            yield
        finally:
            abertas[caminho][1] -= 1
        return
    try:
        fd = os.open(caminho, os.O_RDONLY) if fcntl is not None else _abrir_trava_do_windows(caminho)
    except (FileNotFoundError, NotADirectoryError):
        fd = None
    if fd is None:
        yield
        return
    try:
        _travar(fd)
        abertas[caminho] = [fd, 1]
        try:
            yield
        finally:
            del abertas[caminho]
            _soltar(fd)
    finally:
        os.close(fd)


def _travado(funcao):
    """A operação inteira (ler, mudar, gravar) roda dentro da trava do projeto (o 1º argumento é a pasta)."""
    @functools.wraps(funcao)
    def dentro_da_trava(pasta, *a, **k):
        with trava(pasta):
            return funcao(pasta, *a, **k)
    return dentro_da_trava


# ---------------------------------------------------------------- pasta

def slug(nome):
    s = unicodedata.normalize("NFKD", nome)
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return sistema.fora_do_reservado(re.sub(r"[^a-z0-9]+", "-", s).strip("-"))   # vira nome de pasta


def _caminho(pasta):
    return os.path.join(pasta, ARQUIVO)


def novo(pasta_base, nome):
    pasta_slug = slug(nome)
    if not pasta_slug:
        raise ErroProjeto("nome inválido: use letras ou números")
    pasta = os.path.join(pasta_base, "carrossel-maravi", pasta_slug)
    if os.path.exists(pasta):
        raise ErroProjeto("já existe um projeto em %s" % pasta)
    os.makedirs(os.path.join(pasta, "fotos"))
    os.makedirs(os.path.join(pasta, "exportados"))
    gravar(pasta, {"versao": VERSAO, "nome": nome, "cards": []})
    return pasta


def ler(pasta):
    arq = _caminho(pasta)
    try:
        dados = json.loads(ler_bytes(arq)[0].decode("utf-8"))
    except FileNotFoundError:
        raise ErroProjeto("não achei %s" % arq)
    except ValueError as e:
        raise ErroProjeto("%s está quebrado (%s): %s" % (ARQUIVO, e, arq))
    if isinstance(dados, dict) and dados.get("versao", VERSAO) != VERSAO:
        raise ErroProjeto("versão %r do %s não é suportada (esta é a %d)" % (dados["versao"], ARQUIVO, VERSAO))
    erros = validar(dados, exigir_ids=True)
    if erros:
        raise ErroProjeto("%s inválido:\n%s" % (ARQUIVO, "\n".join(erros)))
    return _preencher(dados)


_versoes = {}   # caminho real do projeto.json -> ((st_mtime_ns, st_size, st_ino), versão)


def versao(pasta):
    """Os 16 primeiros hex do SHA-256 dos bytes do projeto.json: muda a cada gravação que muda o arquivo.

    Guardada por (mtime_ns, tamanho, inode); é o conteúdo e não a hora, então duas gravações no mesmo
    instante não se confundem."""
    arq = os.path.realpath(_caminho(pasta))
    try:
        st = os.stat(arq)
        chave = (st.st_mtime_ns, st.st_size, st.st_ino)
        guardada = _versoes.get(arq)
        if guardada and guardada[0] == chave:
            return guardada[1]
        bruto, st = ler_bytes(arq)   # a chave é a do arquivo que foi lido, mesmo se trocaram no meio
        chave = (st.st_mtime_ns, st.st_size, st.st_ino)
        v = hashlib.sha256(bruto).hexdigest()[:16]
    except FileNotFoundError:
        raise ErroProjeto("não achei %s" % arq)
    _versoes[arq] = (chave, v)
    return v


def gravar(pasta, dados):
    erros = validar(dados, exigir_ids=True)
    if erros:
        raise ErroProjeto("projeto inválido:\n" + "\n".join(erros))
    texto = json.dumps(_preencher(dados), ensure_ascii=False, indent=2) + "\n"
    os.makedirs(pasta, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".projeto-", suffix=".tmp", dir=pasta)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texto)
            f.flush()
            os.fsync(f.fileno())   # o conteúdo chega ao disco antes da troca: queda de energia não deixa o arquivo vazio
        trocar(tmp, _caminho(pasta))
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


# ---------------------------------------------------------------- validação

def _num(v):
    """Número de verdade: nem booleano, nem NaN ou infinito (que o JSON não sabe escrever)."""
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _cor_ok(v):
    return isinstance(v, str) and (v in NOMES_PALETA or bool(_HEX.match(v)))


def _checar(erros, caminho, obj, campo, teste, msg, obrigatorio=False, nulo=False):
    """Confere obj[campo] se presente; se obrigatório e ausente, reclama."""
    if campo not in obj:
        if obrigatorio:
            erros.append("%s.%s: obrigatório" % (caminho, campo))
        return
    v = obj[campo]
    if v is None and nulo:
        return
    if not teste(v):
        erros.append("%s.%s: %s" % (caminho, campo, msg))


def _id_ok(v):
    # o id vira nome de arquivo (previa/<id>.jpg): `con`, `nul`, `aux`… o Windows não deixa criar
    return isinstance(v, str) and bool(_ID.match(v)) and not sistema.nome_reservado(v)


def _arquivo_ok(v):
    """Caminho relativo à pasta do projeto: sem começar em / ou \\, sem disco (C:) nem esquema de URL
    (nenhum `:`), sem segmento `..`."""
    if not isinstance(v, str) or not v.strip():
        return False
    if v[0] in "/\\" or ":" in v:
        return False
    return ".." not in re.split(r"[/\\]", v)


MSG_ARQUIVO = ("precisa ser um caminho dentro da pasta do projeto, como fotos/nome.jpg "
               "(sem começar em / nem C:, sem endereço de internet e sem ..)")


def _video_ok(v):
    return _arquivo_ok(v) and v.lower().endswith(EXTENSOES_VIDEO)


MSG_VIDEO = "precisa ser um vídeo dentro da pasta do projeto (mp4, mov, m4v ou webm), como fotos/nome.mp4"


def _nao_e_video(erros, c, v):
    if _video_ok(v.get("arquivo")):
        erros.append('%s.arquivo: é um vídeo: use o tipo "video"' % c)


def _val_video(erros, c, v):
    """Os campos próprios do vídeo (peça ou fundo): arquivo, corte (inicio, fim), quadro parado e som."""
    _checar(erros, c, v, "arquivo", _video_ok, MSG_VIDEO, obrigatorio=True)
    positivo = lambda x: _num(x) and x >= 0
    _checar(erros, c, v, "inicio", positivo, "precisa ser número de segundos (0 ou mais)")
    _checar(erros, c, v, "fim", positivo, "precisa ser null ou número de segundos", nulo=True)
    _checar(erros, c, v, "quadro", positivo, "precisa ser null ou número de segundos", nulo=True)
    _checar(erros, c, v, "som", lambda x: isinstance(x, bool), "precisa ser verdadeiro ou falso")
    ini = v.get("inicio") or 0
    if positivo(ini) and positivo(v.get("fim")) and v["fim"] <= ini:
        erros.append("%s.fim: precisa ser depois do inicio (%g s)" % (c, ini))
    if "enq" in v:
        _val_enq(erros, c + ".enq", v["enq"])
    if "trat" in v:
        _val_trat(erros, c + ".trat", v["trat"])


def _enum(*opcoes):
    return (lambda v: v in opcoes and isinstance(v, str)), "precisa ser um de: " + ", ".join(opcoes)


def _val_enq(erros, caminho, v):
    if not isinstance(v, dict):
        erros.append("%s: precisa ser objeto {x, y, zoom}" % caminho)
        return
    for k in ("x", "y"):
        _checar(erros, caminho, v, k, _num, "precisa ser número")
    _checar(erros, caminho, v, "zoom", lambda x: _num(x) and 0 < x <= ZOOM_MAXIMO,
            "precisa ser número até %d (abaixo de 1 vale 1)" % ZOOM_MAXIMO)


def _val_trat(erros, caminho, v):
    if not isinstance(v, dict):
        erros.append("%s: precisa ser objeto {escurecer, degrade, degrade_de, cor, desfoque, saturacao, contraste, "
                     "brilho, realces, sombras}" % caminho)
        return
    for k in ("escurecer", "degrade"):
        _checar(erros, caminho, v, k, _num, "precisa ser número")
    _checar(erros, caminho, v, "desfoque", lambda x: _num(x) and 0 <= x <= DESFOQUE_MAXIMO,
            "precisa ser número de 0 a %d (px)" % DESFOQUE_MAXIMO)
    _checar(erros, caminho, v, "cor", _cor_ok, "precisa ser #rrggbb ou nome da paleta")
    t, m = _enum(*LADOS_DEGRADE)
    _checar(erros, caminho, v, "degrade_de", t, m)
    for k, (menor, maior, _) in AJUSTES_COR.items():
        _checar(erros, caminho, v, k, lambda x, a=menor, b=maior: _num(x) and a <= x <= b,
                "precisa ser número de %g a %g" % (menor, maior))


def _val_campos_texto(erros, c, o):
    _checar(erros, c, o, "tam", _num, "precisa ser número", obrigatorio=True)
    t, m = _enum(*PAPEIS_TEXTO)
    _checar(erros, c, o, "papel", t, m, obrigatorio=True)
    _checar(erros, c, o, "entrelinha", _num, "precisa ser número")
    t, m = _enum(*ALINHAMENTOS)
    _checar(erros, c, o, "alinhamento", t, m)
    t, m = _enum(*CAIXAS)
    _checar(erros, c, o, "caixa", t, m)
    _checar(erros, c, o, "espaco_letras", _num, "precisa ser número")
    _checar(erros, c, o, "apoio", lambda v: v == "sombra", 'precisa ser null ou "sombra"', nulo=True)
    _checar(erros, c, o, "sangra", lambda v: isinstance(v, bool), "precisa ser verdadeiro ou falso")
    if "trechos" not in o:
        erros.append("%s.trechos: obrigatório" % c)
    elif not isinstance(o["trechos"], list) or not o["trechos"]:
        erros.append("%s.trechos: precisa ser lista com ao menos um trecho" % c)
    else:
        for i, tr in enumerate(o["trechos"]):
            cc = "%s.trechos[%d]" % (c, i)
            if not isinstance(tr, dict):
                erros.append("%s: precisa ser objeto" % cc)
                continue
            _checar(erros, cc, tr, "t", lambda v: isinstance(v, str), "precisa ser texto", obrigatorio=True)
            t, m = _enum(*VOZES)
            _checar(erros, cc, tr, "voz", t, m, obrigatorio=True)
            _checar(erros, cc, tr, "peso", _num, "precisa ser número", nulo=True)
            _checar(erros, cc, tr, "italico", lambda v: isinstance(v, bool), "precisa ser verdadeiro ou falso")
            _checar(erros, cc, tr, "sublinhado", lambda v: isinstance(v, bool), "precisa ser verdadeiro ou falso")
            _checar(erros, cc, tr, "cor", _cor_ok, "precisa ser #rrggbb ou nome da paleta")
            _checar(erros, cc, tr, "marca_texto", _cor_ok, "precisa ser #rrggbb ou nome da paleta", nulo=True)
            _checar(erros, cc, tr, "alcas", lambda v: isinstance(v, bool), "precisa ser verdadeiro ou falso")


def _val_peca(erros, c, p, exigir_ids=False):
    if not isinstance(p, dict):
        erros.append("%s: precisa ser objeto" % c)
        return
    _checar(erros, c, p, "id", _id_ok, MSG_ID, obrigatorio=exigir_ids)
    t, m = _enum(*TIPOS_PECA)
    if p.get("tipo") not in TIPOS_PECA:
        erros.append("%s.tipo: %s" % (c, "obrigatório" if "tipo" not in p else m))
        return
    tipo = p["tipo"]
    _checar(erros, c, p, "x", _num, "precisa ser número", obrigatorio=True)
    _checar(erros, c, p, "y", _num, "precisa ser número", obrigatorio=True)
    _checar(erros, c, p, "l", _num, "precisa ser número", obrigatorio=(tipo != "tarja"))
    _checar(erros, c, p, "a", _num, "precisa ser número", obrigatorio=(tipo not in ("texto", "tarja")))
    _checar(erros, c, p, "rot", _num, "precisa ser número")
    _checar(erros, c, p, "ideia", lambda v: isinstance(v, bool), "precisa ser verdadeiro ou falso")
    _checar(erros, c, p, "colagem", lambda v: isinstance(v, bool), "precisa ser verdadeiro ou falso")
    if tipo in ("foto", "video", "forma", "desenho", "tarja"):
        # a peça vai na borda de propósito (barra de progresso, cabeçalho de série): o E7 e o E8 deixam passar
        _checar(erros, c, p, "sangra", lambda v: isinstance(v, bool), "precisa ser verdadeiro ou falso")
    if tipo in ("foto", "video", "recorte", "forma", "desenho"):
        linha = tipo == "forma" and p.get("forma") == "linha"   # a linha tem altura 0
        _checar(erros, c, p, "l", lambda x: not _num(x) or 0 < x <= CAIXA_MAXIMA,
                "precisa ser maior que 0 e até %d px" % CAIXA_MAXIMA)
        _checar(erros, c, p, "a", lambda x: not _num(x) or (0 <= x if linha else 0 < x) and x <= CAIXA_MAXIMA,
                "precisa ser maior que 0 e até %d px" % CAIXA_MAXIMA)
    texto_ = lambda v: isinstance(v, str)
    if tipo == "texto":
        _val_campos_texto(erros, c, p)
        _checar(erros, c, p, "curva", lambda v: _num(v) and -CURVA_MAXIMA <= v <= CURVA_MAXIMA,
                "precisa ser número de -%d a %d (graus; 0 = reto)" % (CURVA_MAXIMA, CURVA_MAXIMA))
    elif tipo in ("foto", "recorte"):
        _checar(erros, c, p, "arquivo", _arquivo_ok, MSG_ARQUIVO, obrigatorio=True)
        _nao_e_video(erros, c, p)
        if "enq" in p:
            _val_enq(erros, c + ".enq", p["enq"])
        if tipo == "foto":
            if "trat" in p:
                _val_trat(erros, c + ".trat", p["trat"])
            _checar(erros, c, p, "raio", _num, "precisa ser número")
    elif tipo == "forma":
        t, m = _enum(*FORMAS)
        _checar(erros, c, p, "forma", t, m, obrigatorio=True)
        _checar(erros, c, p, "cor", _cor_ok, "precisa ser #rrggbb ou nome da paleta", nulo=True)
        _checar(erros, c, p, "raio", _num, "precisa ser número")
        ct = p.get("contorno")
        if ct is not None:
            if not isinstance(ct, dict):
                erros.append("%s.contorno: precisa ser null ou {cor, esp}" % c)
            else:
                _checar(erros, c + ".contorno", ct, "cor", _cor_ok, "precisa ser #rrggbb ou nome da paleta", obrigatorio=True)
                _checar(erros, c + ".contorno", ct, "esp", _num, "precisa ser número", obrigatorio=True)
    elif tipo == "tarja":
        _checar(erros, c, p, "cor", _cor_ok, "precisa ser #rrggbb ou nome da paleta", obrigatorio=True)
        _checar(erros, c, p, "raio", _num, "precisa ser número")
        t, m = _enum(*ALINHAMENTOS)
        _checar(erros, c, p, "ancora", t, m)
        if "pad" in p:
            if not isinstance(p["pad"], dict):
                erros.append("%s.pad: precisa ser objeto {x, y}" % c)
            else:
                for k in ("x", "y"):
                    _checar(erros, c + ".pad", p["pad"], k, _num, "precisa ser número")
        if not isinstance(p.get("texto"), dict):
            erros.append("%s.texto: %s" % (c, "obrigatório" if "texto" not in p else "precisa ser objeto"))
        else:
            _val_campos_texto(erros, c + ".texto", p["texto"])
    elif tipo == "desenho":
        if "svg" not in p and "arquivo" not in p:
            erros.append("%s.svg: precisa de svg ou arquivo" % c)
        _checar(erros, c, p, "svg", texto_, "precisa ser texto")
        _checar(erros, c, p, "arquivo", _arquivo_ok, MSG_ARQUIVO)
    elif tipo == "video":
        _val_video(erros, c, p)
        _checar(erros, c, p, "raio", _num, "precisa ser número")


def _val_fundo(erros, c, f):
    if not isinstance(f, dict):
        erros.append("%s: precisa ser objeto" % c)
        return
    _checar(erros, c, f, "ideia", lambda v: isinstance(v, bool), "precisa ser verdadeiro ou falso")
    if f.get("tipo") == "cor":
        _checar(erros, c, f, "cor", _cor_ok, "precisa ser #rrggbb ou nome da paleta", obrigatorio=True)
    elif f.get("tipo") == "foto":
        _checar(erros, c, f, "arquivo", _arquivo_ok, MSG_ARQUIVO, obrigatorio=True)
        _nao_e_video(erros, c, f)
        if "enq" in f:
            _val_enq(erros, c + ".enq", f["enq"])
        if "trat" in f:
            _val_trat(erros, c + ".trat", f["trat"])
    elif f.get("tipo") == "video":
        _val_video(erros, c, f)
    else:
        erros.append('%s.tipo: precisa ser "cor", "foto" ou "video"' % c)


def _val_card(erros, c, card, vistos, exigir_ids=False):
    if not isinstance(card, dict):
        erros.append("%s: precisa ser objeto" % c)
        return
    if exigir_ids and "id" not in card:
        erros.append("%s.id: obrigatório" % c)
    if "id" in card:
        if not _id_ok(card["id"]):
            erros.append("%s.id: %s" % (c, MSG_ID))
        # o id vira nome de arquivo, e no macOS e no Windows `C1.jpg` e `c1.jpg` são o mesmo: compara sem a caixa
        elif card["id"].lower() == ID_RESERVADO_CARD:
            erros.append('%s.id: "%s" é reservado (é o nome da folha de contato); use outro' % (c, ID_RESERVADO_CARD))
        elif card["id"].lower() in vistos:
            erros.append("%s.id: repetido (%s)" % (c, card["id"]))
        vistos.add(card["id"].lower() if isinstance(card["id"], str) else None)
    t, m = _enum(*PAPEIS_CARD)
    _checar(erros, c, card, "papel", t, m, obrigatorio=True)
    _checar(erros, c, card, "tipo", lambda v: isinstance(v, str), "precisa ser texto")
    if "fundo" in card:
        _val_fundo(erros, c + ".fundo", card["fundo"])
    pecas = card.get("pecas", [])
    if not isinstance(pecas, list):
        erros.append("%s.pecas: precisa ser lista" % c)
        return
    vp = set()
    for j, p in enumerate(pecas):
        cp = "%s.pecas[%d]" % (c, j)
        _val_peca(erros, cp, p, exigir_ids)
        if isinstance(p, dict) and isinstance(p.get("id"), str) and p["id"]:
            if p["id"] in vp:
                erros.append("%s.id: repetido no card (%s)" % (cp, p["id"]))
            vp.add(p["id"])


def validar(dados, exigir_ids=False):
    """Lista de problemas; vazia = válido. Cada item começa pelo caminho do campo.

    Com exigir_ids=False (rascunho antes do compor) ids ausentes passam; ler e gravar exigem."""
    if not isinstance(dados, dict):
        return ["projeto: precisa ser objeto"]
    erros = []
    if dados.get("versao", VERSAO) != VERSAO or isinstance(dados.get("versao"), bool):
        erros.append("versao: %r não é suportada (esta é a %d)" % (dados.get("versao"), VERSAO))
    _checar(erros, "projeto", dados, "nome", lambda v: isinstance(v, str), "precisa ser texto", obrigatorio=True)
    if "formato" in dados:
        f = dados["formato"]
        if not isinstance(f, dict):
            erros.append("formato: precisa ser objeto {l, a}")
        else:
            for k in ("l", "a"):
                _checar(erros, "formato", f, k, _num, "precisa ser número")
    _checar(erros, "projeto", dados, "marca", lambda v: isinstance(v, dict), "precisa ser objeto")
    _checar(erros, "projeto", dados, "conceito", lambda v: isinstance(v, str), "precisa ser texto")
    _checar(erros, "projeto", dados, "ideia", lambda v: isinstance(v, str), "precisa ser texto")
    _checar(erros, "projeto", dados, "sem_ideia", lambda v: isinstance(v, str), "precisa ser texto")
    _val_revisao(erros, dados)
    _val_caminhos(erros, dados, exigir_ids)
    cards = dados.get("cards", [])
    if not isinstance(cards, list):
        erros.append("cards: precisa ser lista")
        return erros
    vistos = set()
    for i, c in enumerate(cards):
        _val_card(erros, "cards[%d]" % i, c, vistos, exigir_ids)
    return erros


REVISAO_CAMPOS = ("achou", "mudou", "mais_fraco", "quando")
REVISAO_TETO = 400   # letras de cada campo da revisão: é um campo curto


def _val_revisao(erros, dados):
    """`revisao`: o que a revisão de diretora de arte achou e mudou ({achou, mudou, mais_fraco, quando}, textos curtos)."""
    if "revisao" not in dados:
        return
    v = dados["revisao"]
    if not isinstance(v, dict):
        erros.append("revisao: precisa ser objeto {achou, mudou, mais_fraco, quando}")
        return
    for k in v:
        if k not in REVISAO_CAMPOS:
            erros.append("revisao.%s: campo desconhecido (use %s)" % (k, ", ".join(REVISAO_CAMPOS)))
    for k in REVISAO_CAMPOS:
        _checar(erros, "revisao", v, k, lambda x: isinstance(x, str) and len(x) <= REVISAO_TETO,
                "precisa ser texto de até %d letras" % REVISAO_TETO)


@_travado
def anotar_revisao(pasta, **campos):
    """Grava no projeto o que a revisão achou e mudou (só os campos que vierem; texto vazio apaga o campo)."""
    dados = ler(pasta)
    revisao = dict(dados.get("revisao") or {})
    for k, v in campos.items():
        if v is None:
            continue
        if not isinstance(v, str):
            raise ErroProjeto("revisao.%s: precisa ser texto" % k)
        v = " ".join(v.split())
        if len(v) > REVISAO_TETO:
            raise ErroProjeto("revisao.%s: passou de %d letras: diga em uma ou duas frases" % (k, REVISAO_TETO))
        if v:
            revisao[k] = v
        else:
            revisao.pop(k, None)
    dados["revisao"] = revisao
    gravar(pasta, dados)
    return revisao


def _val_caminhos(erros, dados, exigir_ids=False):
    """`caminhos`: {seguro|ousado|fora: {conceito, ideia, cards (os 2)}}; `caminho`: o escolhido ("" = nenhum)."""
    caminhos = dados.get("caminhos", {})
    if not isinstance(caminhos, dict):
        erros.append("caminhos: precisa ser objeto {seguro, ousado, fora}")
        caminhos = {}
    for nome, c in caminhos.items():
        cc = "caminhos.%s" % nome
        if nome not in NOMES_CAMINHO:
            erros.append("%s: o caminho é seguro, ousado ou fora" % cc)
            continue
        if not isinstance(c, dict):
            erros.append("%s: precisa ser objeto {conceito, ideia, cards}" % cc)
            continue
        cheio = lambda v: isinstance(v, str) and bool(v.strip())
        _checar(erros, cc, c, "conceito", cheio, "precisa ser texto, não vazio", obrigatorio=True)
        _checar(erros, cc, c, "ideia", cheio, "precisa ser texto, não vazio", obrigatorio=True)
        cards = c.get("cards")
        if not isinstance(cards, list) or len(cards) != CARDS_DO_CAMINHO:
            erros.append("%s.cards: precisa ser a lista dos %d cards (a capa e o card 2)" % (cc, CARDS_DO_CAMINHO))
            continue
        vistos = set()
        for i, card in enumerate(cards):
            _val_card(erros, "%s.cards[%d]" % (cc, i), card, vistos, exigir_ids)
    _checar(erros, "projeto", dados, "caminho",
            lambda v: v in ("", CAMINHO_MISTURADO) or (isinstance(v, str) and v in caminhos),
            'precisa ser vazio, "misturado" ou o nome de um caminho salvo')


# ---------------------------------------------------------------- padrões

def _enq(enq=None):
    """O `enq` com os campos que faltam no padrão."""
    return dict({"x": 0.5, "y": 0.5, "zoom": 1}, **(enq or {}))


def _trat(trat=None):
    """O `trat` com os campos que faltam no padrão."""
    t = dict(trat or {})
    # `cor` é a cor da película do escurecer e do degradê; `degrade_de`, a borda de onde o degradê parte
    for k, v in (("escurecer", 0), ("degrade", 0), ("desfoque", 0), ("cor", "#000000"), ("degrade_de", "baixo")):
        t.setdefault(k, v)
    for k, (_, _, padrao) in AJUSTES_COR.items():
        t.setdefault(k, padrao)
    return t


def _padroes_texto(o):
    o.setdefault("entrelinha", 1.2)
    o.setdefault("alinhamento", "esq")
    o.setdefault("caixa", "normal")
    o.setdefault("espaco_letras", 0)
    o.setdefault("apoio", None)
    o.setdefault("sangra", False)
    for tr in o["trechos"]:
        tr.setdefault("peso", None)
        tr.setdefault("italico", False)
        tr.setdefault("sublinhado", False)
        tr.setdefault("cor", "texto_escuro")
        tr.setdefault("marca_texto", None)


def _padroes_video(v):
    v.setdefault("inicio", 0)
    v.setdefault("fim", None)
    v.setdefault("quadro", None)
    v.setdefault("som", False)


def _preencher(dados):
    """Cópia com os padrões do esquema preenchidos (supõe dados válidos)."""
    d = copy.deepcopy(dados)
    d.setdefault("versao", VERSAO)
    d.setdefault("formato", {"l": 1080, "a": 1350})
    d.setdefault("marca", {})
    d.setdefault("conceito", "")
    d.setdefault("ideia", "")
    d.setdefault("sem_ideia", "")
    d.setdefault("caminhos", {})
    d.setdefault("caminho", "")
    d.setdefault("cards", [])
    for c in d["caminhos"].values():
        for card in c["cards"]:
            _preencher_card(card)
    for card in d["cards"]:
        _preencher_card(card)
    return d


def _preencher_card(card):
    """Os padrões do esquema num card (supõe card válido), no lugar."""
    card.setdefault("tipo", "")
    card.setdefault("fundo", {"tipo": "cor", "cor": "fundo_claro"})
    card.setdefault("pecas", [])
    f = card["fundo"]
    if f["tipo"] in ("foto", "video"):
        f["enq"] = _enq(f.get("enq"))
        f["trat"] = _trat(f.get("trat"))
    if f["tipo"] == "video":
        _padroes_video(f)
    for p in card["pecas"]:
        p.setdefault("rot", 0)
        t = p["tipo"]
        if t == "texto":
            p.setdefault("a", 0)
            _padroes_texto(p)
        elif t == "foto":
            p["enq"] = _enq(p.get("enq"))
            p["trat"] = _trat(p.get("trat"))
            p.setdefault("raio", 0)
        elif t == "video":
            p["enq"] = _enq(p.get("enq"))
            p["trat"] = _trat(p.get("trat"))
            p.setdefault("raio", 0)
            _padroes_video(p)
        elif t == "recorte":
            p["enq"] = _enq(p.get("enq"))
        elif t == "forma":
            p.setdefault("cor", None)
            p.setdefault("contorno", None)
            p.setdefault("raio", 0)
        elif t == "tarja":
            p.setdefault("l", 0)
            p.setdefault("a", 0)
            p.setdefault("raio", 0)
            p["pad"] = dict({"x": 24, "y": 12}, **(p.get("pad") or {}))
            p.setdefault("ancora", "esq")
            _padroes_texto(p["texto"])


# ---------------------------------------------------------------- operações

def _proximo_id(prefixo, existentes):
    n = 1
    while "%s%d" % (prefixo, n) in existentes:
        n += 1
    return "%s%d" % (prefixo, n)


def _dar_ids_peca(card):
    usados = set(p["id"] for p in card.get("pecas", []) if isinstance(p, dict) and isinstance(p.get("id"), str))
    for p in card.get("pecas", []):
        if isinstance(p, dict) and "id" not in p:
            p["id"] = _proximo_id("p", usados)
            usados.add(p["id"])


def _dar_ids(cards):
    """Preenche ids que faltam (supõe lista de dicts; o resto a validação aponta)."""
    usados = set(c["id"] for c in cards if isinstance(c, dict) and isinstance(c.get("id"), str))
    for c in cards:
        if not isinstance(c, dict):
            continue
        if "id" not in c:
            c["id"] = _proximo_id("c", usados)
            usados.add(c["id"])
        if isinstance(c.get("pecas"), list):
            _dar_ids_peca(c)


def _achar_card(dados, card_id):
    for i, c in enumerate(dados["cards"]):
        if c["id"] == card_id:
            return i, c
    raise ErroProjeto("não existe o card %s" % card_id)


def _achar_peca(card, peca_id):
    for j, p in enumerate(card["pecas"]):
        if p["id"] == peca_id:
            return j, p
    raise ErroProjeto("não existe a peça %s no card %s" % (peca_id, card["id"]))


@_travado
def compor(pasta, cards):
    """Troca todos os cards do projeto pelos da lista e devolve os que ficaram, já com os ids."""
    if not isinstance(cards, list):
        raise ErroProjeto("cards: precisa ser lista")
    dados = ler(pasta)
    novos = copy.deepcopy(cards)
    _dar_ids(novos)
    dados["cards"] = novos
    if dados["caminhos"] and not dados["caminho"]:
        dados["caminho"] = CAMINHO_MISTURADO   # compôs sem escolher: os caminhos saem da tela
    gravar(pasta, dados)
    return novos


def ids(cards):
    """Uma linha por card com o id, o papel e as peças (id e tipo): `c3 meio: p1 foto, p2 forma, p3 texto`."""
    return "\n".join("%s %s: %s" % (c["id"], c["papel"], _pecas_do(c)) for c in cards)


@_travado
def adicionar_card(pasta, card, posicao=None):
    """Acrescenta o card (no fim, ou em `posicao`) e devolve o id dele."""
    dados = ler(pasta)
    novo_card = copy.deepcopy(card)
    if not isinstance(novo_card, dict):
        raise ErroProjeto("card: precisa ser objeto")
    if "id" not in novo_card:
        novo_card["id"] = _proximo_id("c", set(c["id"] for c in dados["cards"]))
    if isinstance(novo_card.get("pecas"), list):
        _dar_ids_peca(novo_card)
    dados["cards"].insert(len(dados["cards"]) if posicao is None else posicao, novo_card)
    gravar(pasta, dados)
    return novo_card["id"]


@_travado
def remover_card(pasta, card_id):
    dados = ler(pasta)
    i, _ = _achar_card(dados, card_id)
    del dados["cards"][i]
    gravar(pasta, dados)


@_travado
def mover_card(pasta, card_id, posicao):
    dados = ler(pasta)
    i, c = _achar_card(dados, card_id)
    del dados["cards"][i]
    dados["cards"].insert(posicao, c)
    gravar(pasta, dados)


@_travado
def duplicar_card(pasta, card_id):
    """Copia o card logo depois do original e devolve o id da cópia."""
    dados = ler(pasta)
    i, c = _achar_card(dados, card_id)
    copia = copy.deepcopy(c)
    copia["id"] = _proximo_id("c", set(x["id"] for x in dados["cards"]))
    dados["cards"].insert(i + 1, copia)
    gravar(pasta, dados)
    return copia["id"]


@_travado
def adicionar_peca(pasta, card_id, peca, posicao=None):
    """Acrescenta a peça (por cima, ou em `posicao`) e devolve o id dela."""
    dados = ler(pasta)
    _, c = _achar_card(dados, card_id)
    nova = copy.deepcopy(peca)
    if not isinstance(nova, dict):
        raise ErroProjeto("peça: precisa ser objeto")
    if "id" not in nova:
        nova["id"] = _proximo_id("p", set(p["id"] for p in c["pecas"]))
    c["pecas"].insert(len(c["pecas"]) if posicao is None else posicao, nova)
    gravar(pasta, dados)
    return nova["id"]


@_travado
def remover_peca(pasta, card_id, peca_id):
    dados = ler(pasta)
    _, c = _achar_card(dados, card_id)
    j, _ = _achar_peca(c, peca_id)
    del c["pecas"][j]
    gravar(pasta, dados)


# campos que são objeto: mudar mescla neles em vez de trocar o objeto inteiro
CAMPOS_OBJETO = ("trat", "enq", "pad", "contorno", "fundo", "texto")


def _mesclar(atual, novo):
    """`novo` por cima de `atual`: objetos se mesclam, null apaga o campo (volta ao padrão), o resto troca."""
    r = copy.deepcopy(atual)
    for k, v in novo.items():
        if v is None:
            r.pop(k, None)
        elif isinstance(v, dict) and isinstance(r.get(k), dict):
            r[k] = _mesclar(r[k], v)
        else:
            r[k] = copy.deepcopy(v)
    return r


def _aplicar(obj, mudancas):
    for k, v in mudancas.items():
        if k in CAMPOS_OBJETO and v is None:
            obj.pop(k, None)
        elif k in CAMPOS_OBJETO and isinstance(v, dict) and isinstance(obj.get(k), dict):
            if k == "fundo" and "tipo" in v and v["tipo"] != obj[k].get("tipo"):
                obj[k] = _mesclar({}, v)     # cor <-> foto: o fundo novo substitui o antigo inteiro
            else:
                obj[k] = _mesclar(obj[k], v)
        else:
            obj[k] = copy.deepcopy(v)


def _recusar(obj, mudancas, campos, msg):
    for k in campos:
        if k in mudancas and mudancas[k] != obj.get(k):
            raise ErroProjeto(msg % k)


@_travado
def mudar_peca(pasta, card_id, peca_id, mudancas):
    """Muda campos da peça; nos campos que são objeto (trat, enq, pad, contorno, texto) só o que veio muda."""
    dados = ler(pasta)
    _, c = _achar_card(dados, card_id)
    _, p = _achar_peca(c, peca_id)
    if not isinstance(mudancas, dict):
        raise ErroProjeto("mudanças: precisa ser objeto")
    _recusar(p, mudancas, ("id", "tipo"),
             "não dá pra mudar o %s de uma peça: remova a peça e adicione outra no lugar")
    _aplicar(p, mudancas)
    gravar(pasta, dados)


@_travado
def mudar_card(pasta, card_id, mudancas):
    """Muda campos do card (papel, tipo, fundo) sem tocar nas peças; o fundo mescla como em mudar_peca."""
    dados = ler(pasta)
    _, c = _achar_card(dados, card_id)
    if not isinstance(mudancas, dict):
        raise ErroProjeto("mudanças: precisa ser objeto")
    _recusar(c, mudancas, ("id", "pecas"),
             "não dá pra mudar %s por aqui: use os comandos de peça, ou remova o card e adicione outro")
    _aplicar(c, mudancas)
    gravar(pasta, dados)


@_travado
def definir_conceito(pasta, texto=None, ideia=None, sem_ideia=None):
    """Grava a frase do conceito visual (None: fica a que está) e, se vier, a ideia visual (o objeto ou a cena que
    mostra o conteúdo) ou o motivo de não ter uma: uma apaga a outra. Devolve o projeto gravado."""
    for nome, v in (("conceito", texto), ("ideia", ideia), ("sem_ideia", sem_ideia)):
        if v is not None and not isinstance(v, str):
            raise ErroProjeto("%s: precisa ser texto" % nome)
    if ideia is not None and sem_ideia is not None:
        raise ErroProjeto("ou a ideia visual, ou o motivo de não ter uma: as duas juntas, não")
    if ideia is not None and not ideia.strip():
        raise ErroProjeto("a ideia veio vazia: diga o objeto ou a cena (--ideia \"<objeto ou cena>\"); nada mudou")
    if sem_ideia is not None and not sem_ideia.strip():
        raise ErroProjeto("o motivo veio vazio: diga por que não tem ideia (--sem-ideia \"<motivo>\"); nada mudou")
    dados = ler(pasta)
    if texto is not None:
        dados["conceito"] = texto.strip()
    if ideia is not None:
        dados["ideia"], dados["sem_ideia"] = ideia.strip(), ""
    if sem_ideia is not None:
        dados["ideia"], dados["sem_ideia"] = "", sem_ideia.strip()
    gravar(pasta, dados)
    return dados


def tem_ideia(dados):
    """O projeto tem a ideia visual, ou o motivo de não ter uma? É o que o `cm compor` exige."""
    return bool((dados.get("ideia") or "").strip() or (dados.get("sem_ideia") or "").strip())


def linha_da_ideia(dados):
    """`ideia: …`, `sem ideia: …` (o motivo) ou None."""
    if (dados.get("ideia") or "").strip():
        return "ideia: " + dados["ideia"]
    if (dados.get("sem_ideia") or "").strip():
        return "sem ideia: " + dados["sem_ideia"]
    return None


def linhas_do_conceito(dados):
    """As linhas que abrem o `cm resumo`: o conceito, e logo abaixo a ideia (ou o motivo de não ter)."""
    linhas = ["conceito: " + dados["conceito"]] if dados.get("conceito", "").strip() else []
    return linhas + [l for l in [linha_da_ideia(dados)] if l]


def _arquivos_do_card(card):
    """(arquivo, o que é) de cada arquivo que o card usa: o do fundo, das fotos, dos recortes e dos desenhos."""
    fundo = card.get("fundo")
    if isinstance(fundo, dict) and fundo.get("tipo") == "foto":
        yield fundo.get("arquivo"), "a foto de fundo"
    if isinstance(fundo, dict) and fundo.get("tipo") == "video":
        yield fundo.get("arquivo"), "o vídeo de fundo"
    nomes = {"foto": "a foto", "recorte": "o recorte", "desenho": "o desenho", "video": "o vídeo"}
    for p in card.get("pecas") or []:
        if isinstance(p, dict) and p.get("tipo") in nomes and "arquivo" in p:
            yield p["arquivo"], nomes[p["tipo"]]


def conferir_arquivos(pasta, cards):
    """Uma frase por arquivo dos cards que não existe ou que sai da pasta do projeto (atalho pra fora)."""
    raiz = os.path.realpath(pasta)
    problemas = []
    for i, card in enumerate(cards, 1):
        if not isinstance(card, dict):
            continue
        for arquivo, oque in _arquivos_do_card(card):
            if not isinstance(arquivo, str) or not _arquivo_ok(arquivo):
                problemas.append("%s do card %d (%r) %s" % (oque, i, arquivo, MSG_ARQUIVO))
                continue
            real = os.path.realpath(os.path.join(raiz, arquivo))
            if not dentro(real, raiz):
                problemas.append("%s do card %d (%s) é um atalho pra fora da pasta do projeto" % (oque, i, arquivo))
            elif not os.path.isfile(real):
                problemas.append("não achei %s do card %d: %s" % (oque, i, arquivo))
    return problemas


@_travado
def gravar_cards_se(pasta, cards, base):
    """Troca os cards do projeto se ele ainda está na versão `base`; devolve (projeto gravado, versão nova).

    Levanta `ErroConflito` se o arquivo mudou depois da `base` (nada é gravado), e `ErroProjeto` com
    `.campos` (os problemas do esquema) ou `.arquivos` (os arquivos que faltam ou saem do projeto)."""
    atual = versao(pasta)
    dados = ler(pasta)
    if atual != base:
        raise ErroConflito(dados, atual)
    if not cards:
        e = ErroProjeto("a tela mandou o projeto sem nenhum card")
        e.campos = ["cards: precisa de ao menos um card"]
        raise e
    dados["cards"] = copy.deepcopy(cards)
    erros = validar(dados, exigir_ids=True)
    if erros:
        e = ErroProjeto("os cards que a tela mandou estão inválidos:\n" + "\n".join(erros))
        e.campos = erros
        raise e
    faltam = conferir_arquivos(pasta, dados["cards"])
    if faltam:
        e = ErroProjeto("\n".join(faltam))
        e.arquivos = faltam
        raise e
    gravar(pasta, dados)
    return _preencher(dados), versao(pasta)


def _pecas_do(card):
    return ", ".join("%s %s" % (p["id"], p["tipo"]) for p in card.get("pecas", [])) or "sem peças"


def contar_palavras(trechos):
    """Quantas palavras tem o texto de uma peça (os trechos emendados, como são desenhados).

    Palavra é o pedaço entre espaços que tem letra ou número: vírgula que abre um trecho, travessão e
    seta soltos não contam. É a conta de palavras do motor inteiro (`resumo` e o A4 do `conferir`)."""
    texto = "".join(tr.get("t") or "" for tr in trechos or [])
    return sum(1 for pedaco in texto.split() if any(c.isalnum() for c in pedaco))


def _palavras(p):
    t = p.get("texto", p) if p["tipo"] == "tarja" else p
    if t.get("papel") == "assinatura":
        return 0
    return contar_palavras(t["trechos"])


def resumo(pasta):
    dados = ler(pasta)
    linhas = linhas_do_conceito(dados)
    for i, c in enumerate(dados["cards"], 1):
        n = sum(_palavras(p) for p in c["pecas"] if p["tipo"] in ("texto", "tarja"))
        linhas.append("%d. %s  %s  %s  %d palavras  [%s]" % (i, c["id"], c["papel"], c["tipo"] or "-", n, _pecas_do(c)))
    return "\n".join(linhas)
