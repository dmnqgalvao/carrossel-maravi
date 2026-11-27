"""A ficha de estilo (`estilo.md`, versão 2): campos fixos, evidência em cada afirmação e dúvidas marcadas.

`esqueleto` imprime a ficha a preencher, com o que o motor mediu nas referências já escrito e `?` onde só o
olho responde; `conferir` diz o que impede gravar (o `referencia.gravar_estilo` chama); `identidade` tira da
ficha os campos de `marca.json`. Linha de campo: `- <campo>: <valor> [marcador]`, e os marcadores são
`[medido: <rótulo> p3 p9; <rótulo>]`, `[visto: …]`, `[dito]` e `[dúvida]`.
"""

import json
import os
import re
import statistics
from collections import Counter

from motor import marca, referencia
from motor import medida as medida_imagem
from motor.projeto import NOMES_PALETA

VERSAO = 2
SECOES = ("Identidade", "Capa", "Miolo", "Fecho", "Ritmo", "Fotos", "Recursos", "Nunca", "Medidas", "Dúvidas")
# os campos de cada seção, na ordem do esqueleto (Nunca e Dúvidas são listas livres)
ORDEM = {
    "Identidade": ("paleta", "fonte que grita", "fonte que conversa", "caixa do título", "margem", "cantos", "enfeite",
                   "assinatura", "traço fixo"),
    "Capa": ("foto", "o que carrega", "texto", "acento na capa"),
    "Miolo": ("formas", "onde a foto entra", "bloco de texto", "destaque", "série"),
    "Fecho": ("como termina",),
    "Ritmo": ("cards por carrossel", "o que alterna"),
    "Fotos": ("tratamento", "película", "legibilidade"),
    "Recursos": ("elementos que se repetem",),
    "Nunca": (),
    "Medidas": ("título do miolo", "corpo", "palavras por card"),
    "Dúvidas": (),
}
OPCIONAIS = ("acento na capa", "série")
CAMPOS = {s: tuple(c for c in campos if c not in OPCIONAIS) for s, campos in ORDEM.items()}
PELICULAS = ("preta", "fundo_escuro", "acento", "nenhuma")
FECHADOS = {"caixa do título": marca.CAIXAS, "cantos": marca.CANTOS, "enfeite": marca.ENFEITES,
            "legibilidade": marca.LEGIBILIDADES, "película": PELICULAS}

TITULO_SOBRE_CORPO = 1.25   # tamanho a partir do qual um texto do PDF é título, em vezes o corpo
FAIXA = 0.10                # tamanhos a até isto (fração) do mais comum entram na faixa medida

_CAMPO = re.compile(r"^- ([^:\[\]]+?):\s*(.*)$")
_MARCADOR = re.compile(r"\s*\[(medido|visto)(?::([^\[\]]*))?\]\s*$|\s*\[(dito|dúvida)\]\s*$")
_ARROBA = re.compile(r"(?<![\w.])@[A-Za-z0-9_][A-Za-z0-9_.]*")
_PAGINA = re.compile(r"^p(\d+)$")
_DICA = {c: "%s ou %s" % (", ".join(o[:-1]), o[-1]) for c, o in FECHADOS.items()}
# como escrever os campos que o `identidade` lê, mostrado no esqueleto
_FORMATO = {"fonte que grita": "Família peso, e o jeito dela: Work Sans 700, sem serifa larga",
            "fonte que conversa": "Família peso, e o jeito dela",
            "margem": "N px", "assinatura": "nenhuma, ou arroba @suamarca em %s" % "|".join(marca.POSICOES),
            "palavras por card": "alvo N, teto N", "título do miolo": "N a N px", "corpo": "N a N px"}


# ---------------------------------------------------------------- ler a ficha

def _marcadores(resto):
    """(valor, [(tipo, conteúdo ou None)]) com os marcadores do fim da linha, na ordem em que aparecem."""
    achados = []
    while True:
        m = _MARCADOR.search(resto)
        if not m:
            break
        achados.insert(0, (m.group(1), m.group(2)) if m.group(1) else (m.group(3), None))
        resto = resto[:m.start()]
    return resto.strip(), achados


def _ler(texto):
    """{"preambulo": [(n, linha)], "secoes": [(nome, n)], "itens": [{secao, campo, valor, marcadores, n, linha}],
    "soltas": [(secao, n, linha)]} de uma ficha; não julga nada."""
    lido = {"preambulo": [], "secoes": [], "itens": [], "soltas": []}
    secao = None
    for n, linha in enumerate(texto.splitlines(), 1):
        if linha.startswith("## "):
            secao = linha[3:].strip()
            lido["secoes"].append((secao, n))
            continue
        if secao is None:
            lido["preambulo"].append((n, linha))
            continue
        if not linha.strip():
            continue
        if not linha.startswith("- "):
            lido["soltas"].append((secao, n, linha))
            continue
        if secao == "Nunca":                  # lista livre: cada linha é uma coisa, com marcador
            valor, marcas = _marcadores(linha[2:])
            campo = None
        else:
            m = _CAMPO.match(linha)
            if not m:
                lido["soltas"].append((secao, n, linha))
                continue
            campo = m.group(1).strip()
            valor, marcas = (m.group(2).strip(), []) if secao == "Dúvidas" else _marcadores(m.group(2))
        lido["itens"].append({"secao": secao, "campo": campo, "valor": valor, "marcadores": marcas, "n": n,
                              "linha": linha})
    return lido


# ---------------------------------------------------------------- conferir

def _paginas_guardadas(nome_marca):
    """{rótulo: {números das páginas}} das referências guardadas da marca."""
    raiz = referencia._pasta_referencias(nome_marca)
    saida = {}
    for r in referencia.listar(nome_marca):
        pasta = os.path.join(raiz, r["rotulo"], "paginas")
        nomes = os.listdir(pasta) if os.path.isdir(pasta) else []
        saida[r["rotulo"]] = {int(m.group(1)) for m in (re.match(r"^p(\d+)\.jpg$", x) for x in nomes) if m}
    return saida


def _conferir_evidencia(onde, tipo, conteudo, guardadas, erros):
    grupos = [g.strip() for g in (conteudo or "").split(";")]
    if not any(grupos):
        erros.append("%s: o marcador [%s: …] precisa dizer de que referência (ex.: [%s: ref-1 p3 p9])" % (onde, tipo, tipo))
        return
    for grupo in grupos:
        if not grupo:
            erros.append("%s: sobrou um `;` vazio no marcador [%s: …]" % (onde, tipo))
            continue
        rotulo, *paginas = grupo.split()
        if rotulo not in guardadas:
            erros.append("%s: a referência %s não existe (as guardadas: %s)"
                         % (onde, rotulo, ", ".join(sorted(guardadas)) or "nenhuma"))
            continue
        for p in paginas:
            m = _PAGINA.match(p)
            if not m:
                erros.append("%s: no marcador, `%s` não é página (escreva p3, p9…)" % (onde, p))
            elif int(m.group(1)) not in guardadas[rotulo]:
                tem = sorted(guardadas[rotulo])
                erros.append("%s: a referência %s não tem a página %s (%s)" % (
                    onde, rotulo, p, "vai de p%d a p%d" % (tem[0], tem[-1]) if tem else "não tem página"))


def conferir(nome_marca, texto):
    """{"erros": [frases], "duvidas": [campos marcados [dúvida], na ordem]}: com erro, a ficha não é gravada."""
    lido = _ler(texto if isinstance(texto, str) else "")
    erros, duvidas = [], []

    versoes = [l.strip() for _, l in lido["preambulo"] if re.match(r"^\s*ficha\s*:", l)]
    if versoes != ["ficha: %d" % VERSAO]:
        erros.append("falta a linha `ficha: %d` antes da primeira seção (logo abaixo do `# Estilo de …`)" % VERSAO)

    nomes = [s for s, _ in lido["secoes"]]
    for s, n in lido["secoes"]:
        if s not in SECOES:
            erros.append("linha %d: seção que a ficha não tem: ## %s (as seções são: %s)" % (n, s, ", ".join(SECOES)))
    for s in SECOES:
        if nomes.count(s) > 1:
            erros.append("a seção ## %s está repetida" % s)
        elif s not in nomes:
            erros.append("falta a seção ## %s" % s)
    conhecidas = [s for s in nomes if s in SECOES]
    if len(set(conhecidas)) == len(conhecidas) and conhecidas != sorted(conhecidas, key=SECOES.index):
        erros.append("seções fora de ordem: a ordem é %s" % ", ".join(SECOES))

    for secao, n, linha in lido["soltas"]:
        if secao in SECOES:
            erros.append("linha %d (## %s): fora do formato `- campo: valor [marcador]`: %s" % (n, secao, linha.strip()))

    guardadas = _paginas_guardadas(nome_marca)
    vistos = {}
    perguntas = {i["campo"] for i in lido["itens"] if i["secao"] == "Dúvidas"}
    for item in lido["itens"]:
        secao, campo, n = item["secao"], item["campo"], item["n"]
        if secao not in SECOES or secao == "Dúvidas":
            continue
        onde = "linha %d (%s)" % (n, campo or secao)
        if campo is not None:
            if campo not in ORDEM[secao]:
                erros.append("linha %d: a seção ## %s não tem o campo `%s` (os campos: %s)"
                             % (n, secao, campo, ", ".join(ORDEM[secao])))
                continue
            if (secao, campo) in vistos:
                erros.append("linha %d: o campo `%s` já apareceu na linha %d" % (n, campo, vistos[(secao, campo)]))
                continue
            vistos[(secao, campo)] = n
        if not item["valor"]:
            erros.append("%s: sem valor" % onde)
        elif "?" in item["valor"]:
            erros.append("%s: valor com `?`: escreva o melhor palpite e marque [dúvida], com a pergunta em ## Dúvidas"
                         % onde)
        if not item["marcadores"]:
            erros.append("%s: sem marcador no fim da linha ([medido: …], [visto: …], [dito] ou [dúvida])" % onde)
        for tipo, conteudo in item["marcadores"]:
            if tipo in ("medido", "visto"):
                _conferir_evidencia(onde, tipo, conteudo, guardadas, erros)
            elif tipo == "dúvida" and campo is not None:
                duvidas.append(campo)
                if campo not in perguntas:
                    erros.append("%s: está em [dúvida] e falta a pergunta em ## Dúvidas, numa linha `- %s: …`"
                                 % (onde, campo))
        if campo in FECHADOS and item["valor"]:
            primeira = re.split(r"[\s,;.]+", item["valor"].strip())[0]
            if primeira not in FECHADOS[campo]:
                erros.append("%s: a primeira palavra precisa ser %s (veio `%s`)" % (onde, _DICA[campo], primeira))

    for secao, obrigatorios in CAMPOS.items():
        if secao in nomes:
            for campo in obrigatorios:
                if (secao, campo) not in vistos:
                    erros.append("## %s: falta o campo `%s`" % (secao, campo))

    assinatura = {i["n"] for i in lido["itens"] if i["secao"] == "Identidade" and i["campo"] == "assinatura"}
    for n, linha in enumerate(texto.splitlines() if isinstance(texto, str) else [], 1):
        if n not in assinatura:
            for a in _ARROBA.findall(linha):
                erros.append("linha %d: arroba fora do campo `assinatura` (%s): a ficha não leva perfil de ninguém, "
                             "só a assinatura da própria marca" % (n, a))
    return {"erros": erros, "duvidas": duvidas}


# ---------------------------------------------------------------- identidade

def _fonte(valor):
    m = re.match(r"^(.*?\S)\s+(\d{1,4})$", valor.split(",")[0].strip())
    if not m or not 1 <= int(m.group(2)) <= 1000 or not re.search(r"[A-Za-zÀ-ÿ]", m.group(1)):
        return None
    return {"familia": m.group(1), "peso": int(m.group(2))}


def identidade(texto):
    """A marca parcial que sai da ficha, pra `cm marca criar` ou `mudar`. Campo em [dúvida] e linha que não
    segue o formato ficam de fora (o padrão da marca vale até a resposta)."""
    lido = _ler(texto if isinstance(texto, str) else "")
    campos = {}
    for i in lido["itens"]:
        if i["secao"] in ("Identidade", "Fotos", "Medidas") and i["campo"] and i["valor"] \
                and not any(t == "dúvida" for t, _ in i["marcadores"]):
            campos.setdefault(i["campo"], i["valor"])
    m = {}
    cores = {}
    for nome, valor in re.findall(r"\b(%s)\s+(#[0-9a-fA-F]{6}|nenhum|nenhuma)\b" % "|".join(
            sorted(NOMES_PALETA, key=len, reverse=True)), campos.get("paleta", "")):
        cores.setdefault(nome, valor.lower() if valor.startswith("#") else None)
    cores = {k: v for k, v in cores.items() if v is not None or k == "acento2"}   # só o acento2 pode faltar
    if cores:
        m["cores"] = cores
    fontes = {}
    for papel, campo in (("grita", "fonte que grita"), ("conversa", "fonte que conversa")):
        f = _fonte(campos.get(campo, ""))
        if f:
            fontes[papel] = f
    if fontes:
        m["fontes"] = fontes
    for chave, campo in (("titulo_caixa", "caixa do título"), ("cantos", "cantos"), ("enfeite", "enfeite"),
                         ("legibilidade", "legibilidade")):
        if campo in campos:
            primeira = re.split(r"[\s,;.]+", campos[campo].strip())[0]
            if primeira in FECHADOS[campo]:
                m[chave] = primeira
    margem = re.match(r"^(\d+)\s*px\b", campos.get("margem", ""))
    if margem:
        m["margem"] = int(margem.group(1))
    alvo = re.search(r"\balvo\s+(\d+)", campos.get("palavras por card", ""))
    teto = re.search(r"\bteto\s+(\d+)", campos.get("palavras por card", ""))
    if alvo and teto and 1 <= int(alvo.group(1)) <= int(teto.group(1)):
        m["texto"] = {"alvo": int(alvo.group(1)), "teto": int(teto.group(1))}
    assinatura = campos.get("assinatura", "")
    arroba = re.match(r"^arroba\s+(@[A-Za-z0-9_][A-Za-z0-9_.]*)\s+em\s+(%s)\b" % "|".join(marca.POSICOES), assinatura)
    if re.match(r"^nenhuma\b", assinatura):
        m["assinatura"] = {"tipo": "nenhuma"}
    elif arroba:
        m["assinatura"] = {"tipo": "arroba", "texto": arroba.group(1), "posicao": arroba.group(2)}
    return m


def e_ficha(texto):
    """Se o texto é uma ficha (tem a linha `ficha: N` antes da primeira seção)."""
    return any(re.match(r"^\s*ficha\s*:", l) for _, l in _ler(texto or "")["preambulo"])


# ---------------------------------------------------------------- esqueleto

def _referencias(nome_marca):
    """[{rotulo, paginas, numeros, texto, de, resumo, medidas, imagem}] de cada referência guardada."""
    raiz = referencia._pasta_referencias(nome_marca)
    guardadas = _paginas_guardadas(nome_marca)
    refs = []
    for r in referencia.listar(nome_marca):
        lista = referencia.medidas(nome_marca, r["rotulo"])
        numeros = sorted(guardadas[r["rotulo"]])
        if len(numeros) != len(lista):
            numeros = list(range(1, len(lista) + 1))
        try:
            with open(os.path.join(raiz, r["rotulo"], "resumo.json"), encoding="utf-8") as f:
                resumo = json.load(f)
        except (OSError, ValueError):
            resumo = {}
        refs.append(dict(r, numeros=numeros, resumo=resumo, medidas=lista,
                         imagem=medida_imagem.resumir([m["imagem"] for m in lista], numeros)))
    return refs


def _faixa(valores, unidade=""):
    a, b = int(round(min(valores))), int(round(max(valores)))
    return ("%d%s" % (a, unidade)) if a == b else ("%d a %d%s" % (a, b, unidade))


def _marcador(rotulos):
    return "[medido: %s]" % "; ".join(rotulos)


def _miolo(lista):
    return lista[1:-1] if len(lista) >= 3 else lista


def _tamanhos(refs):
    """(corpo, título) em faixas de px de um card de 1080, do texto medido no miolo dos PDFs; None no que falta."""
    letras = Counter()
    for r in refs:
        for m in _miolo(r["medidas"]):
            for t in m["textos"]:
                letras[t["tam"]] += len("".join(t["t"].split()))
    if not letras:
        return None, None
    corpo = max(letras, key=lambda t: (letras[t], -t))

    def faixa(centro):
        return [t for t in letras if abs(t - centro) <= FAIXA * centro]

    grandes = Counter({t: n for t, n in letras.items() if t >= TITULO_SOBRE_CORPO * corpo})
    titulo = max(grandes, key=lambda t: (grandes[t], t)) if grandes else None
    return faixa(corpo), (faixa(titulo) if titulo else None)


def _medido(refs):
    """As linhas do bloco medido, que vem antes da ficha e não entra nela."""
    linhas = ["medido nas referências (não entra na ficha: use pra preencher, e confira na folha):"]
    for r in refs:
        n = len(r["numeros"])
        linhas.append("  %s: %d páginas, %s%s" % (r["rotulo"], n, "com medidas de texto" if r["medidas_de_texto"]
                                                  else "só imagem", ", de " + ", ".join(r["de"]) if r["de"] else ""))
        im = r["imagem"]
        linhas.append("    cores lisas: " + (", ".join("%s (em %d de %d páginas, %d%% da área)" % (
            p["cor"], len(p["paginas"]), n, round(p["fracao"] * 100)) for p in im["paleta"][:6]) or "nenhuma que volte"))
        for f in r["resumo"].get("fontes") or []:
            linhas.append("    fonte do PDF: %s, %d letras, tamanhos mais comuns %s"
                          % (f["nome"], f["letras"], ", ".join(str(t) for t in f["tamanhos"])))
        linhas.append("    formas: " + ", ".join("%s %d" % kv for kv in im["formas"].items()))
        mo = im["moldura"]
        if mo:
            linhas.append("    moldura: %s, %d px, nas páginas %s" % (mo["cor"], mo["esp"],
                                                                   ", ".join(str(p) for p in mo["paginas"])))
    linhas.append("  forma é estimativa: céu e parede lisos contam como cor lisa; confira forma por forma na folha "
                  "antes de escrever `formas`, e marque [visto], nunca [medido].")
    linhas.append("  cores lisas: diga o papel de cada uma (fundo, texto, acento) olhando a folha.")
    linhas.append("--- a ficha começa na linha abaixo: copie dali pra baixo, preencha e grave ---")
    return linhas


def _post(r):
    """Se a referência é um post só (prints de um post do Instagram, um rótulo por post)."""
    from motor import origens
    de = r["de"] or []
    if len(de) != 1:
        return False
    try:
        return origens.classificar(de[0]) == "instagram_post"
    except Exception:
        return False


def _valores_medidos(refs):
    """{campo: valor com marcador} do que o motor sabe dizer sozinho."""
    v = {}
    pdfs = [r for r in refs if r["medidas_de_texto"]]
    margens = [(r["rotulo"], r["resumo"].get("margem_esquerda")) for r in pdfs]
    margens = [(rot, m) for rot, m in margens if m is not None]
    if margens:
        v["margem"] = "%s %s" % (_faixa([m for _, m in margens], " px"), _marcador([rot for rot, _ in margens]))
    corpo, titulo = _tamanhos(pdfs)
    rotulos_pdf = [r["rotulo"] for r in pdfs]
    if corpo:
        v["corpo"] = "%s %s" % (_faixa(corpo, " px"), _marcador(rotulos_pdf))
    if titulo:
        v["título do miolo"] = "%s %s" % (_faixa(titulo, " px"), _marcador(rotulos_pdf))
    palavras = [referencia._palavras(m) for r in pdfs for m in _miolo(r["medidas"]) if m["textos"]]
    if palavras:
        v["palavras por card"] = "alvo %d, teto %d %s" % (int(round(statistics.median(palavras))), max(palavras),
                                                           _marcador(rotulos_pdf))
    molduras = [(r["rotulo"], r["imagem"]["moldura"]) for r in refs if r["imagem"]["moldura"]]
    if molduras:
        cores = []
        for _, mo in molduras:
            if mo["cor"] not in cores:
                cores.append(mo["cor"])
        v["traço fixo"] = "moldura de %s em %s %s" % (
            _faixa([mo["esp"] for _, mo in molduras], " px"), " ou ".join(cores),
            _marcador(["%s %s" % (rot, " ".join("p%d" % p for p in mo["paginas"])) for rot, mo in molduras]))
    posts = [r for r in refs if _post(r)]
    if posts:
        v["cards por carrossel"] = "%s %s" % (_faixa([len(r["numeros"]) for r in posts]),
                                              _marcador([r["rotulo"] for r in posts]))
    return v


def esqueleto(nome_marca):
    """O bloco medido e, abaixo dele, a ficha a preencher: os campos na ordem, o medido já com o marcador e `?`
    onde só o olho responde. Sem referência guardada, ErroReferencia."""
    refs = _referencias(nome_marca)
    if not refs:
        raise referencia.ErroReferencia("a marca não tem referência guardada: traga com cm referencia trazer "
                                        "<marca> <link, pdf, imagem ou pasta> antes da ficha")
    try:
        nome = marca.ler(nome_marca)["nome"]
    except marca.ErroMarca:
        nome = nome_marca
    medidos = _valores_medidos(refs)
    com_imagem = [r["rotulo"] for r in refs if r["imagem"]["paleta"]]
    linhas = _medido(refs) + [
        "# Estilo de %s" % nome, "", "ficha: %d" % VERSAO,
        "referências: " + ", ".join("%s (%d páginas, %s)" % (r["rotulo"], len(r["numeros"]),
                                                               "com medidas de texto" if r["medidas_de_texto"]
                                                               else "só imagem") for r in refs)]
    for secao in SECOES:
        linhas += ["", "## " + secao]
        for campo in ORDEM[secao]:
            if campo in medidos:
                valor = medidos[campo]
            elif campo == "paleta":
                valor = ", ".join("%s ?" % c for c in NOMES_PALETA) + (" " + _marcador(com_imagem) if com_imagem else "")
            elif campo in FECHADOS:
                valor = "? (%s)" % _DICA[campo]
            elif campo in _FORMATO:
                valor = "? (%s)" % _FORMATO[campo]
            elif campo in OPCIONAIS:
                valor = "? (opcional: apague a linha se a marca não tem)"
            else:
                valor = "?"
            linhas.append("- %s: %s" % (campo, valor))
    return "\n".join(linhas) + "\n"
