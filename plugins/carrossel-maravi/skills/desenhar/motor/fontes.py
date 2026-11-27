"""Fontes: acha arquivos por família, lê o nome interno e gera @font-face.

Ordem de busca: <dados>/fontes/, depois fontes/ que vem com o plugin, depois as do sistema
(com índice em cache). A primeira pasta que tem a família responde por ela.
Fontes do sistema podem ser .ttf, .otf ou .ttc (cada fonte da coleção entra no índice); nas pastas
da pessoa e do plugin só .ttf e .otf, porque um @font-face não escolhe a fonte dentro de uma coleção.
Família que só existe no sistema não gera @font-face: o navegador acha a instalada pelo nome.
"""

import json
import os
import shutil
import struct
import sys
import tempfile
from pathlib import Path

from motor import dados_dir, trocar
from motor import marca as _marca

EXTENSOES = (".ttf", ".otf")
EXTENSOES_SISTEMA = EXTENSOES + (".ttc",)
BUNDLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fontes")
INDICE = ".indice.json"


class ErroFonte(Exception):
    """Erro de fonte, com mensagem pronta pra mostrar à pessoa."""


# ---------------------------------------------------------------- leitura do arquivo da fonte

def _tabelas(f, inicio=0):
    f.seek(inicio)
    cab = f.read(12)
    if len(cab) < 12 or cab[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        raise ValueError("não é uma fonte TrueType/OpenType")
    n = struct.unpack(">H", cab[4:6])[0]
    dados = f.read(16 * n)
    if len(dados) < 16 * n:
        raise ValueError("fonte truncada")
    t = {}
    for i in range(n):
        tag, _, off, tam = struct.unpack(">4sIII", dados[i * 16:i * 16 + 16])
        t[tag.decode("latin-1")] = (off, tam)
    return t


def _tabela(f, tabelas, tag):
    if tag not in tabelas:
        return None
    off, tam = tabelas[tag]
    f.seek(off)
    return f.read(tam)


def _nomes(b):
    """{nameID: texto}; prefere Windows/inglês, depois qualquer plataforma Unicode/Windows, depois Mac."""
    _, n, base = struct.unpack(">HHH", b[:6])
    achados = {}
    for i in range(n):
        plat, enc, lang, nid, tam, off = struct.unpack(">HHHHHH", b[6 + i * 12:18 + i * 12])
        bruto = b[base + off:base + off + tam]
        try:
            if plat in (0, 3):
                texto = bruto.decode("utf-16-be")
            elif plat == 1 and enc == 0:
                texto = bruto.decode("mac-roman")
            else:
                continue
        except UnicodeDecodeError:
            continue
        rank = 0 if (plat == 3 and lang == 0x409) else 1 if plat in (0, 3) else 2
        if texto.strip() and (nid not in achados or rank < achados[nid][0]):
            achados[nid] = (rank, texto.strip())
    return {nid: v[1] for nid, v in achados.items()}


def _ler_fontes(caminho):
    """Lista de {"familia", "peso_min", "peso_max", "italico"}, uma por fonte do arquivo
    (várias num .ttc); ValueError/OSError se não for fonte legível."""
    try:
        with open(caminho, "rb") as f:
            cab = f.read(12)
            if cab[:4] == b"ttcf":
                n = struct.unpack(">I", cab[8:12])[0]
                if not 0 < n <= 256:
                    raise ValueError("coleção sem fontes")
                offs = struct.unpack(">%dI" % n, f.read(4 * n))
            else:
                offs = (0,)
            return [_ler_face(f, o) for o in offs]
    except struct.error as e:
        raise ValueError("fonte ilegível: %s" % e)


def _ler_fonte(caminho):
    return _ler_fontes(caminho)[0]


def _ler_face(f, inicio):
    t = _tabelas(f, inicio)
    nome = _tabela(f, t, "name")
    if not nome:
        raise ValueError("fonte sem tabela name")
    nomes = _nomes(nome)
    familia = nomes.get(16) or nomes.get(1)
    if not familia:
        raise ValueError("fonte sem nome de família")
    os2 = _tabela(f, t, "OS/2") or b""
    head = _tabela(f, t, "head") or b""
    fvar = _tabela(f, t, "fvar")
    peso = struct.unpack(">H", os2[4:6])[0] if len(os2) >= 6 else 400
    italico = bool(len(os2) >= 64 and struct.unpack(">H", os2[62:64])[0] & 1)
    if len(head) >= 46 and struct.unpack(">H", head[44:46])[0] & 2:
        italico = True
    pmin = pmax = peso
    if fvar and len(fvar) >= 16:
        off, _, qtd, tam = struct.unpack(">HHHH", fvar[4:12])
        for i in range(qtd):
            eixo = fvar[off + i * tam:off + i * tam + 20]
            if len(eixo) == 20 and eixo[:4] == b"wght":
                pmin, _, pmax = [round(v / 65536) for v in struct.unpack(">iii", eixo[4:16])]
    return {"familia": familia, "peso_min": pmin, "peso_max": pmax, "italico": italico}


def _chave(familia):
    return " ".join(familia.split()).casefold()


# ---------------------------------------------------------------- busca

def _escanear(pasta, extensoes=EXTENSOES):
    """Entradas de todas as fontes .ttf/.otf da pasta (e subpastas); arquivos ilegíveis são ignorados."""
    achados = []
    for raiz, _, arquivos in os.walk(pasta):
        for nome in sorted(arquivos):
            if nome.startswith(".") or not nome.lower().endswith(extensoes):
                continue
            caminho = os.path.join(raiz, nome)
            try:
                faces = _ler_fontes(caminho)
            except (OSError, ValueError):
                continue
            for info in faces:
                info["arquivo"] = caminho
                achados.append(info)
    return achados


def _pasta_usuario():
    return os.path.join(dados_dir(), "fontes")


def _pastas_sistema():
    home = os.path.expanduser("~")
    if sys.platform == "darwin":
        return ["/System/Library/Fonts", "/System/Library/Fonts/Supplemental", "/Library/Fonts",
                os.path.join(home, "Library", "Fonts")]
    if sys.platform.startswith("win"):
        local = os.environ.get("LOCALAPPDATA", os.path.join(home, "AppData", "Local"))
        windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or "C:\\Windows"
        # as do sistema e as que a pessoa instalou só pra ela (o "Instalar" do Windows 10 em diante põe lá)
        return [os.path.join(windir, "Fonts"), os.path.join(local, "Microsoft", "Windows", "Fonts")]
    return ["/usr/share/fonts", "/usr/local/share/fonts", os.path.join(home, ".fonts"),
            os.path.join(home, ".local", "share", "fonts")]


def pastas():
    """Todas as pastas de onde uma fonte pode vir: a da pessoa, a do plugin e as do sistema."""
    return [_pasta_usuario(), BUNDLE] + _pastas_sistema()


def _assinatura(pastas):
    """{pasta: mtime} de cada pasta e subpasta que existe; muda quando alguém põe ou tira uma fonte."""
    sig = {}
    for p in pastas:
        for raiz, _, _ in os.walk(p):
            try:
                sig[raiz] = os.stat(raiz).st_mtime
            except OSError:
                pass
    return sig


def _indice_sistema():
    """Entradas das fontes do sistema, com índice em <dados>/fontes/.indice.json."""
    pastas = [p for p in _pastas_sistema() if os.path.isdir(p)]
    sig = _assinatura(pastas)
    arq = os.path.join(_pasta_usuario(), INDICE)
    try:
        with open(arq, encoding="utf-8") as f:
            guardado = json.load(f)
        if guardado.get("assinatura") == sig:
            return guardado["fontes"]
    except (OSError, ValueError, KeyError, AttributeError):
        pass
    fontes_ = []
    for p in pastas:
        fontes_.extend(_escanear(p, EXTENSOES_SISTEMA))
    try:
        os.makedirs(_pasta_usuario(), exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix=".indice-", suffix=".tmp", dir=_pasta_usuario())
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"assinatura": sig, "fontes": fontes_}, f, ensure_ascii=False)
        trocar(tmp, arq)
    except OSError:
        pass  # sem cache só fica mais lento
    return fontes_


def achar(familia):
    """[{"arquivo", "peso_min", "peso_max", "italico", "sistema"}] da família (vazio se não achar)."""
    chave = _chave(familia)
    origens = ((lambda: _escanear(_pasta_usuario()), False), (lambda: _escanear(BUNDLE), False),
               (_indice_sistema, True))
    for origem, sistema in origens:
        achados = [dict({k: e[k] for k in ("arquivo", "peso_min", "peso_max", "italico")}, sistema=sistema)
                   for e in origem() if _chave(e["familia"]) == chave]
        if achados:
            return sorted(achados, key=lambda a: (a["italico"], a["peso_min"], a["arquivo"]))
    return []


# de onde uma família pode vir, na ordem em que `listar` mostra, com a frase de cada origem
ORIGENS = (("plugin", "vem com o plugin"), ("adicionada", "você adicionou"), ("sistema", "instalada no computador"))


def _pesos(faces):
    """Os pesos que os arquivos de uma família têm, em ordem e sem repetir: um número por peso fixo e
    [mínimo, máximo] por arquivo de fonte variável."""
    faixas = sorted({(f["peso_min"], f["peso_max"]) for f in faces})
    return [a if a == b else [a, b] for a, b in faixas]


def _pesos_em_texto(pesos):
    return ", ".join("%d a %d" % tuple(p) if isinstance(p, list) else str(p) for p in pesos)


def listar(busca=None):
    """[{"familia", "origem", "pesos", "italico"}] de toda família que o motor enxerga: as que vêm com o plugin,
    as que a pessoa adicionou e as instaladas no computador, nessa ordem e em ordem alfabética dentro de cada uma.

    Cada família aparece uma vez, na origem que responde por ela em `achar` (a da pessoa ganha da do plugin,
    que ganha da do sistema), com os pesos (`_pesos`) e se tem itálico nessa origem. Com `busca`, só as que
    têm esse trecho no nome, sem olhar caixa nem espaço sobrando."""
    por_origem = {"adicionada": _escanear(_pasta_usuario()), "plugin": _escanear(BUNDLE), "sistema": _indice_sistema()}
    vistas, achadas = set(), {}
    for origem in ("adicionada", "plugin", "sistema"):      # a ordem em que `achar` procura
        faces = {}
        for e in por_origem[origem]:
            faces.setdefault(_chave(e["familia"]), []).append(e)
        achadas[origem] = [{"familia": " ".join(fs[0]["familia"].split()), "origem": origem, "pesos": _pesos(fs),
                            "italico": any(f["italico"] for f in fs)}
                           for chave, fs in sorted(faces.items()) if chave not in vistas]
        vistas.update(faces)
    trecho = _chave(busca or "")
    return [f for origem, _ in ORIGENS for f in achadas[origem] if trecho in _chave(f["familia"])]


def descrever(lista):
    """Uma linha por família de `listar`: `DM Sans · 100 a 1000 · itálico · vem com o plugin`."""
    frases = dict(ORIGENS)
    return "\n".join(" · ".join([f["familia"], _pesos_em_texto(f["pesos"])] + (["itálico"] if f["italico"] else [])
                                 + [frases[f["origem"]]]) for f in lista)


def resumir(lista):
    """A lista curta: as famílias do plugin e as que a pessoa adicionou, linha a linha, e uma última linha
    dizendo quantas mais existem instaladas no computador e como ver (costumam ser centenas)."""
    n = sum(1 for f in lista if f["origem"] == "sistema")
    quantas = "nenhuma outra família instalada" if n == 0 else \
        "mais 1 família instalada" if n == 1 else "mais %d famílias instaladas" % n
    linhas = [descrever([f for f in lista if f["origem"] != "sistema"]),
              "%s no computador: veja todas com --todas, ou procure pelo nome com --busca <trecho>." % quantas]
    return "\n".join(l for l in linhas if l)


def adicionar(arquivo):
    """Copia a fonte para <dados>/fontes/ e devolve {"familia": nome interno, "pesos": [...]}."""
    if not os.path.isfile(arquivo):
        raise ErroFonte("não achei o arquivo %s" % arquivo)
    if not arquivo.lower().endswith(EXTENSOES):
        raise ErroFonte("só entram fontes .ttf ou .otf (recebi %s)" % os.path.basename(arquivo))
    try:
        info = _ler_fonte(arquivo)
    except (OSError, ValueError) as e:
        raise ErroFonte("%s não é uma fonte que eu consiga ler (%s)" % (arquivo, e))
    os.makedirs(_pasta_usuario(), exist_ok=True)
    shutil.copyfile(arquivo, os.path.join(_pasta_usuario(), os.path.basename(arquivo)))
    pesos = sorted(set([info["peso_min"], info["peso_max"]]))
    return {"familia": info["familia"], "pesos": pesos}


# ---------------------------------------------------------------- uso pela marca

def familias(m):
    """As famílias da marca (grita, conversa, extra), sem repetir."""
    vistas = []
    for voz in ("grita", "conversa", "extra"):
        f = m["fontes"].get(voz)
        if f and f["familia"].strip() and f["familia"].strip() not in vistas:
            vistas.append(f["familia"].strip())
    return vistas


def faltando(m):
    """Famílias da marca que não têm arquivo em lugar nenhum."""
    return [f for f in familias(_marca.completar(m)) if not achar(f)]


def so_do_sistema(m):
    """Famílias da marca que só existem instaladas no sistema (o navegador as acha pelo nome)."""
    return [f for f in familias(_marca.completar(m)) if any(a["sistema"] for a in achar(f))]


def css(m, url_de=None):
    """Blocos @font-face de todas as famílias da marca que têm arquivo.

    Sem `url_de`, a URL de cada arquivo é a file:// codificada; com ela, `url_de(caminho_absoluto)` dá a URL
    (a tela serve as fontes pelo próprio servidor)."""
    blocos = []
    for familia in familias(_marca.completar(m)):
        for a in achar(familia):
            if a["sistema"]:
                continue  # instalada: o navegador resolve pelo nome
            peso = ("%d %d" % (a["peso_min"], a["peso_max"])) if a["peso_min"] != a["peso_max"] else str(a["peso_min"])
            caminho = Path(a["arquivo"]).resolve()
            endereco = caminho.as_uri() if url_de is None else url_de(str(caminho))
            blocos.append(
                '@font-face {\n  font-family: "%s";\n  src: url("%s");\n  font-weight: %s;\n  font-style: %s;\n}'
                % (familia.replace('"', ""), endereco, peso, "italic" if a["italico"] else "normal"))
    return "\n".join(blocos)
