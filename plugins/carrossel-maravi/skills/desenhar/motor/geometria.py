"""Contas de enquadramento de foto. `app/card.js` faz a mesma conta (função `janela`)."""

import math

CARD_L = 1080
CARD_A = 1350


def janela_da_foto(larg_img, alt_img, caixa_l, caixa_a, enq):
    """(sx, sy, sl, sa): o retângulo da imagem, em px da imagem, que aparece na caixa.

    A imagem cobre a caixa inteira (como object-fit: cover), vezes `zoom` (zoom abaixo de 1
    vale 1, senão sobraria caixa sem foto); a janela fica centrada no ponto focal
    (`enq.x`, `enq.y`, frações da imagem) e presa às bordas da imagem."""
    zoom = max(float(enq.get("zoom", 1)), 1.0)
    escala = max(caixa_l / float(larg_img), caixa_a / float(alt_img)) * zoom  # px da caixa por px da imagem
    sl = caixa_l / escala
    sa = caixa_a / escala
    sx = _prender(enq.get("x", 0.5) * larg_img - sl / 2, 0, larg_img - sl)
    sy = _prender(enq.get("y", 0.5) * alt_img - sa / 2, 0, alt_img - sa)
    return (sx, sy, sl, sa)


def _prender(v, menor, maior):
    return min(max(v, menor), maior)


def caixa_da_peca(peca):
    """(x, y, l, a, rot) de uma peça; um fundo de foto vale o card inteiro."""
    if "x" not in peca:
        return (0.0, 0.0, float(CARD_L), float(CARD_A), 0.0)
    return (peca["x"], peca["y"], peca["l"], peca["a"], peca.get("rot", 0) or 0)


def img_para_card(ret_frac, larg_img, alt_img, peca):
    """Leva um retângulo em fração da imagem ({x, y, l, a}) pra coordenadas do card.

    `peca` é uma peça foto/recorte ou um fundo de foto (que vale como peça do card inteiro).
    Corta o retângulo na parte da foto que aparece; None se nada dele aparece. Com `rot`,
    devolve a caixa alinhada aos eixos que contém o retângulo girado."""
    px, py, pl, pa, rot = caixa_da_peca(peca)
    sx, sy, sl, sa = janela_da_foto(larg_img, alt_img, pl, pa, peca.get("enq") or {})
    k = pl / sl
    x0 = max(ret_frac["x"] * larg_img, sx)
    y0 = max(ret_frac["y"] * alt_img, sy)
    x1 = min((ret_frac["x"] + ret_frac["l"]) * larg_img, sx + sl)
    y1 = min((ret_frac["y"] + ret_frac["a"]) * alt_img, sy + sa)
    if x1 < x0 or y1 < y0:
        return None
    cx0, cy0 = px + (x0 - sx) * k, py + (y0 - sy) * k
    cx1, cy1 = px + (x1 - sx) * k, py + (y1 - sy) * k
    if not rot:
        return (cx0, cy0, cx1 - cx0, cy1 - cy0)
    return caixa_girada(cx0, cy0, cx1 - cx0, cy1 - cy0, px + pl / 2.0, py + pa / 2.0, rot)


def caixa_girada(x, y, l, a, cx, cy, rot):
    """Caixa alinhada aos eixos de (x, y, l, a) girada `rot` graus (horário) em volta de (cx, cy)."""
    r = math.radians(rot)
    c, s = math.cos(r), math.sin(r)
    xs, ys = [], []
    for qx, qy in ((x, y), (x + l, y), (x, y + a), (x + l, y + a)):
        dx, dy = qx - cx, qy - cy
        xs.append(cx + dx * c - dy * s)
        ys.append(cy + dx * s + dy * c)
    return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
