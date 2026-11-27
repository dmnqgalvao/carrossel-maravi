"""O modelo de estrutura de um post da referência, pra "fazer igual a esse post".

A estrutura guarda, card a card, onde as coisas ficam e quanto cabe: o papel do card, a forma de pôr a foto,
o fundo, a caixa da foto e de cada texto (em fração do card), o tamanho da letra e quantas palavras. Nunca o que
estava escrito: a copy é da pessoa, e a da referência não entra no carrossel novo. O `rascunho` sai das medidas
(`referencia.medidas`); de PDF os textos vêm medidos, de imagem vêm vazios pra o modelo preencher olhando a
página. Fica em `referencias/<rótulo>/estruturas/p<de>-<ate>.json`.
"""

import json
import os
import re

from motor import dentro, gravar_por_troca, marca, referencia
from motor.projeto import PAPEIS_CARD, PAPEIS_TEXTO, contar_palavras
from motor.referencia import ErroReferencia

VERSAO = 1
# as quatro que o motor mede, e as formas de foto do `repertorio.md` que a medida não separa
FORMAS = ("foto-cheia", "foto-em-janela", "card-partido", "tipografia")
FORMAS_DO_REPERTORIO = ("cartao-sobre-foto", "mosaico", "pessoa-recortada-sobre-cor")
FUNDOS = ("claro", "escuro", "foto")
ALINHAMENTOS = ("esquerda", "centro", "direita")
CONTEUDO = ("t", "texto", "copy", "trechos")    # chaves que guardariam o que estava escrito
OBS_MAX = 200
RECURSO_MAX = 80

# juntar as linhas de um PDF em blocos de texto
MESMO_TAM = 0.05           # linhas com tamanhos a até 5% são da mesma voz
VAO_LINHA = 0.8            # e entram no mesmo bloco se o vão até a de cima (que pode ser negativo: as caixas das
                           # linhas se encostam) é menor que isto × o tamanho
ALINHA_TOL = 0.02          # bordas a até 2% da largura do card contam como alinhadas
DETALHE = 0.75             # texto menor que isto × o corpo é detalhe

_CAMPOS = {"raiz": {"versao", "referencia", "paginas", "cards"},
           "card": {"pagina", "papel", "forma", "fundo", "foto", "textos", "recursos", "obs", "estimado"},
           "texto": {"papel", "caixa", "alinhamento", "tam", "palavras"}}


# ---------------------------------------------------------------- as páginas da referência

def _numeros(nome_marca, rotulo, medidas):
    """Os números das páginas guardadas, na ordem do `medidas.json`."""
    pasta = os.path.join(referencia._pasta_referencias(nome_marca), rotulo, "paginas")
    nomes = [n for n in (os.listdir(pasta) if os.path.isdir(pasta) else []) if re.match(r"^p\d{3,}\.jpg$", n)]
    numeros = sorted(int(n[1:-4]) for n in nomes)
    if len(numeros) != len(medidas):
        raise ErroReferencia("a referência %s está incompleta (%d medidas, %d páginas): guarde de novo"
                             % (rotulo, len(medidas), len(numeros)))
    return numeros


def _escolher(numeros, paginas, rotulo):
    """Os índices das páginas do intervalo; o intervalo tem de começar e terminar em página que existe."""
    if paginas is None:
        return list(range(len(numeros)))
    de, ate = paginas
    if ate < de or de not in numeros or ate not in numeros:
        raise ErroReferencia("páginas %d-%d fora da referência %s, que tem as páginas %d a %d"
                             % (de, ate, rotulo, numeros[0], numeros[-1]))
    return [i for i, n in enumerate(numeros) if de <= n <= ate]


# ---------------------------------------------------------------- textos medidos do PDF

def _blocos(textos):
    """Linhas do PDF juntas em blocos (mesma voz, uma embaixo da outra): [{"tam", "linhas": [texto]}]."""
    blocos = []
    for t in sorted(textos, key=lambda t: (t["y"], t["x"])):
        b = blocos[-1] if blocos else None
        if b is not None and abs(t["tam"] - b["tam"]) <= MESMO_TAM * b["tam"] \
                and -VAO_LINHA * b["tam"] < t["y"] - (b["y"] + b["a"]) < VAO_LINHA * b["tam"] \
                and not t["t"].startswith("@") and not b["assinatura"]:
            x1 = max(b["x"] + b["l"], t["x"] + t["l"])
            b["x"] = min(b["x"], t["x"])
            b["l"] = x1 - b["x"]
            b["a"] = t["y"] + t["a"] - b["y"]
            b["linhas"].append(t)
        else:
            blocos.append({"x": t["x"], "y": t["y"], "l": t["l"], "a": t["a"], "tam": t["tam"], "linhas": [t],
                           "assinatura": t["t"].startswith("@")})
    return blocos


def _alinhamento(b, largura):
    linhas = b["linhas"]
    esq = [t["x"] / largura for t in linhas]
    dir_ = [(t["x"] + t["l"]) / largura for t in linhas]
    meio = [(a + d) / 2 for a, d in zip(esq, dir_)]
    if len(linhas) > 1:
        if max(esq) - min(esq) <= ALINHA_TOL:
            return "esquerda"
        if max(meio) - min(meio) <= ALINHA_TOL:
            return "centro"
        if max(dir_) - min(dir_) <= ALINHA_TOL:
            return "direita"
        return "esquerda"
    if abs(meio[0] - 0.5) <= ALINHA_TOL and esq[0] > 0.15:
        return "centro"
    return "direita" if esq[0] > 0.5 and dir_[0] > 1 - 0.15 else "esquerda"


def _textos(medida):
    """Os blocos de texto da página com papel, caixa, alinhamento, tamanho e palavras; sem o texto."""
    largura, altura = float(medida["l"]), float(medida["a"])
    blocos = _blocos(medida["textos"])
    voz = [b for b in blocos if not b["assinatura"]]
    if not voz:
        maior = corpo = None
    else:
        maior = max(b["tam"] for b in voz)
        palavras = {}
        for b in voz:
            palavras[b["tam"]] = palavras.get(b["tam"], 0) + sum(contar_palavras([t]) for t in b["linhas"])
        resto = {tam: n for tam, n in palavras.items() if tam < maior}
        corpo = max(resto, key=lambda tam: (resto[tam], tam)) if resto else maior
    saida = []
    for b in blocos:
        if b["assinatura"]:
            papel = "assinatura"
        elif b["tam"] >= maior * (1 - MESMO_TAM):
            papel = "titulo"
        elif b["tam"] < DETALHE * corpo:
            papel = "detalhe"
        else:
            papel = "corpo"
        caixa = {"x": round(b["x"] / largura, 3), "y": round(b["y"] / altura, 3),
                 "l": round(min(b["l"] / largura, 1 - b["x"] / largura), 3),
                 "a": round(min(b["a"] / altura, 1 - b["y"] / altura), 3)}
        saida.append({"papel": papel, "caixa": caixa, "alinhamento": _alinhamento(b, largura),
                      "tam": round(b["tam"]), "palavras": sum(contar_palavras([t]) for t in b["linhas"])})
    return saida


# ---------------------------------------------------------------- rascunho

def rascunho(nome_marca, rotulo, paginas=None):
    """O modelo de estrutura que sai das medidas da referência `rotulo` (todas as páginas, ou `paginas` =
    (de, até) com os números delas): primeiro card capa, último fecho, forma e fundo estimados pelo motor,
    caixa da foto, e os textos medidos quando a referência é PDF (de imagem, `textos` vem vazio)."""
    medidas = referencia.medidas(nome_marca, rotulo)
    numeros = _numeros(nome_marca, rotulo, medidas)
    indices = _escolher(numeros, paginas, rotulo)
    cards = []
    for k, i in enumerate(indices):
        m = medidas[i]
        im = m["imagem"]
        papel = "capa" if k == 0 else "fecho" if k == len(indices) - 1 else "meio"
        foto = dict(im["foto"]["caixa"]) if im.get("foto") else None
        cards.append({"pagina": numeros[i], "papel": papel, "forma": im["forma"], "fundo": im["fundo"],
                      "foto": foto, "textos": _textos(m), "recursos": [], "obs": "", "estimado": True})
    return {"versao": VERSAO, "referencia": rotulo, "paginas": [numeros[indices[0]], numeros[indices[-1]]],
            "cards": cards}


# ---------------------------------------------------------------- validar

def _numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _caixa(c, onde, erros):
    if not isinstance(c, dict) or set(c) != {"x", "y", "l", "a"} or not all(_numero(c[k]) for k in c):
        erros.append("%s: a caixa precisa de x, y, l e a, números em fração do card" % onde)
        return
    if not all(0 <= c[k] <= 1 for k in c) or c["l"] <= 0 or c["a"] <= 0 \
            or c["x"] + c["l"] > 1.001 or c["y"] + c["a"] > 1.001:
        erros.append("%s: caixa fora do card (x, y, l e a vão de 0 a 1, e x + l, y + a até 1)" % onde)


def _conteudo(obj, onde, erros):
    """Chave que guardaria o que estava escrito, em qualquer nível."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in CONTEUDO:
                erros.append("%s: a chave `%s` guardaria o que estava escrito; a estrutura guarda onde e quanto, "
                             "nunca o texto" % (onde, k))
            else:
                _conteudo(v, onde, erros)
    elif isinstance(obj, list):
        for v in obj:
            _conteudo(v, onde, erros)


def _sobra(obj, campos, onde, erros):
    for k in sorted(set(obj) - campos - set(CONTEUDO)):
        erros.append("%s: chave desconhecida `%s`" % (onde, k))


def _texto(t, onde, erros):
    if not isinstance(t, dict):
        erros.append("%s: cada texto é um objeto" % onde)
        return
    _sobra(t, _CAMPOS["texto"], onde, erros)
    if t.get("papel") not in PAPEIS_TEXTO:
        erros.append("%s: papel %r (use %s)" % (onde, t.get("papel"), ", ".join(PAPEIS_TEXTO)))
    _caixa(t.get("caixa"), onde, erros)
    if t.get("alinhamento") not in ALINHAMENTOS:
        erros.append("%s: alinhamento %r (use %s)" % (onde, t.get("alinhamento"), ", ".join(ALINHAMENTOS)))
    if not _numero(t.get("tam")) or t["tam"] <= 0:
        erros.append("%s: tam precisa ser um número (px num card de 1080)" % onde)
    if not isinstance(t.get("palavras"), int) or isinstance(t.get("palavras"), bool) or t["palavras"] < 0:
        erros.append("%s: palavras precisa ser um número inteiro" % onde)


def _card(c, n, intervalo, erros):
    onde = "card %d" % n
    if not isinstance(c, dict):
        erros.append("%s: cada card é um objeto" % onde)
        return
    _sobra(c, _CAMPOS["card"], onde, erros)
    pagina = c.get("pagina")
    if not isinstance(pagina, int) or isinstance(pagina, bool):
        erros.append("%s: página precisa ser o número da página da referência" % onde)
    elif intervalo and not intervalo[0] <= pagina <= intervalo[1]:
        erros.append("%s: página %d fora das páginas %d-%d da estrutura" % (onde, pagina, intervalo[0], intervalo[1]))
    if c.get("papel") not in PAPEIS_CARD:
        erros.append("%s: papel %r (use %s)" % (onde, c.get("papel"), ", ".join(PAPEIS_CARD)))
    if c.get("forma") not in FORMAS + FORMAS_DO_REPERTORIO:
        erros.append("%s: forma %r (use %s)" % (onde, c.get("forma"), ", ".join(FORMAS + FORMAS_DO_REPERTORIO)))
    if c.get("fundo") not in FUNDOS:
        erros.append("%s: fundo %r (use %s)" % (onde, c.get("fundo"), ", ".join(FUNDOS)))
    if c.get("foto") is not None:
        _caixa(c["foto"], onde + ", foto", erros)
    textos = c.get("textos")
    if not isinstance(textos, list):
        erros.append("%s: textos precisa ser uma lista (vazia, se não há texto)" % onde)
    else:
        for i, t in enumerate(textos, 1):
            _texto(t, "%s, texto %d" % (onde, i), erros)
    recursos = c.get("recursos")
    if not isinstance(recursos, list) or not all(isinstance(r, str) and len(r) <= RECURSO_MAX for r in recursos):
        erros.append("%s: recursos é uma lista de nomes curtos (até %d letras cada)" % (onde, RECURSO_MAX))
    if not isinstance(c.get("obs"), str) or len(c["obs"]) > OBS_MAX:
        erros.append("%s: obs é um texto de até %d letras" % (onde, OBS_MAX))
    if not isinstance(c.get("estimado"), bool):
        erros.append("%s: estimado é true ou false" % onde)


def validar(dados):
    """Os erros do modelo de estrutura, um por frase (lista vazia: está certo)."""
    if not isinstance(dados, dict):
        return ["a estrutura precisa ser um objeto JSON, como o que o --rascunho imprime"]
    erros = []
    _conteudo(dados, "estrutura", erros)
    _sobra(dados, _CAMPOS["raiz"], "estrutura", erros)
    if dados.get("versao") != VERSAO:
        erros.append("versao precisa ser %d" % VERSAO)
    if not isinstance(dados.get("referencia"), str) or not dados["referencia"]:
        erros.append("referencia precisa ser o rótulo da referência")
    p = dados.get("paginas")
    intervalo = None
    if isinstance(p, list) and len(p) == 2 and all(isinstance(n, int) and not isinstance(n, bool) for n in p) \
            and 1 <= p[0] <= p[1]:
        intervalo = p
    else:
        erros.append("paginas precisa ser [de, até], os números da primeira e da última página")
    cards = dados.get("cards")
    if not isinstance(cards, list) or not cards:
        erros.append("a estrutura precisa de pelo menos um card")
    else:
        for n, c in enumerate(cards, 1):
            _card(c, n, intervalo, erros)
    return erros


# ---------------------------------------------------------------- gravar e ler

def _arquivo(nome_marca, rotulo, de, ate):
    """O caminho do JSON, conferido: nem `estruturas/` nem a pasta do rótulo levam pra fora da marca."""
    pasta = os.path.join(referencia._pasta_referencias(nome_marca), rotulo, "estruturas")
    if not dentro(pasta, marca.pasta_da_marca(nome_marca)):
        raise ErroReferencia("a pasta %s aponta pra fora da pasta da marca (é um atalho). Apague esse atalho e "
                             "rode de novo." % pasta)
    return os.path.join(pasta, "p%d-%d.json" % (de, ate))


def _intervalo_padrao(nome_marca, rotulo, paginas):
    medidas = referencia.medidas(nome_marca, rotulo)
    numeros = _numeros(nome_marca, rotulo, medidas)
    indices = _escolher(numeros, paginas, rotulo)
    return numeros[indices[0]], numeros[indices[-1]]


def gravar(nome_marca, rotulo, dados):
    """Confere e grava o modelo de estrutura (substituindo o das mesmas páginas); devolve o caminho."""
    erros = validar(dados)
    if not erros and dados["referencia"] != rotulo:
        erros.append("a estrutura é da referência %s, não da %s" % (dados["referencia"], rotulo))
    if erros:
        raise ErroReferencia("a estrutura não foi gravada; corrija e grave de novo:\n"
                             + "\n".join("- " + e for e in erros))
    de, ate = _intervalo_padrao(nome_marca, rotulo, tuple(dados["paginas"]))
    caminho = _arquivo(nome_marca, rotulo, de, ate)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    texto = json.dumps(dados, ensure_ascii=False, indent=2)

    def escrever(tmp):
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(texto)
    gravar_por_troca(caminho, escrever)
    return caminho


def ler(nome_marca, rotulo, paginas=None):
    """O modelo de estrutura guardado dessas páginas (sem `paginas`: o da referência inteira), ou None."""
    de, ate = _intervalo_padrao(nome_marca, rotulo, paginas)
    caminho = _arquivo(nome_marca, rotulo, de, ate)
    if not os.path.isfile(caminho):
        return None
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except ValueError:
        raise ErroReferencia("a estrutura %s está corrompida: grave de novo com --gravar" % caminho)
