"""Desenha os cards no Chromium invisível: mede o texto e tira os PNGs.

Quem desenha é `app/card.js`; aqui só se abre a página, entrega o projeto e lê o resultado.
"""

import io
import os
import re
from pathlib import Path

from motor import fontes, marca, projeto
from motor.fontes import ErroFonte

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINA = os.path.join(SKILL, "app", "render.html")
INSTALADOR = os.path.join(SKILL, "instalar.py")
CARD_L = 1080
CARD_A = 1350
_PNG_NUMERADO = re.compile(r"^\d{2,}\.png$")
_LOCAL = ("file:", "data:", "blob:")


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


def _mensagem_do_js(e):
    """Tira do erro do Playwright a frase que o card.js escreveu (depois de 'CM: ')."""
    m = re.search(r"CM: ([^\n]*)", str(e))
    return m.group(1) if m else str(e).splitlines()[0]


class Sessao:
    """Abre o Chromium uma vez pra medir, tirar PNG e o fundo sem texto do mesmo projeto.

        with Sessao(pasta) as s:
            s.medir(); s.png(destino); s.fundo_sem_texto("c1")
    """

    def __init__(self, pasta_prj):
        self.pasta = os.path.abspath(pasta_prj)
        self._pw = None
        self._navegador = None
        self._paginas = {}  # escala -> página
        self._modo = {}  # escala -> semTexto do que está desenhado
        # pedidos da página: liberados (arquivo local, data:, blob:), bloqueados (o resto) e websockets
        self.rede = {"liberados": 0, "bloqueados": 0, "websockets": 0}

    def __enter__(self):
        dados = projeto.ler(self.pasta)
        _garantir_recortes(self.pasta, dados)
        m = marca.completar(dados["marca"])
        faltam = fontes.faltando(m)
        if faltam:
            raise ErroFonteFaltando("falta o arquivo da fonte: %s" % ", ".join(faltam))
        dados["marca"] = m
        self.projeto = dados
        self._css = fontes.css(m)
        self._base = Path(self.pasta).as_uri() + "/"
        try:
            from playwright.sync_api import sync_playwright
            self._pw = sync_playwright().start()
            self._navegador = self._pw.chromium.launch()
        except Exception as e:
            self.__exit__(None, None, None)
            raise ErroRender(
                "não consegui abrir o navegador invisível que desenha os cards (%s). "
                "Rode o instalador: python3 %s" % (str(e).splitlines()[0] if str(e) else type(e).__name__, INSTALADOR))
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
        return pagina

    def _rota(self, rota):
        """Tudo que o card usa é local; qualquer pedido pra rede é cortado."""
        if rota.request.url.startswith(_LOCAL):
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

    # ------------------------------------------------------------ o que sai

    def medir(self):
        """[{card, peca, x, y, l, a, linhas, estoura, largura, altura}] dos textos e tarjas."""
        return self._pagina().evaluate("() => CM.medidas()")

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
                if _PNG_NUMERADO.match(nome):
                    os.remove(os.path.join(destino, nome))
        pagina = self._pagina(escala)
        saidas = []
        for i, card_id in enumerate(ids, 1):
            if cards is not None and card_id not in cards:
                continue
            caminho = os.path.join(destino, "%02d.png" % i)
            self._card(pagina, card_id).screenshot(path=caminho, animations="disabled")
            saidas.append(caminho)
        return saidas

    def fundo_sem_texto(self, card_id):
        """O card como fica sem as letras (1080 x 1350), pra medir o fundo atrás do texto."""
        from PIL import Image
        if card_id not in [c["id"] for c in self.projeto["cards"]]:
            raise ErroRender("não existe o card %s" % card_id)
        dados = self._card(self._pagina(1, sem_texto=True), card_id).screenshot(animations="disabled")
        im = Image.open(io.BytesIO(dados))
        im.load()
        return im.convert("RGB")


def medir(pasta):
    """Mede e grava no projeto a altura real (sem rotação) de cada texto e de cada tarja de largura fixa.

    Tarja com l == 0 é automática: aparece nas medidas, mas nada dela é gravado."""
    with Sessao(pasta) as s:
        medidas = s.medir()
    dados = projeto.ler(pasta)
    por_peca = {(m["card"], m["peca"]): m for m in medidas}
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


def png(pasta, destino=None):
    """PNGs de todos os cards em `destino` (padrão: <pasta>/exportados), trocando os antigos."""
    with Sessao(pasta) as s:
        return s.png(destino or os.path.join(os.path.abspath(pasta), "exportados"))
