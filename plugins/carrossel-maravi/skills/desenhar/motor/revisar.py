"""Revisão de diretora de arte (`cm revisar`): depois de compor e antes de mostrar.

Grava `previa/revisao.jpg`, uma folha grande com os cards numerados lado a lado, na ordem em que se passa o
carrossel, e a capa no tamanho do feed (1/6), e devolve os números que ajudam a julgar:

- a escala de cada card (a maior letra ÷ a menor; a assinatura não conta);
- quanto do card é texto (a área das caixas de texto medidas, juntas);
- cards vizinhos com o mesmo arranjo de peças;
- onde a ideia visual aparece (as peças com `"ideia": true` na capa, no miolo e no fecho);
- se o título da capa ainda se lê a 1/6 do tamanho (a letra do título a 1/6 tem de ter 12 px ou mais).

Quem julga é você, com o checklist de `base/direcao-de-arte.md`. O que a revisão achou e mudou vai pro projeto
(`revisao`, com `cm revisar --achou … --mudou …`).
"""

import os

from PIL import Image, ImageDraw

from motor import conferir, gravar_por_troca, previa, projeto
from motor.render import ErroRender, Sessao, pasta_de_saida

CARD_L, CARD_A = 1080, 1350
MINI_L = 432                 # px de cada card na folha (40%)
POR_LINHA = 7
MARGEM = 24
ROTULO_A = 44
FEED = 6                     # a capa no feed: 1/6 do tamanho
LETRA_NO_FEED = 12           # px: a 1/6, a letra do título lê daqui pra cima
ESCALA_CHAPADA = 1.5         # maior ÷ menor abaixo disto: sem salto de tamanho
TEXTO_DEMAIS = 0.35          # mais que isto do card coberto de texto
GRADE = 10                   # px da grade que soma a área do texto
FUNDO = (27, 27, 27)
AMARELO = (255, 212, 0)
CINZA = (150, 150, 150)


def _tam(p):
    return (p["texto"] if p["tipo"] == "tarja" else p)["tam"]


def _papel(p):
    return (p["texto"] if p["tipo"] == "tarja" else p).get("papel")


def _textos(card):
    return [p for p in card["pecas"] if p["tipo"] in ("texto", "tarja") and _papel(p) != "assinatura"]


def _area_de_texto(caixas):
    """Fração do card coberta pelas caixas (somadas numa grade, sem contar duas vezes o que se cruza)."""
    import numpy as np
    grade = np.zeros((CARD_A // GRADE, CARD_L // GRADE), bool)
    for x, y, l, a in caixas:
        x0, y0 = max(0, int(x // GRADE)), max(0, int(y // GRADE))
        x1, y1 = min(grade.shape[1], int((x + l) // GRADE) + 1), min(grade.shape[0], int((y + a) // GRADE) + 1)
        if x1 > x0 and y1 > y0:
            grade[y0:y1, x0:x1] = True
    return float(grade.mean())


def numeros(dados, medidas):
    """Os números da revisão, sem desenhar nada (pura): {cards, capa, ideia, repetidos, alertas}."""
    med = {(m["card"], m["peca"]): m for m in medidas}
    cards = dados["cards"]
    saida = []
    for i, card in enumerate(cards):
        textos = _textos(card)
        tams = [_tam(p) for p in textos]
        caixas = [(m["x"], m["y"], m["l"], m["a"]) for p in textos for m in [med.get((card["id"], p["id"]))] if m]
        saida.append({"n": i + 1, "card": card["id"], "papel": card["papel"],
                      # um tamanho só (ou nenhum texto): não há o que comparar
                      "escala": round(max(tams) / float(min(tams)), 2) if len(set(tams)) > 1 else None,
                      "maior": max(tams) if tams else None, "menor": min(tams) if tams else None,
                      "texto": round(_area_de_texto(caixas), 3),
                      "ideia": card.get("fundo", {}).get("ideia") is True or any(p.get("ideia") is True for p in card["pecas"])})
    repetidos = []
    for i in range(1, len(cards)):
        if conferir._assinatura_layout(cards[i]) == conferir._assinatura_layout(cards[i - 1]) \
                and cards[i].get("tipo") != "lista":
            repetidos.append([i, i + 1])
    capa = next((c for c in saida if c["papel"] == "capa"), saida[0] if saida else None)
    capa_info = None
    if capa:
        titulo = capa["maior"]
        capa_info = {"card": capa["card"], "titulo": titulo,
                     "no_feed": round(titulo / float(FEED), 1) if titulo else None,
                     "le": bool(titulo and titulo / float(FEED) >= LETRA_NO_FEED)}
    miolo = [c for c in saida if c["papel"] == "meio"]
    if (dados.get("sem_ideia") or "").strip():
        ideia = {"sem_ideia": dados["sem_ideia"]}
    else:
        ideia = {"ideia": dados.get("ideia") or "", "capa": any(c["ideia"] for c in saida if c["papel"] == "capa"),
                 "miolo": sum(1 for c in miolo if c["ideia"]), "de_miolo": len(miolo),
                 "fecho": any(c["ideia"] for c in saida if c["papel"] == "fecho")}
    return {"cards": saida, "capa": capa_info, "ideia": ideia, "repetidos": repetidos,
            "alertas": _alertas(saida, capa_info, ideia, repetidos)}


def _alertas(cards, capa, ideia, repetidos):
    """As frases do que chama atenção nos números (não são regra: são pra olhar)."""
    a = []
    if capa and not capa["le"]:
        a.append("a capa no feed: o título vira %s px a 1/6, pequeno pra ler num segundo" % capa["no_feed"])
    if capa:
        c = next(x for x in cards if x["card"] == capa["card"])
        if c["maior"] is not None and (c["escala"] or 1) < 2:   # um tamanho só conta como escala 1
            a.append("a capa sem salto de escala (%.1f×): uma palavra ou número carrega a capa, de 2 a 4 vezes o resto"
                     % (c["escala"] or 1))
    chapados = [c["n"] for c in cards if c["papel"] == "meio" and c["maior"] is not None
                and (c["escala"] or 1) < ESCALA_CHAPADA]
    if len(chapados) >= 2:
        a.append("cards %s com a letra quase do mesmo tamanho (escala abaixo de %.1f×)" % (_lista(chapados), ESCALA_CHAPADA))
    cheios = [c["n"] for c in cards if c["texto"] > TEXTO_DEMAIS]
    if cheios:
        a.append("cards %s com mais de %d%% de texto" % (_lista(cheios), int(TEXTO_DEMAIS * 100)))
    for i, j in repetidos:
        a.append("cards %d e %d com o mesmo arranjo, um atrás do outro" % (i, j))
    if "sem_ideia" not in ideia and ideia.get("ideia"):
        if not ideia["capa"]:
            a.append("a ideia visual não está marcada na capa")
        if ideia["de_miolo"] and not ideia["miolo"]:
            a.append("a ideia visual não volta em nenhum card do miolo")
        if not ideia["fecho"]:
            a.append("a ideia visual não volta no fecho")
        if ideia["de_miolo"] >= 2 and ideia["miolo"] == ideia["de_miolo"]:
            a.append("a ideia está em todos os cards do miolo: repetida em todos, vira enfeite")
    return a


def _lista(ns):
    ns = [str(n) for n in ns]
    return ns[0] if len(ns) == 1 else ", ".join(ns[:-1]) + " e " + ns[-1]


def _folha(pngs, rotulos, capa_png):
    """Os cards lado a lado (linhas de 7), numerados, e a capa a 1/6 no canto, como aparece no feed."""
    minis = []
    for caminho in pngs:
        with Image.open(caminho) as im:
            minis.append(im.convert("RGB").resize((MINI_L, round(MINI_L * CARD_A / CARD_L)), Image.LANCZOS))
    mini_a = minis[0].height
    colunas = min(POR_LINHA, len(minis))
    linhas = (len(minis) + POR_LINHA - 1) // POR_LINHA
    feed_l, feed_a = CARD_L // FEED, CARD_A // FEED
    largura = MARGEM + colunas * (MINI_L + MARGEM) + feed_l + 3 * MARGEM
    altura = max(MARGEM + linhas * (ROTULO_A + mini_a + MARGEM), MARGEM + ROTULO_A + feed_a + 2 * ROTULO_A)
    folha = Image.new("RGB", (largura, altura), FUNDO)
    d = ImageDraw.Draw(folha)
    fonte = previa._fonte()
    for i, (mini, rotulo) in enumerate(zip(minis, rotulos)):
        x = MARGEM + (i % POR_LINHA) * (MINI_L + MARGEM)
        y = MARGEM + (i // POR_LINHA) * (ROTULO_A + mini_a + MARGEM)
        d.text((x, y + ROTULO_A // 2), rotulo, font=fonte, fill=AMARELO, anchor="lm")
        folha.paste(mini, (x, y + ROTULO_A))
    if capa_png:
        x = MARGEM + colunas * (MINI_L + MARGEM) + 2 * MARGEM
        d.text((x, MARGEM + ROTULO_A // 2), "capa no feed (1/6)", font=fonte, fill=CINZA, anchor="lm")
        with Image.open(capa_png) as im:
            folha.paste(im.convert("RGB").resize((feed_l, feed_a), Image.LANCZOS), (x, MARGEM + ROTULO_A))
    return folha


def rodar(pasta_prj):
    """Desenha a folha da revisão em previa/revisao.jpg e devolve {folha, numeros}."""
    import shutil
    import tempfile
    pasta = os.path.abspath(pasta_prj)
    dados = projeto.ler(pasta)
    if not dados["cards"]:
        raise ErroRender("o projeto não tem nenhum card, então não há o que revisar.")
    destino = pasta_de_saida(pasta, "previa")
    tmp = tempfile.mkdtemp(prefix="cm-revisao-")
    try:
        with Sessao(pasta) as s:
            medidas = s.medir()
            pngs = s.png(tmp, escala=MINI_L / float(CARD_L))
            capa_id = next((c["id"] for c in dados["cards"] if c["papel"] == "capa"), dados["cards"][0]["id"])
            capa_png = s.png(os.path.join(tmp, "feed"), escala=1.0 / FEED, cards=[capa_id])[0]
        r = numeros(dados, medidas)
        rotulos = ["%d · %s" % (c["n"], c["papel"]) for c in r["cards"]]
        folha = _folha(pngs, rotulos, capa_png)
        os.makedirs(destino, exist_ok=True)
        caminho = os.path.join(destino, "revisao.jpg")
        gravar_por_troca(caminho, lambda t: folha.save(t, "JPEG", quality=previa.QUALIDADE))
    except OSError as e:
        raise ErroRender("não consegui gravar a revisão em %s (%s)" % (destino, e.strerror or e))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"folha": "previa/revisao.jpg", "numeros": r}


def formatar(pasta, r):
    """O que o `cm revisar` imprime: o caminho da folha, uma linha por card e os alertas."""
    n = r["numeros"]
    linhas = [os.path.normpath(os.path.join(os.path.abspath(pasta), r["folha"]))]
    for c in n["cards"]:
        escala = "escala %.1f× (%s/%s)" % (c["escala"], c["maior"], c["menor"]) if c["escala"] else \
            "um tamanho de letra (%s)" % c["maior"] if c["maior"] else "sem texto"
        linhas.append("card %d (%s): %s, texto %d%% do card%s" % (c["n"], c["papel"], escala, round(c["texto"] * 100),
                                                                  ", ideia" if c["ideia"] else ""))
    if n["capa"] and n["capa"]["titulo"]:
        linhas.append("capa no feed: o título tem %s px a 1/6 (%s)" % (n["capa"]["no_feed"],
                                                                      "lê" if n["capa"]["le"] else "não lê"))
    i = n["ideia"]
    if "sem_ideia" in i:
        linhas.append("sem ideia visual: %s" % i["sem_ideia"])
    elif not i["ideia"]:
        linhas.append("sem ideia visual gravada")
    else:
        linhas.append("ideia (%s): capa %s, miolo %d de %d, fecho %s" % (
            i["ideia"] or "?", "sim" if i["capa"] else "não", i["miolo"], i["de_miolo"], "sim" if i["fecho"] else "não"))
    for a in n["alertas"]:
        linhas.append("olhe: " + a)
    linhas.append("agora: abra a folha, responda ao checklist de base/direcao-de-arte.md e refaça o card mais fraco")
    return "\n".join(linhas)
