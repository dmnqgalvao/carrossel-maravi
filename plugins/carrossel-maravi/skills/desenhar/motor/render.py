"""Desenha os cards no Chromium invisível: mede o texto e tira os PNGs.

Quem desenha é `app/card.js`; aqui só se abre a página, entrega o projeto e lê o resultado.
"""

import io
import os
import re
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

from motor import dentro, fontes, gravar_por_troca, marca, projeto
from motor.fontes import ErroFonte

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGINA = os.path.join(SKILL, "app", "render.html")
INSTALADOR = os.path.join(SKILL, "instalar.py")
CARD_L = 1080
CARD_A = 1350
_PNG_NUMERADO = re.compile(r"^\d{2,}\.png$")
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
        # o navegador só lê arquivo destas pastas (caminho real, links resolvidos)
        self.pastas_liberadas = [self.pasta, os.path.join(SKILL, "app")]

    def __enter__(self):
        dados = projeto.ler(self.pasta)
        m = marca.conferir_do_projeto(dados["marca"])
        _garantir_recortes(self.pasta, dados)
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

    def _foto_do_card(self, pagina, card_id):
        """Os bytes do PNG de um card já desenhado."""
        try:
            return self._card(pagina, card_id).screenshot(animations="disabled")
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

    def fundo_sem_texto(self, card_id):
        """O card como fica sem as letras (1080 x 1350), pra medir o fundo atrás do texto."""
        from PIL import Image
        if card_id not in [c["id"] for c in self.projeto["cards"]]:
            raise ErroRender("não existe o card %s" % card_id)
        dados = self._foto_do_card(self._pagina(1, sem_texto=True), card_id)
        im = Image.open(io.BytesIO(dados))
        im.load()
        return im.convert("RGB")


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


def png(pasta, destino=None):
    """PNGs de todos os cards em `destino` (padrão: <pasta>/exportados), trocando os antigos."""
    if destino is None:
        destino = pasta_de_saida(pasta, "exportados")
    with Sessao(pasta) as s:
        return s.png(destino)
