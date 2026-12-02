"""Gostei / não gostei: o gosto da pessoa, guardado card a card pra puxar (ou evitar) nos próximos carrosséis.

Fica na gaveta particular, <dados>/gosto/<marca>/, fora do projeto e fora do plugin: cada marcação é um JSON (o card
inteiro, a marca, o conceito, a ideia, o voto, a nota e a data) e o PNG do card com 540 px de largura. Marcar de
novo o mesmo card do mesmo projeto troca a marcação. Nada daqui sai do computador."""

import copy
import datetime
import hashlib
import json
import os
import shutil
import tempfile

from PIL import Image, ImageDraw

from motor import dados_dir, dentro, gravar_por_troca, ler_bytes, projeto
from motor.projeto import ErroProjeto

VOTOS = ("gostei", "nao")
NOMES_VOTO = {"gostei": "gostei", "nao": "não gostei"}
TAMANHO_NOTA = 300
POR_FOLHA = 24          # marcações de cada voto numa folha do `ver` (as mais novas; o resto vai pras páginas seguintes)
SEM_MARCA = "sem marca"
FOLHA = "folha.jpg"

MINI_L = 270
COLUNAS = 5
MARGEM = 12
TITULO_TAM = 30
NOTA_TAM = 16
NOTA_LINHAS = 3
QUALIDADE = 88


class ErroGosto(ErroProjeto):
    pass


def pasta():
    """A gaveta do gosto: <dados>/gosto/ (não cria nada)."""
    return os.path.join(dados_dir(), "gosto")


def _conferir_gaveta():
    caminho = pasta()
    if os.path.islink(caminho) or (os.path.lexists(caminho) and not dentro(caminho, dados_dir())):
        raise ErroGosto("a pasta gosto/ da sua gaveta é um atalho pra outro lugar. Apague esse atalho e rode de novo: "
                        "o plugin só lê e grava dentro da gaveta (%s)." % caminho)


def _slug_da_marca(nome):
    return projeto.slug(nome or SEM_MARCA) or projeto.slug(SEM_MARCA)


def _pasta_da_marca(slug, criar=False):
    _conferir_gaveta()
    caminho = os.path.join(pasta(), slug)
    if os.path.islink(caminho) or (os.path.lexists(caminho) and not dentro(caminho, pasta())):
        raise ErroGosto("a pasta gosto/%s/ da sua gaveta é um atalho pra outro lugar: apague e rode de novo" % slug)
    if criar:
        os.makedirs(caminho, exist_ok=True)
    return caminho


def _id_do_projeto(pasta_prj):
    real = os.path.normcase(os.path.realpath(pasta_prj))
    return hashlib.sha256(real.encode("utf-8")).hexdigest()[:12]


def _chave(pasta_prj, card_id):
    return "%s-%s" % (_id_do_projeto(pasta_prj), card_id)


def _sem_volateis(card):
    """O card sem o que muda sozinho: o id (o `compor` recicla) e a altura medida dos textos e das tarjas
    automáticas (o `cm medir` e a tela regravam)."""
    c = copy.deepcopy(card)
    c.pop("id", None)
    for p in c.get("pecas") or []:
        if p.get("tipo") == "texto" or (p.get("tipo") == "tarja" and not p.get("l")):
            p.pop("a", None)
    return c


def hash_do_card(card):
    """O carimbo do conteúdo do card (JSON canônico, sem os campos voláteis): a marcação só aparece na tela no card
    que ainda é o mesmo que ela marcou."""
    texto = json.dumps(_sem_volateis(card), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def _achar_card(dados, card):
    """(posição a partir de 1, card) pelo id (`c3`) ou pela posição (`3`, como ela diz no chat)."""
    for i, c in enumerate(dados["cards"], 1):
        if c["id"] == card:
            return i, c
    # isascii: "²" e "١" são dígitos pro Python, mas não números que ela digitou
    if isinstance(card, str) and card.isascii() and card.isdigit() and 1 <= int(card) <= len(dados["cards"]):
        return int(card), dados["cards"][int(card) - 1]
    raise ErroGosto("o projeto não tem o card %s (são %d cards: diga o número ou o id, como c3)"
                    % (card, len(dados["cards"])))


def _nota(nota):
    if nota is None:
        return ""
    if not isinstance(nota, str):
        raise ErroGosto("a nota do gosto precisa ser texto")
    return " ".join(nota.split())[:TAMANHO_NOTA]


def _registros(slug=None):
    """[(pasta da marca, nome do arquivo, registro)] das marcações guardadas (de uma marca, ou de todas)."""
    _conferir_gaveta()
    if not os.path.isdir(pasta()):
        return []
    slugs = [slug] if slug else sorted(n for n in os.listdir(pasta()) if os.path.isdir(os.path.join(pasta(), n))
                                       and not os.path.islink(os.path.join(pasta(), n)))
    saida = []
    for s in slugs:
        base = _pasta_da_marca(s)
        if not os.path.isdir(base):
            continue
        for nome in sorted(os.listdir(base)):
            caminho = os.path.join(base, nome)
            if not nome.endswith(".json") or nome.startswith(".") or os.path.islink(caminho) \
                    or not os.path.isfile(caminho):
                continue
            try:
                r = json.loads(ler_bytes(caminho)[0].decode("utf-8"))
            except (OSError, ValueError):
                continue   # uma marcação quebrada não derruba as outras
            if isinstance(r, dict) and r.get("voto") in VOTOS:
                saida.append((base, nome, r))
    return saida


def _apagar(base, chave):
    for ext in (".json", ".png"):
        caminho = os.path.join(base, chave + ext)
        if os.path.isfile(caminho) and not os.path.islink(caminho):
            os.remove(caminho)


def _gravar_json(caminho, obj):
    texto = json.dumps(obj, ensure_ascii=False, indent=2) + "\n"

    def escrever(tmp):
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(texto)
    gravar_por_troca(caminho, escrever)


def marcar(pasta_prj, card, voto, nota="", imagem=True):
    """Marca o card (id ou posição) com `gostei` ou `nao` e a nota; troca a marcação anterior dele. Com `imagem`,
    desenha o PNG na hora (abre o navegador invisível). Devolve o registro."""
    if voto not in VOTOS:
        raise ErroGosto('o voto é "gostei" ou "nao" (veio %r)' % (voto,))
    nota = _nota(nota)
    dados = projeto.ler(pasta_prj)
    posicao, c = _achar_card(dados, card)
    nome_marca = (dados["marca"] or {}).get("nome") or SEM_MARCA
    slug = _slug_da_marca(nome_marca)
    chave = _chave(pasta_prj, c["id"])
    base = _pasta_da_marca(slug, criar=True)
    anterior = None
    for b, nome, r in _registros():
        if nome == chave + ".json":
            if b == base:
                anterior = r
            else:
                _apagar(b, chave)   # a marca do projeto mudou: a marcação muda de gaveta junto
    registro = {
        "versao": 1, "marca": nome_marca, "projeto": dados["nome"], "projeto_id": _id_do_projeto(pasta_prj),
        "card": c["id"], "posicao": posicao, "papel": c["papel"], "voto": voto, "nota": nota,
        "data": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "conceito": dados.get("conceito", ""), "ideia": dados.get("ideia", ""),
        "card_json": copy.deepcopy(c), "hash_card": hash_do_card(c), "imagem": chave + ".png",
    }
    png = os.path.join(base, chave + ".png")
    if anterior is None or anterior.get("card_json") != registro["card_json"]:
        if os.path.isfile(png) and not os.path.islink(png):
            os.remove(png)   # o card mudou desde a última marcação: a imagem antiga não vale
    _gravar_json(os.path.join(base, chave + ".json"), registro)
    if imagem:
        desenhar(pasta_prj, c["id"])
    return registro


def _do_card(pasta_prj, card_id):
    chave = _chave(pasta_prj, card_id)
    for base, nome, r in _registros():
        if nome == chave + ".json":
            return base, chave, r
    return None


def desenhar(pasta_prj, card):
    """Desenha (de novo) o PNG de 540 px da marcação do card, a partir do card guardado nela. Sem marcação, não faz
    nada e devolve None; devolve o caminho do PNG."""
    from motor.render import Sessao
    dados = projeto.ler(pasta_prj)
    try:
        card_id = _achar_card(dados, card)[1]["id"]
    except ErroGosto:
        card_id = card   # o card pode ter saído do projeto depois de marcado: vale o guardado
    achado = _do_card(pasta_prj, card_id)
    if achado is None:
        return None
    base, chave, r = achado
    tmp = tempfile.mkdtemp(prefix="cm-gosto-")
    try:
        with Sessao(pasta_prj, cards=[r["card_json"]]) as s:
            gerado = s.png(tmp, escala=0.5)[0]
        destino = os.path.join(base, chave + ".png")
        gravar_por_troca(destino, lambda t: shutil.copyfile(gerado, t))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # desmarcaram enquanto desenhava? Vale o arquivo sumir, não uma leitura que falhou no meio de uma troca
    if not os.path.lexists(os.path.join(base, chave + ".json")) and os.path.isfile(destino):
        os.remove(destino)
        return None
    return destino


def desmarcar(pasta_prj, card):
    """Tira a marcação do card (id ou posição); devolve se havia uma."""
    dados = projeto.ler(pasta_prj)
    try:
        card_id = _achar_card(dados, card)[1]["id"]
    except ErroGosto:
        card_id = card
    achado = _do_card(pasta_prj, card_id)
    if achado is None:
        return False
    _apagar(achado[0], achado[1])
    return True


def do_projeto(pasta_prj, dados=None):
    """{id do card: {"voto", "nota"}} das marcações deste projeto que valem pro card que está lá agora (mesmo id e
    mesmo conteúdo): é o que a tela mostra. A marcação de um card que mudou continua na gaveta, só não aparece."""
    meu = _id_do_projeto(pasta_prj)
    dados = dados if dados is not None else projeto.ler(pasta_prj)
    atuais = {c["id"]: hash_do_card(c) for c in dados["cards"]}
    saida = {}
    for _, _, r in _registros():
        if r.get("projeto_id") != meu or not isinstance(r.get("card"), str) or r["card"] not in atuais:
            continue
        marcado = r.get("hash_card") or (hash_do_card(r["card_json"]) if isinstance(r.get("card_json"), dict) else None)
        if marcado == atuais[r["card"]]:
            saida[r["card"]] = {"voto": r["voto"], "nota": r.get("nota", "")}
    return saida


def carimbo():
    """Muda quando alguma marcação entra, muda ou sai (a data das pastas da gaveta): a vigia da tela olha isto a
    cada segundo, sem ler as marcações."""
    _conferir_gaveta()
    if not os.path.isdir(pasta()):
        return ""
    partes = [str(os.stat(pasta()).st_mtime_ns)]
    for n in sorted(os.listdir(pasta())):
        c = os.path.join(pasta(), n)
        if os.path.isdir(c) and not os.path.islink(c):
            partes.append("%s:%d" % (n, os.stat(c).st_mtime_ns))
    return hashlib.sha256("|".join(partes).encode("utf-8")).hexdigest()[:16]


def _slug_pedido(marca):
    if marca is None:
        return None
    slug = _slug_da_marca(marca)
    return slug


def listar(marca=None):
    """As marcações (de uma marca, ou de todas), da mais nova pra mais velha, sem o card inteiro."""
    saida = []
    for base, nome, r in _registros(_slug_pedido(marca)):
        item = {k: v for k, v in r.items() if k != "card_json"}
        png = os.path.join(base, r.get("imagem") or "")
        item["imagem"] = png if r.get("imagem") and os.path.isfile(png) else None
        saida.append(item)
    return sorted(saida, key=lambda r: r.get("data") or "", reverse=True)


def descrever(lista):
    if not lista:
        return "nada marcado ainda"
    return "\n".join("%s · %s · card %s · %s%s" % (r["marca"], r["projeto"], r.get("posicao", "?"),
                                                   NOMES_VOTO[r["voto"]], ": " + r["nota"] if r.get("nota") else "")
                     for r in lista)


# ---------------------------------------------------------------- a folha

def _secao(desenho, folha, y, titulo, itens, fontes, de_uma_marca):
    from motor.caminhos import _quebrar
    from motor.previa import AMARELO
    titulo_f, nota_f = fontes
    desenho.text((MARGEM, y), titulo if "," in titulo else "%s (%d)" % (titulo, len(itens)), font=titulo_f,
                 fill=AMARELO)
    y += TITULO_TAM + 14
    mini_a = round(MINI_L * 1350 / 1080)
    celula_a = mini_a + 8 + (1 + NOTA_LINHAS) * (NOTA_TAM + 4)
    for i, r in enumerate(itens):
        x = MARGEM + (i % COLUNAS) * (MINI_L + MARGEM)
        topo = y + (i // COLUNAS) * (celula_a + MARGEM)
        if r["imagem"]:
            with Image.open(r["imagem"]) as im:
                folha.paste(im.convert("RGB").resize((MINI_L, mini_a), Image.LANCZOS), (x, topo))
        else:
            desenho.rectangle((x, topo, x + MINI_L - 1, topo + mini_a - 1), fill="#3a3a3a")
            desenho.text((x + 12, topo + 12), "sem imagem", font=nota_f, fill="#bbbbbb")
        ly = topo + mini_a + 8
        origem = r["projeto"] if de_uma_marca else r["marca"]   # numa marca só, o que distingue é o projeto
        desenho.text((x, ly), _quebrar("%s · card %s" % (origem, r.get("posicao", "?")), nota_f, MINI_L, 1)[0],
                     font=nota_f, fill="#9a9a9a")
        for linha in _quebrar(r.get("nota") or "", nota_f, MINI_L, NOTA_LINHAS):
            ly += NOTA_TAM + 4
            desenho.text((x, ly), linha, font=nota_f, fill="#eeeeee")
    linhas = (len(itens) + COLUNAS - 1) // COLUNAS
    return y + linhas * (celula_a + MARGEM) + 10


def ver(marca=None, pagina=1):
    """A folha de contato do gosto: os gostei e, embaixo, os não gostei, com a nota de cada um, de uma marca ou de
    todas (aí cada card diz a marca). Cada folha leva as POR_FOLHA mais novas de cada voto; `pagina` 2 em diante,
    as seguintes. Devolve {"folha": caminho do JPG, "fora": {voto: quantas ficaram pras páginas seguintes},
    "paginas"}, ou None se não há nada marcado (ou a página passou do fim)."""
    from motor.caminhos import _fonte
    from motor.previa import FUNDO
    if not isinstance(pagina, int) or pagina < 1:
        raise ErroGosto("a página começa em 1")
    lista = listar(marca)
    por_voto = {v: [r for r in lista if r["voto"] == v] for v in VOTOS}
    paginas = max([(len(i) + POR_FOLHA - 1) // POR_FOLHA for i in por_voto.values()] + [0])
    if pagina > paginas:
        return None
    ini, fim = (pagina - 1) * POR_FOLHA, pagina * POR_FOLHA
    grupos = [(NOMES_VOTO[v], por_voto[v][ini:fim], len(por_voto[v])) for v in VOTOS]
    grupos = [(t, itens, total) for t, itens, total in grupos if itens]
    mini_a = round(MINI_L * 1350 / 1080)
    celula_a = mini_a + 8 + (1 + NOTA_LINHAS) * (NOTA_TAM + 4)
    altura = MARGEM + sum(TITULO_TAM + 14 + ((len(i) + COLUNAS - 1) // COLUNAS) * (celula_a + MARGEM) + 10
                          for _, i, _ in grupos) + MARGEM
    largura = COLUNAS * (MINI_L + MARGEM) + MARGEM
    folha = Image.new("RGB", (largura, altura), FUNDO)
    desenho = ImageDraw.Draw(folha)
    fontes = (_fonte(TITULO_TAM, True), _fonte(NOTA_TAM, False))
    y = MARGEM
    for titulo, itens, total in grupos:
        rotulo = titulo if total <= POR_FOLHA else "%s, %d a %d de %d" % (titulo, ini + 1, ini + len(itens), total)
        y = _secao(desenho, folha, y, rotulo, itens, fontes, marca is not None)
    nome = FOLHA if pagina == 1 else "folha-%d.jpg" % pagina
    destino = os.path.join(_pasta_da_marca(_slug_pedido(marca), criar=True), nome) if marca \
        else os.path.join(pasta(), nome)
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    gravar_por_troca(destino, lambda t: folha.save(t, "JPEG", quality=QUALIDADE))
    return {"folha": destino, "fora": {v: max(0, len(por_voto[v]) - fim) for v in VOTOS}, "paginas": paginas}
