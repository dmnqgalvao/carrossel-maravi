"""Desenha os cards no Chromium invisível: mede o texto e tira os PNGs.

Quem desenha é `app/card.js`; aqui só se abre a página, entrega o projeto e lê o resultado.
"""

import io
import math
import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from motor import dentro, fontes, gravar_por_troca, marca, projeto, sistema
from motor.fontes import ErroFonte

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINA = os.path.join(SKILL, "app", "render.html")
PAGINA_PDF = os.path.join(SKILL, "app", "pdf.html")
INSTALADOR = os.path.join(SKILL, "instalar.py")


def rodar_instalador():
    """A linha de comando que roda o instalador neste sistema (`python3 …` ou, no Windows, `py -3 …`)."""
    return '%s "%s"' % (sistema.comando_python(), sistema.caminho_pra_comando(INSTALADOR))

CARD_L = 1080
CARD_A = 1350
SOMBRA_FOLGA = 200  # px em volta do texto que a mancha da sombra (desfoque de 60 px) pode ocupar
# tirar a imagem de um card: com a máquina carregada o padrão do Playwright (30 s) não basta
TEMPO_CAPTURA_MS = 120000
TENTATIVAS_CAPTURA = 2
# todo o resto que o navegador faz (abrir a página, desenhar, montar e imprimir o PDF): o padrão de 30 s estoura
# com o computador ocupado (vários programas pesados abertos), e o PDF pro Canva falhava no meio
TEMPO_PADRAO_MS = 180000
LENTO_PDF = "o computador está lento: não consegui montar o PDF a tempo; feche programas pesados e tente de novo"
LENTO = "o computador está lento: não consegui desenhar o card %d a tempo; tente de novo"
_PNG_NUMERADO = re.compile(r"^\d{2,}\.png$")
_EXPORTADO_NUMERADO = re.compile(r"^\d{2,}\.(png|mp4)$")
_EMBUTIDO = ("data:", "blob:")


_FONTES_QUE_NAO_CARREGARAM = """(familias) => {
  const c = document.createElement('canvas').getContext('2d');
  const t = 'mmmmmmmmmmlli1WQ@#&ÀçÕ';
  return familias.filter((f) => ['monospace', 'serif'].every((generica) => {
    c.font = '72px ' + generica;
    const antes = c.measureText(t).width;
    c.font = '72px "' + f.replace(/"/g, '') + '", ' + generica;
    return c.measureText(t).width === antes;
  }));
}"""


_ESTILO_DA_CAMADA = """(css) => {
  let s = document.getElementById('cm-camada');
  if (!s) { s = document.createElement('style'); s.id = 'cm-camada'; document.head.appendChild(s); }
  s.textContent = css;
}"""


def _seletor(valor):
    return '"%s"' % str(valor).replace("\\", "\\\\").replace('"', '\\"')


class ErroRender(Exception):
    """O navegador invisível não abriu ou não conseguiu desenhar."""


class ErroFonteFaltando(ErroFonte):
    """A marca usa uma fonte que não tem arquivo em lugar nenhum."""


def arquivo_do_recorte(arquivo):
    """fotos/x.jpg -> fotos/.analise/x.jpg.recorte.png (a mesma conta do card.js)."""
    c = arquivo.replace("\\", "/")
    pasta, _, nome = c.rpartition("/")
    return (pasta + "/" if pasta else "") + ".analise/" + nome + ".recorte.png"


def _garantir_recortes(pasta, dados):
    """Cria o PNG de cada peça recorte que ainda não tem um (a análise de foto só é carregada se faltar)."""
    feitos = set()
    for i, card in enumerate(dados["cards"], 1):
        for p in card["pecas"]:
            if p["tipo"] != "recorte" or p["arquivo"] in feitos:
                continue
            if os.path.isfile(os.path.join(pasta, arquivo_do_recorte(p["arquivo"]))):
                continue
            from motor import foto
            try:
                rel = foto.recorte(pasta, p["arquivo"])
            except foto.ErroFoto as e:
                raise ErroRender(str(e))
            if rel is None:
                raise ErroRender("a foto %s não tem pessoa pra recortar: tire a peça recorte do card %d"
                                 % (p["arquivo"], i))
            if not os.path.isfile(os.path.join(pasta, arquivo_do_recorte(p["arquivo"]))):
                raise ErroRender("a foto %s da peça recorte do card %d precisa estar em fotos/"
                                 % (p["arquivo"], i))
            feitos.add(p["arquivo"])


def _garantir_quadros(pasta, dados):
    """Tira o quadro parado de cada vídeo dos cards que ainda não tem (é a imagem que o card mostra parado)."""
    from motor import video
    for i, card in enumerate(dados["cards"], 1):
        for v in video.videos_do_card(card):
            try:
                video.garantir_quadro(pasta, v["arquivo"], video.segundo_do_quadro(v))
            except video.ErroVideo as e:
                raise ErroRender("card %d: %s" % (i, e))


def pasta_de_saida(pasta_prj, nome):
    """<projeto>/<nome>, desde que seja uma pasta de verdade dentro do projeto.

    Atalho é recusado mesmo apontando pra dentro: `previa -> fotos` faria a limpeza apagar as fotos de origem."""
    caminho = os.path.join(os.path.abspath(pasta_prj), nome)
    if os.path.islink(caminho) or not dentro(caminho, pasta_prj):
        raise ErroRender("a pasta %s/ do projeto aponta pra fora dele (é um atalho). Apague esse atalho e "
                         "rode de novo: o plugin só grava dentro da pasta do projeto." % nome)
    return caminho


def caminho_do_file(url):
    """Caminho local de uma URL file:, ou None se ela aponta pra outra máquina (//host/...)."""
    partes = urlsplit(url)
    if partes.netloc not in ("", "localhost"):
        return None
    return url2pathname(partes.path)


def _estourou_o_tempo(e):
    """O Playwright avisa que o tempo acabou com um TimeoutError dele (sem importar o Playwright aqui)."""
    return isinstance(e, TimeoutError) or type(e).__name__ == "TimeoutError"


def _mensagem_do_js(e):
    """Tira do erro do Playwright a frase que o card.js escreveu (depois de 'CM: ')."""
    m = re.search(r"CM: ([^\n]*)", str(e))
    return m.group(1) if m else str(e).splitlines()[0]


class Sessao:
    """Abre o Chromium uma vez pra medir, tirar PNG e o fundo sem texto do mesmo projeto.

        with Sessao(pasta) as s:
            s.medir(); s.png(destino); s.fundo_sem_texto("c1")
    """

    def __init__(self, pasta_prj, cards=None):
        """`cards`: desenha estes (já com ids e padrões) no lugar dos do projeto, com a marca e as fotos dele
        (os rascunhos dos três caminhos, o card guardado do gosto)."""
        self.pasta = os.path.abspath(pasta_prj)
        self._cards = cards
        self._pw = None
        self._navegador = None
        self._paginas = {}  # escala -> página
        self._modo = {}  # escala -> semTexto do que está desenhado
        # pedidos da página: liberados (arquivo local, data:, blob:), bloqueados (o resto) e websockets
        self.rede = {"liberados": 0, "bloqueados": 0, "websockets": 0}
        # o navegador só lê arquivo destas pastas (caminho real, links resolvidos)
        self.pastas_liberadas = [self.pasta, os.path.join(SKILL, "app")]

    def __enter__(self):
        dados = projeto.ler(self.pasta)
        if self._cards is not None:
            dados = dict(dados, cards=self._cards)
        m = marca.conferir_do_projeto(dados["marca"])
        _garantir_recortes(self.pasta, dados)
        _garantir_quadros(self.pasta, dados)
        faltam = fontes.faltando(m)
        if faltam:
            raise ErroFonteFaltando("falta o arquivo da fonte: %s" % ", ".join(faltam))
        dados["marca"] = m
        self.projeto = dados
        self._css = fontes.css(m)
        self._do_sistema = fontes.so_do_sistema(m)
        self.pastas_liberadas += fontes.pastas()
        self._base = Path(self.pasta).as_uri() + "/"
        try:
            from playwright.sync_api import sync_playwright
            self._pw = sync_playwright().start()
            self._navegador = self._pw.chromium.launch()
        except Exception as e:
            self.__exit__(None, None, None)
            raise ErroRender(
                "não consegui abrir o navegador invisível que desenha os cards (%s). "
                "Rode o instalador: %s" % (str(e).splitlines()[0] if str(e) else type(e).__name__, rodar_instalador()))
        return self

    def __exit__(self, *exc):
        try:
            if self._navegador is not None:
                self._navegador.close()
        finally:
            self._navegador = None
            if self._pw is not None:
                self._pw.stop()
                self._pw = None
        return False

    # ------------------------------------------------------------ página

    def _pagina(self, escala=1, sem_texto=False):
        """Página com o projeto desenhado nessa escala e nesse modo."""
        if escala not in self._paginas:
            contexto = self._navegador.new_context(
                viewport={"width": CARD_L, "height": CARD_A}, device_scale_factor=escala)
            contexto.set_default_timeout(TEMPO_PADRAO_MS)
            contexto.route("**/*", self._rota)
            contexto.route_web_socket("**/*", self._websocket)
            pagina = contexto.new_page()
            pagina.goto(Path(PAGINA).as_uri())
            self._paginas[escala] = pagina
        pagina = self._paginas[escala]
        if self._modo.get(escala) != sem_texto:
            try:
                pagina.evaluate("([p, o]) => CM.desenhar(p, o)",
                                [self.projeto, {"base": self._base, "cssFontes": self._css, "semTexto": sem_texto}])
            except Exception as e:
                raise ErroRender("não consegui desenhar os cards: %s" % _mensagem_do_js(e))
            self._modo[escala] = sem_texto
            self._conferir_fontes_do_sistema(pagina)
        return pagina

    def _conferir_fontes_do_sistema(self, pagina):
        """Fonte do sistema não tem @font-face: se o navegador não a achar pelo nome, cairia calado
        numa fonte genérica. Mede um texto com ela e com as genéricas; igual às duas = não carregou."""
        if not self._do_sistema:
            return
        try:
            faltam = pagina.evaluate(_FONTES_QUE_NAO_CARREGARAM, self._do_sistema)
        except Exception as e:
            raise ErroRender("não consegui conferir as fontes: %s" % _mensagem_do_js(e))
        if faltam:
            raise ErroFonteFaltando(
                "falta o arquivo da fonte: %s (está instalada no computador, mas o navegador que desenha "
                "não consegue usar). Use: fonte adicionar <arquivo .ttf ou .otf>." % ", ".join(faltam))

    def _liberado(self, url):
        """data: e blob: sim; file: só de dentro das pastas liberadas; o resto (rede) não."""
        if url.startswith(_EMBUTIDO):
            return True
        if not url.startswith("file:"):
            return False
        caminho = caminho_do_file(url)
        return caminho is not None and any(dentro(caminho, p) for p in self.pastas_liberadas)

    def _rota(self, rota):
        """Tudo que o card usa é arquivo do projeto, do plugin ou de fonte; o resto é cortado e contado."""
        try:
            liberado = self._liberado(rota.request.url)
        except (OSError, ValueError):
            liberado = False
        if liberado:
            self.rede["liberados"] += 1
            rota.continue_()
        else:
            self.rede["bloqueados"] += 1
            rota.abort()

    def _websocket(self, ws):
        """WebSocket nunca é ligado ao servidor: fica preso aqui, sem rede (o card não usa nenhum).

        (Fechar com ws.close() dentro do handler trava o Playwright síncrono; não ligar já basta.)"""
        self.rede["websockets"] += 1

    def _card(self, pagina, card_id):
        return pagina.locator('section.card[data-id="%s"]' % card_id.replace('"', '\\"'))

    def _numero_do_card(self, card_id):
        ids = [c["id"] for c in self.projeto["cards"]]
        return ids.index(card_id) + 1 if card_id in ids else 0

    def _capturar(self, pagina, card_id, **opcoes):
        """Os bytes do PNG do card, com tempo-limite largo e mais uma tentativa se o tempo acabar.
        Estourou nas duas: ErroRender com a frase de máquina lenta (sem o texto do Playwright)."""
        for _ in range(TENTATIVAS_CAPTURA):
            try:
                return self._card(pagina, card_id).screenshot(animations="disabled", timeout=TEMPO_CAPTURA_MS,
                                                              **opcoes)
            except Exception as e:
                if not _estourou_o_tempo(e):
                    raise
        raise ErroRender(LENTO % self._numero_do_card(card_id))

    def _foto_do_card(self, pagina, card_id):
        """Os bytes do PNG de um card já desenhado."""
        try:
            return self._capturar(pagina, card_id)
        except ErroRender:
            raise
        except Exception as e:
            raise ErroRender("não consegui tirar a imagem do card %s: %s" % (card_id, _mensagem_do_js(e)))

    # ------------------------------------------------------------ o que sai

    def medir(self):
        """[{card, peca, x, y, l, a, linhas, estoura, largura, altura}] dos textos e tarjas."""
        pagina = self._pagina()
        try:
            return pagina.evaluate("() => CM.medidas()")
        except Exception as e:
            raise ErroRender("não consegui medir os cards: %s" % _mensagem_do_js(e))

    def png(self, destino, escala=1, cards=None):
        """Um PNG por card em `destino` (01.png, 02.png… pela ordem no projeto).

        `cards`: ids dos cards a tirar (padrão: todos, e aí os PNGs numerados antigos saem)."""
        ids = [c["id"] for c in self.projeto["cards"]]
        if cards is not None:
            faltam = [c for c in cards if c not in ids]
            if faltam:
                raise ErroRender("não existe o card %s" % ", ".join(faltam))
        os.makedirs(destino, exist_ok=True)
        if cards is None:
            for nome in os.listdir(destino):
                antigo = os.path.join(destino, nome)
                if _PNG_NUMERADO.match(nome) and os.path.isfile(antigo) and not os.path.islink(antigo):
                    os.remove(antigo)
        pagina = self._pagina(escala)
        saidas = []
        for i, card_id in enumerate(ids, 1):
            if cards is not None and card_id not in cards:
                continue
            caminho = os.path.join(destino, "%02d.png" % i)
            dados = self._foto_do_card(pagina, card_id)
            try:
                gravar_por_troca(caminho, lambda t, d=dados: Path(t).write_bytes(d))
            except OSError as e:
                raise ErroRender("não consegui gravar %s (%s)" % (caminho, e.strerror or e))
            saidas.append(caminho)
        return saidas

    def exportar(self, destino):
        """O que se posta, em `destino` pela ordem dos cards: 01.png pro card sem vídeo, 02.mp4 pro card com vídeo.
        Tudo sai primeiro numa pasta escondida dentro de `destino`; só se todos os cards deram certo os PNGs e MP4s
        numerados antigos saem e os novos entram (um card que falha deixa o resultado anterior como estava)."""
        from motor import mp4, video
        com_video = [c for c in self.projeto["cards"] if video.videos_do_card(c)]
        if com_video and not video.ffmpeg():
            raise ErroRender("o card %d tem vídeo e %s" % (self._numero_do_card(com_video[0]["id"]),
                                                            video.SEM_FFMPEG))
        import shutil
        import tempfile
        os.makedirs(destino, exist_ok=True)
        tmp = tempfile.mkdtemp(prefix=".exportando-", dir=destino)
        try:
            novos = []
            for i, card in enumerate(self.projeto["cards"], 1):
                if card in com_video:
                    caminho = os.path.join(tmp, "%02d.mp4" % i)
                    try:
                        mp4.montar(self, card, caminho)
                    except video.ErroVideo as e:
                        raise ErroRender("card %d: %s" % (i, e))
                    novos.append(caminho)
                else:
                    novos += self.png(tmp, cards=[card["id"]])
            for nome in os.listdir(destino):
                antigo = os.path.join(destino, nome)
                if _EXPORTADO_NUMERADO.match(nome) and os.path.isfile(antigo) and not os.path.islink(antigo):
                    os.remove(antigo)
            saidas = []
            for caminho in novos:
                final = os.path.join(destino, os.path.basename(caminho))
                os.replace(caminho, final)
                saidas.append(final)
            return saidas
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def imagem_com_estilo(self, card_id, css, transparente=True):
        """O card inteiro (RGBA 1080 x 1350) desenhado com um <style> por cima (`css`), sem fundo da página quando
        `transparente`. O estilo sai no fim: o card volta a ser desenhado como é."""
        from PIL import Image
        pagina = self._pagina(1)
        try:
            pagina.evaluate(_ESTILO_DA_CAMADA, css)
            dados = self._capturar(pagina, card_id, omit_background=transparente)
        except ErroRender:
            raise
        except Exception as e:
            raise ErroRender("não consegui separar a camada do card %s: %s" % (card_id, _mensagem_do_js(e)))
        finally:
            try:
                pagina.evaluate(_ESTILO_DA_CAMADA, "")
            except Exception:
                pass
        im = Image.open(io.BytesIO(dados))
        im.load()
        return im.convert("RGBA")

    def fundo_sem_texto(self, card_id):
        """O card como fica sem as letras (1080 x 1350), pra medir o fundo atrás do texto."""
        from PIL import Image
        if card_id not in [c["id"] for c in self.projeto["cards"]]:
            raise ErroRender("não existe o card %s" % card_id)
        dados = self._foto_do_card(self._pagina(1, sem_texto=True), card_id)
        im = Image.open(io.BytesIO(dados))
        im.load()
        return im.convert("RGB")

    # ------------------------------------------------------------ PDF do Canva

    def _caixa_da_peca(self, pagina, card_id, peca_id):
        """A caixa reta (px do card) que contém a peça girada, presa ao card."""
        try:
            caixas = pagina.evaluate("() => CM.caixas()")
        except Exception as e:
            raise ErroRender("não consegui medir os cards: %s" % _mensagem_do_js(e))
        for c in caixas:
            if c["card"] == card_id and c["peca"] == peca_id:
                return c["caixa"]
        raise ErroRender("não existe a peça %s no card %s" % (peca_id, card_id))

    def camada(self, card_id, peca_id=None, so_sombra=False):
        """(imagem RGBA, (x, y, l, a)): o card desenhado só com uma peça, sem a cor do card, com fundo
        transparente, recortado na caixa reta da peça (presa ao card).

        Sem `peca_id`, só o fundo (o card inteiro); com `so_sombra`, só a mancha de sombra atrás do texto da
        peça (a caixa ganha SOMBRA_FOLGA de cada lado). Feito com um <style> por cima, sem mexer no card.js."""
        from PIL import Image
        if card_id not in [c["id"] for c in self.projeto["cards"]]:
            raise ErroRender("não existe o card %s" % card_id)
        pagina = self._pagina(1)
        card = "section.card[data-id=%s]" % _seletor(card_id)
        css = ["html, body, #cards, %s { background: transparent !important; }" % card,
               "%s > .peca { visibility: hidden !important; }" % card]
        if peca_id is None:
            css.append("%s > .peca.fundo { visibility: visible !important; }" % card)
            x, y, l, a = 0, 0, CARD_L, CARD_A
        else:
            peca = "%s > .peca[data-id=%s]" % (card, _seletor(peca_id))
            css.append("%s { visibility: visible !important; }" % peca)
            if so_sombra:
                css.append("%s { background-color: transparent !important; }" % peca)
                css.append("%s .trecho { visibility: hidden !important; }" % peca)
            c = self._caixa_da_peca(pagina, card_id, peca_id)
            folga = SOMBRA_FOLGA if so_sombra else 0
            x0 = max(0, math.floor(c["x"] - folga))
            y0 = max(0, math.floor(c["y"] - folga))
            x1 = min(CARD_L, math.ceil(c["x"] + c["l"] + folga))
            y1 = min(CARD_A, math.ceil(c["y"] + c["a"] + folga))
            x, y, l, a = x0, y0, max(1, x1 - x0), max(1, y1 - y0)
        try:
            pagina.evaluate(_ESTILO_DA_CAMADA, "\n".join(css))
            dados = self._capturar(pagina, card_id, omit_background=True)
        except ErroRender:
            raise
        except Exception as e:
            raise ErroRender("não consegui separar a camada do card %s: %s" % (card_id, _mensagem_do_js(e)))
        finally:
            try:
                pagina.evaluate(_ESTILO_DA_CAMADA, "")
            except Exception:
                pass
        im = Image.open(io.BytesIO(dados))
        im.load()
        return im.convert("RGBA").crop((x, y, x + l, y + a)), (x, y, l, a)

    def imprimir_pdf(self, camadas, destino, opcoes=None):
        """Abre app/pdf.html num contexto novo (com a mesma rota), monta as páginas com
        CMPDF.montar(projeto, camadas, opcoes) e imprime o PDF em `destino`. Devolve o que o montar devolveu.

        `opcoes`: o que vai pro montar (cssFontes, fontes, rotacoes…) e `altura`, a altura da página em px."""
        opcoes = dict(opcoes or {})
        altura = opcoes.pop("altura", CARD_A)
        opcoes.setdefault("cssFontes", self._css)
        opcoes["base"] = self._base
        opcoes["altura"] = altura
        contexto = self._navegador.new_context(viewport={"width": CARD_L, "height": CARD_A})
        contexto.set_default_timeout(TEMPO_PADRAO_MS)
        try:
            contexto.route("**/*", self._rota)
            contexto.route_web_socket("**/*", self._websocket)
            pagina = contexto.new_page()
            pagina.goto(Path(PAGINA_PDF).as_uri())
            try:
                r = pagina.evaluate("([p, c, o]) => CMPDF.montar(p, c, o)", [self.projeto, camadas, opcoes])
            except Exception as e:
                if _estourou_o_tempo(e):
                    raise ErroRender(LENTO_PDF)
                raise ErroRender("não consegui montar o PDF: %s" % _mensagem_do_js(e))
            for tentativa in range(TENTATIVAS_CAPTURA):
                try:
                    pagina.pdf(path=destino, width="%dpx" % CARD_L, height="%gpx" % altura, print_background=True,
                               margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
                    break
                except Exception as e:
                    if not _estourou_o_tempo(e):
                        raise ErroRender("não consegui imprimir o PDF: %s" % _mensagem_do_js(e))
                    if tentativa == TENTATIVAS_CAPTURA - 1:
                        raise ErroRender(LENTO_PDF)
            return r
        finally:
            contexto.close()


def medir(pasta):
    """Mede e grava no projeto a altura real (sem rotação) de cada texto e de cada tarja de largura fixa.

    Tarja com l == 0 é automática: aparece nas medidas, mas nada dela é gravado."""
    with Sessao(pasta) as s:
        medidas = s.medir()
    por_peca = {(m["card"], m["peca"]): m for m in medidas}
    with projeto.trava(pasta):
        dados = projeto.ler(pasta)
        for card in dados["cards"]:
            for p in card["pecas"]:
                m = por_peca.get((card["id"], p["id"]))
                if not m:
                    continue
                if p["tipo"] == "tarja" and not p.get("l"):
                    continue  # tarja automática continua automática: o tamanho sai do texto a cada desenho
                p["a"] = round(m["altura"], 2)
        projeto.gravar(pasta, dados)
    return medidas


def exportar(pasta, destino=None):
    """O que se posta, em `destino` (padrão: <pasta>/exportados): PNG pro card sem vídeo, MP4 pro card com vídeo,
    trocando os antigos."""
    if destino is None:
        destino = pasta_de_saida(pasta, "exportados")
    with Sessao(pasta) as s:
        return s.exportar(destino)


def png(pasta, destino=None):
    """PNGs de todos os cards em `destino` (padrão: <pasta>/exportados), trocando os antigos."""
    if destino is None:
        destino = pasta_de_saida(pasta, "exportados")
    with Sessao(pasta) as s:
        return s.png(destino)
