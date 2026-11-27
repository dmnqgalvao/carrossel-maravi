"""O card com vídeo como MP4 pra postar (1080 x 1350, H.264, yuv420p, 30 fps; AAC quando o vídeo tem `som`).

A montagem é em camadas, de baixo pra cima, na ordem da lista de peças: o que está abaixo do primeiro vídeo
(com o fundo) é uma imagem; cada vídeo entra na caixa dele, enquadrado pelo `enq` e com os ajustes de cor do
`trat` feitos no ffmpeg com as mesmas contas do filtro CSS da tela; a película e o degradê do vídeo, e o que
está por cima dele até o próximo vídeo, entram como PNG transparente. As imagens saem do mesmo desenho do PNG
(`render.Sessao.imagem_com_estilo`, o mesmo truque das camadas do Canva). Vídeo girado ou de cantos redondos
ganha a máscara desenhada pelo Chromium.

Duração: a do corte mais longo; os vídeos mais curtos do card voltam ao começo do corte (loop).
"""

import math
import os
import shutil
import tempfile

from motor import dentro, geometria, gravar_por_troca, video

CARD_L, CARD_A = 1080, 1350
QPS = video.QUADROS_POR_SEGUNDO
TEMPO_MONTAGEM = 900       # s pra montar um card
TEMPO_CORTE = 600          # s pra preparar o corte de um vídeo que volta ao começo
CURVA_FORCA = 0.15         # a mesma da curva de tons do card.js
SATURA = (0.213, 0.715, 0.072)


def _seletor(v):
    return '"%s"' % str(v).replace("\\", "\\\\").replace('"', '\\"')


# ---------------------------------------------------------------- as contas da cor (iguais às do CSS)

def expressao_dos_tons(trat):
    """A expressão do `lutrgb` (val de 0 a 255) que faz brilho, contraste e a curva de realces e sombras, nessa
    ordem e com o corte em 0 e 1 a cada passo, como o filtro CSS. None se não muda nada."""
    b = float(trat.get("brilho", 1) if trat.get("brilho") is not None else 1)
    c = float(trat.get("contraste", 1) if trat.get("contraste") is not None else 1)
    r = float(trat.get("realces") or 0)
    s = float(trat.get("sombras") or 0)
    if b == 1 and c == 1 and not r and not s:
        return None
    passos = ["st(0,val/255)"]
    if b != 1:
        passos.append("st(0,clip(ld(0)*%r,0,1))" % b)
    if c != 1:
        passos.append("st(0,clip((ld(0)-0.5)*%r+0.5,0,1))" % c)
    if r or s:
        passos.append("st(0,clip(ld(0)+%r*if(lt(ld(0),0.5),%r,%r)*abs(sin(2*PI*ld(0))),0,1))"
                      % (CURVA_FORCA, s, r))
    passos.append("ld(0)*255")
    return ";".join(passos)


def matriz_da_saturacao(s):
    """Os nove números do `colorchannelmixer` pro saturate(s) do CSS (a matriz do Filter Effects)."""
    r, g, b = SATURA
    return [r + (1 - r) * s, g - g * s, b - b * s,
            r - r * s, g + (1 - g) * s, b - b * s,
            r - r * s, g - g * s, b + (1 - b) * s]


def filtros_de_cor(trat):
    """Os filtros (lista de texto) da cor e do desfoque do `trat`, em RGB planar."""
    saida = []
    tons = expressao_dos_tons(trat)
    if tons:
        saida.append("lutrgb=r='{0}':g='{0}':b='{0}'".format(tons))
    sat = trat.get("saturacao")
    if sat is not None and sat != 1:
        m = matriz_da_saturacao(float(sat))
        nomes = ("rr", "rg", "rb", "gr", "gg", "gb", "br", "bg", "bb")
        saida.append("colorchannelmixer=" + ":".join("%s=%.6f" % (n, v) for n, v in zip(nomes, m)))
    if trat.get("desfoque"):
        saida.append("gblur=sigma=%r" % float(trat["desfoque"]))
    return saida


# ---------------------------------------------------------------- as camadas desenhadas

def _css_so(card_id, ids, com_fundo):
    """O card só com as peças `ids` (e o fundo, com `com_fundo`); o resto some."""
    card = "section.card[data-id=%s]" % _seletor(card_id)
    css = ["%s > .peca { visibility: hidden !important; }" % card]
    if com_fundo:
        css.append("%s > .peca.fundo { visibility: visible !important; }" % card)
    else:
        css.append("html, body, #cards, %s { background: transparent !important; }" % card)
    for i in ids:
        css.append("%s > .peca[data-id=%s] { visibility: visible !important; }" % (card, _seletor(i)))
    return "\n".join(css)


def _div_do_video(card_id, v):
    card = "section.card[data-id=%s]" % _seletor(card_id)
    return "%s > .peca.fundo" % card if not v["id"] else "%s > .peca[data-id=%s]" % (card, _seletor(v["id"]))


def _css_pelicula(card_id, v):
    """Só a película e o degradê do vídeo (sem a imagem dele)."""
    div = _div_do_video(card_id, v)
    card = "section.card[data-id=%s]" % _seletor(card_id)
    return "\n".join(["html, body, #cards, %s { background: transparent !important; }" % card,
                      "%s > .peca { visibility: hidden !important; }" % card,
                      "%s { visibility: visible !important; }" % div,
                      "%s > img, %s > video { visibility: hidden !important; }" % (div, div)])


def _css_mascara(card_id, v):
    """A forma da caixa do vídeo (com o giro e os cantos redondos), branca, no lugar."""
    div = _div_do_video(card_id, v)
    card = "section.card[data-id=%s]" % _seletor(card_id)
    return "\n".join(["html, body, #cards, %s { background: transparent !important; }" % card,
                      "%s > .peca { visibility: hidden !important; }" % card,
                      "%s { visibility: visible !important; background: #ffffff !important; }" % div,
                      "%s > * { visibility: hidden !important; }" % div])


def _transparente_vazia(im):
    return im.getchannel("A").getextrema()[1] == 0


# ---------------------------------------------------------------- a montagem

def _duracao(v, info):
    ini = video.inicio(v)
    fim = video.fim(v, info["duracao"])
    if fim is None:
        raise video.ErroVideo("não consegui saber quanto dura o vídeo %s" % v["arquivo"])
    if fim <= ini:
        raise video.ErroVideo("o corte do vídeo %s começa depois do fim dele (%.2f s)" % (v["arquivo"], fim))
    return ini, fim - ini


def _cortar(origem, ini, dur, com_som, destino):
    """O pedaço [ini, ini+dur] de um vídeo num arquivo à parte (pra voltar ao começo do corte em loop)."""
    args = ["-y", "-ss", "%.3f" % ini, "-t", "%.3f" % dur, "-i", origem, "-map", "0:v:0"]
    if com_som:
        args += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k"]
    else:
        args += ["-an"]
    args += ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", "-pix_fmt", "yuv420p", destino]
    codigo, texto = video.rodar(args, TEMPO_CORTE)
    if codigo != 0:
        raise video.ErroVideo("não consegui cortar o vídeo %s: %s" % (os.path.basename(origem), _ultima(texto)))


def _ultima(texto):
    linhas = [l for l in (texto or "").strip().splitlines() if l.strip()]
    return linhas[-1] if linhas else "o ffmpeg falhou"


def _cadeia_do_video(n, v, info):
    """Os filtros que levam o vídeo de entrada `n` pra caixa dele: (filtros, x, y) com x, y onde a saída entra no
    card. A imagem escalada como o <img> do card (cobre a caixa, `enq`), recortada na caixa, com a cor do `trat`."""
    W, H = info["l"], info["a"]
    l, a = float(v["l"]), float(v["a"])
    sx, sy, sl, sa = geometria.janela_da_foto(W, H, l, a, v.get("enq") or {})
    k = l / sl
    L, A = max(2, int(round(l))), max(2, int(round(a)))
    larg, alt = max(L, int(round(W * k))), max(A, int(round(H * k)))
    cx, cy = min(int(round(sx * k)), larg - L), min(int(round(sy * k)), alt - A)
    f = ["[%d:v]fps=%d" % (n, QPS), "setsar=1", "scale=%d:%d:flags=bicubic" % (larg, alt),
         "crop=%d:%d:%d:%d" % (L, A, cx, cy), "format=gbrp"]
    f += filtros_de_cor(v.get("trat") or {})
    x, y = float(v["x"]), float(v["y"])
    rot = float(v.get("rot") or 0)
    if rot:
        r = math.radians(rot)
        f += ["format=rgba", "rotate=%r:ow=rotw(%r):oh=roth(%r):c=black@0" % (r, r, r)]
        ow = abs(L * math.cos(r)) + abs(A * math.sin(r))
        oh = abs(L * math.sin(r)) + abs(A * math.cos(r))
        x, y = x + l / 2 - ow / 2, y + a / 2 - oh / 2
    return ",".join(f), int(round(x)), int(round(y))


def montar(sessao, card, destino):
    """Grava o MP4 do card (que tem vídeo) em `destino`. ErroVideo se o ffmpeg falta ou falha."""
    video.precisa_do_ffmpeg()
    pasta = sessao.pasta
    card_id = card["id"]
    pecas = card["pecas"]
    videos = video.videos_do_card(card)
    fundo_e_video = (card.get("fundo") or {}).get("tipo") == "video"
    tmp = tempfile.mkdtemp(prefix=".video-", dir=os.path.dirname(destino))
    try:
        dados = []
        for v in videos:
            caminho = os.path.realpath(os.path.join(pasta, *v["arquivo"].replace("\\", "/").split("/")))
            if not dentro(caminho, os.path.join(pasta, "fotos")) or not os.path.isfile(caminho):
                raise video.ErroVideo("o vídeo %s não está em fotos/ do projeto (ou é um atalho pra fora dele)"
                                      % v["arquivo"])
            info = video.info(caminho)
            ini, dur = _duracao(v, info)
            dados.append({"v": v, "caminho": caminho, "info": info, "ini": ini, "dur": dur,
                          "som": bool(v.get("som")) and info["som"]})
        total = max(d["dur"] for d in dados)

        entradas, grafo, n = [], [], 0

        def imagem(im, nome):
            nonlocal n
            caminho = os.path.join(tmp, nome + ".png")
            im.save(caminho)
            entradas.extend(["-loop", "1", "-framerate", str(QPS), "-t", "%.3f" % total, "-i", caminho])
            n += 1
            return n - 1

        # a camada de baixo: o fundo e as peças até o primeiro vídeo
        if fundo_e_video:
            grafo.append("color=c=black:s=%dx%d:r=%d:d=%.3f,format=gbrp[base]" % (CARD_L, CARD_A, QPS, total))
            depois = 0
        else:
            primeiro = next(i for i, p in enumerate(pecas) if p["tipo"] == "video")
            ids = [p["id"] for p in pecas[:primeiro]]
            base = sessao.imagem_com_estilo(card_id, _css_so(card_id, ids, True), transparente=False)
            grafo.append("[%d:v]format=gbrp[base]" % imagem(base, "base"))
            depois = primeiro
        atual = "base"
        indices_dos_videos = [i for i, p in enumerate(pecas) if p["tipo"] == "video"]
        sons = []
        for k, d in enumerate(dados):
            v = d["v"]
            if d["dur"] < total - 1e-3:
                corte = os.path.join(tmp, "corte-%d.mp4" % k)
                _cortar(d["caminho"], d["ini"], d["dur"], d["som"], corte)
                entradas.extend(["-stream_loop", "-1", "-i", corte])
            else:
                entradas.extend(["-ss", "%.3f" % d["ini"], "-t", "%.3f" % d["dur"], "-i", d["caminho"]])
            nv = n
            n += 1
            if d["som"]:
                sons.append(nv)
            cadeia, x, y = _cadeia_do_video(nv, v, d["info"])
            grafo.append(cadeia + "[v%d]" % k)
            forma = bool(v.get("rot")) or bool(v.get("raio"))
            if forma:
                mascara = sessao.imagem_com_estilo(card_id, _css_mascara(card_id, v))
                nm = imagem(mascara, "mascara-%d" % k)
                grafo.append("color=c=black@0:s=%dx%d:r=%d:d=%.3f,format=rgba[tela%d]" % (CARD_L, CARD_A, QPS,
                                                                                            total, k))
                grafo.append("[tela%d][v%d]overlay=x=%d:y=%d:format=rgb:eof_action=repeat,format=rgba[pos%d]"
                             % (k, k, x, y, k))
                grafo.append("[%d:v]format=rgba,alphaextract[alfa%d]" % (nm, k))
                grafo.append("[pos%d][alfa%d]alphamerge[forma%d]" % (k, k, k))
                grafo.append("[%s][forma%d]overlay=x=0:y=0:format=rgb:eof_action=repeat[c%d]" % (atual, k, k))
            else:
                grafo.append("[%s][v%d]overlay=x=%d:y=%d:format=rgb:eof_action=repeat[c%d]" % (atual, k, x, y, k))
            atual = "c%d" % k
            # a película e o degradê do vídeo, e o que está por cima dele até o próximo vídeo
            trat = v.get("trat") or {}
            if trat.get("escurecer") or trat.get("degrade"):
                pel = sessao.imagem_com_estilo(card_id, _css_pelicula(card_id, v))
                ni = imagem(pel, "pelicula-%d" % k)
                grafo.append("[%s][%d:v]overlay=format=rgb[p%d]" % (atual, ni, k))
                atual = "p%d" % k
            if v["id"]:
                depois = next(i for i, p in enumerate(pecas) if p is v) + 1
            seguinte = next((i for i in indices_dos_videos if i >= depois), len(pecas))
            ids = [p["id"] for p in pecas[depois:seguinte]]
            if ids:
                cima = sessao.imagem_com_estilo(card_id, _css_so(card_id, ids, False))
                if not _transparente_vazia(cima):
                    ni = imagem(cima, "cima-%d" % k)
                    grafo.append("[%s][%d:v]overlay=format=rgb[s%d]" % (atual, ni, k))
                    atual = "s%d" % k
        grafo.append("[%s]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[saida]" % atual)
        args = ["-y"] + entradas + ["-filter_complex", ";".join(grafo), "-map", "[saida]"]
        if len(sons) == 1:
            args += ["-map", "%d:a:0" % sons[0]]
        elif sons:
            args[args.index("-filter_complex") + 1] += ";" + "".join("[%d:a:0]" % s for s in sons) + \
                "amix=inputs=%d:duration=longest[som]" % len(sons)
            args += ["-map", "[som]"]
        args += ["-t", "%.3f" % total, "-r", str(QPS), "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                 "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                 "-color_range", "tv", "-movflags", "+faststart"]
        args += ["-c:a", "aac", "-b:a", "192k"] if sons else ["-an"]
        saida = os.path.join(tmp, "saida.mp4")
        codigo, texto = video.rodar(args + [saida], TEMPO_MONTAGEM)
        if codigo != 0 or not os.path.isfile(saida):
            raise video.ErroVideo("não consegui montar o vídeo do card: %s" % _ultima(texto))
        try:
            gravar_por_troca(destino, lambda t: shutil.copyfile(saida, t))
        except OSError as e:
            raise video.ErroVideo("não consegui gravar %s (%s)" % (destino, e.strerror or e))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return destino
