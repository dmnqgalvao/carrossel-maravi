"""`cm referencia trazer`: classifica cada origem pelo endereço, traz o que é público e direto e diz o resto.

Arquivo local entra como está. Drive vai pelo gdown; imagem e PDF de endereço direto, pelo `rede.baixar`.
De página pública vem a imagem de capa que ela declara nos metadados (og:image), quando o site deixa.
Prints de tela (do navegador da pessoa) entram com `recortar`: o `quadro` tira a interface e fica o post.
Instagram, Canva e pasta do Pinterest não recebem nenhum pedido: viram pendentes, com a frase que diz ao
modelo o que fazer (navegador da pessoa, conector ou pedir os arquivos). O que foi baixado fica numa pasta
temporária dentro de `referencias/` da marca até o `referencia.guardar`, e a pasta é apagada sempre.
"""

import os
import re
import shutil
import tempfile
from urllib.parse import urlsplit

from . import buscar, dentro, marca, quadro, referencia, rede, trocar
from .foto import ErroFoto
from .referencia import ErroReferencia

TIPOS = ("local", "drive_pasta", "drive_arquivo", "arquivo_direto", "pagina", "pinterest_pin", "pinterest_pasta",
         "instagram_post", "instagram_perfil", "instagram_midia", "canva")
LIMITE_ARQUIVOS = 60
_DIRETOS = (".jpg", ".jpeg", ".png", ".webp", ".pdf")
_BAIXAVEIS = ("arquivo_direto", "pagina", "pinterest_pin")   # o que o rede.baixar pode pedir
_ESQUEMA = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]+:")
_PINTEREST = re.compile(r"(^|\.)pinterest\.(com|[a-z]{2}|co\.[a-z]{2}|com\.[a-z]{2})$")
_POST_INSTAGRAM = re.compile(r"(^|/)(p|reel|reels|tv)/[^/]+")

_ROTEIRO = "siga 'Pelo navegador da pessoa' em base/referencia.md"
PASSES = {
    "pagina": "página que eu não leio sozinho. Com navegador na sessão, abra, salve o print de cada peça e me passe "
              "a pasta com --recortar; sem navegador, peça os arquivos.",
    "pinterest_pin": "pin do Pinterest: o site não deixa robô. Abra no navegador da sessão, salve o print do pin e "
                     "me passe com --recortar; sem navegador, peça a imagem à pessoa.",
    "pinterest_pasta": "pasta do Pinterest: abra no navegador da sessão, combine com a pessoa até 12 pins, salve o "
                       "print de cada um e me passe a pasta com --recortar; sem navegador, peça as imagens.",
    "instagram_post": "post do Instagram: eu não leio o Instagram (pede login). Com navegador na sessão e a pessoa "
                      "logada, %s e me passe a pasta dos prints com --recortar --de <link>. Sem navegador que grave "
                      "print em arquivo, peça os prints do carrossel inteiro, na ordem." % _ROTEIRO,
    "instagram_perfil": "perfil do Instagram: combine com a pessoa de 3 a 6 carrosséis e traga um por vez pelo "
                        "navegador (%s), com --recortar e cada um com o seu --rotulo. Pode parar e continuar "
                        "depois: cm referencia listar mostra o que já veio." % _ROTEIRO,
    "instagram_midia": "endereço de imagem do Instagram: não baixo por fora do navegador. Salve o print do card e me "
                       "passe o arquivo com --recortar.",
    "canva": "link do Canva: com o conector do Canva na sessão, exporte em PDF em lotes de 50 páginas e me passe os "
             "arquivos; sem conector, peça o PDF (Compartilhar, Baixar, PDF padrão). Prints pelo navegador só em "
             "último caso: PDF deixa medir, print não.",
}


# ---------------------------------------------------------------- classificar

def _do_site(host, site):
    return host == site or host.endswith("." + site)


def _eh_endereco(origem):
    return "://" in origem or (_ESQUEMA.match(origem) is not None and not os.path.exists(origem))


def classificar(origem):
    """O tipo da origem (um de TIPOS), pelo esquema e pelo nome do site de verdade, nunca por um pedaço do texto.
    Esquema que não é http nem https é ErroReferencia."""
    if not isinstance(origem, str) or not origem.strip():
        raise ErroReferencia("origem vazia: passe um link, um PDF, uma imagem ou uma pasta")
    if not _eh_endereco(origem):
        return "local"
    try:
        partes = urlsplit(origem.strip())
        host = (partes.hostname or "").lower().rstrip(".")
    except ValueError:
        raise ErroReferencia("endereço inválido: %s" % origem)
    if partes.scheme.lower() not in ("http", "https"):
        raise ErroReferencia("só trago links http ou https (ou arquivos do computador): %s" % origem)
    if not host:
        raise ErroReferencia("endereço sem site: %s" % origem)
    caminho = partes.path or "/"
    if host in buscar.HOSTS_DRIVE:
        return "drive_pasta" if "/folders/" in caminho else "drive_arquivo"
    if _do_site(host, "cdninstagram.com") or _do_site(host, "fbcdn.net"):
        return "instagram_midia"
    if _do_site(host, "instagram.com") or _do_site(host, "instagr.am"):
        return "instagram_post" if _POST_INSTAGRAM.search(caminho.lstrip("/")) else "instagram_perfil"
    if _do_site(host, "pin.it"):
        return "pinterest_pin"   # encurtador de pin: o redirecionamento diz se era pasta
    if _PINTEREST.search(host):
        return "pinterest_pin" if re.search(r"(^|/)pin/[^/]+", caminho.lstrip("/")) else "pinterest_pasta"
    if (_do_site(host, "canva.com") and "/design/" in caminho) or _do_site(host, "canva.link"):
        return "canva"
    if caminho.lower().endswith(_DIRETOS):
        return "arquivo_direto"
    return "pagina"


# ---------------------------------------------------------------- trazer

def _natural(texto):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", texto)]


def _raiz_segura(nome_marca):
    """`referencias/` da marca, conferida: não é atalho e fica dentro da pasta da marca."""
    pasta_marca = marca.pasta_da_marca(nome_marca)
    raiz = referencia._pasta_referencias(nome_marca)
    if os.path.islink(raiz) or (os.path.lexists(raiz) and not os.path.isdir(raiz)) or \
            (os.path.exists(raiz) and not dentro(raiz, pasta_marca)):
        raise ErroReferencia("a pasta %s não é uma pasta de verdade da marca (é um atalho ou um arquivo): "
                             "tire ela de lá e rode de novo" % raiz)
    return raiz


def _pode_baixar(url):
    """O `pode` do rede.baixar: o salto é de um tipo que se baixa? Esquema estranho também não pode."""
    try:
        return classificar(url) in _BAIXAVEIS
    except ErroReferencia:
        return False


class _Trazendo:
    """O estado de uma chamada: a pasta temporária, os arquivos na ordem e o que ficou pendente."""

    def __init__(self, tmp):
        self.tmp = tmp
        self.arquivos = []      # caminhos pro guardar, na ordem das origens
        self.nomes = {}         # caminho -> nome pra mostrar
        self.baixados = 0
        self.de = []
        self.origens = []
        self.pendentes = []

    def _proximo(self):
        if self.baixados >= LIMITE_ARQUIVOS:
            raise ErroReferencia("são arquivos demais de uma vez (o limite é %d por chamada). Traga em partes, "
                                 "cada parte com o seu --rotulo." % LIMITE_ARQUIVOS)
        self.baixados += 1
        return "%03d" % self.baixados

    def _aceitar(self, caminho, nome):
        self.arquivos.append(caminho)
        self.nomes[caminho] = nome
        return nome

    # ---- Drive
    def _do_drive(self, id_ou_url, nome_drive):
        numero = self._proximo()
        pasta = os.path.join(self.tmp, "dl-" + numero)
        os.makedirs(pasta)
        try:
            baixado = buscar._baixar_do_drive(id_ou_url, pasta)
        except ErroFoto as e:
            raise ErroReferencia(str(e))
        nome = nome_drive or os.path.basename(baixado)
        if not dentro(baixado, pasta) or not os.path.isfile(baixado):
            raise ErroReferencia("o Drive não trouxe %s" % nome)
        try:
            tipo = rede.conferir_arquivo(baixado, nome)
        except rede.ErroRede as e:
            raise ErroReferencia("%s. Do Drive só trago PDF e imagem: se é uma apresentação ou documento do Google, "
                                 "baixe em PDF (Arquivo, Fazer download, PDF) e me passe o arquivo." % e)
        final = os.path.join(self.tmp, numero + rede.EXTENSAO[tipo])
        trocar(baixado, final)
        shutil.rmtree(pasta, ignore_errors=True)
        return self._aceitar(final, nome)

    def drive_pasta(self, url):
        try:
            itens = buscar._listar_drive(url)
        except ErroFoto as e:
            raise ErroReferencia(str(e))
        servem = sorted(((i, c) for i, c in itens if c.lower().endswith(referencia.EXTENSOES)),
                        key=lambda ic: _natural(ic[1]))
        if not servem:
            raise ErroReferencia("a pasta do Drive não tem PDF nem imagem (pdf, jpg, png, webp, heic). Confira se é "
                                 "a pasta certa e se ela abre pra qualquer pessoa com o link.")
        if self.baixados + len(servem) > LIMITE_ARQUIVOS:
            raise ErroReferencia("a pasta do Drive tem %d arquivos que servem e o limite é %d por chamada: separe "
                                 "numa pasta menor." % (len(servem), LIMITE_ARQUIVOS))
        return [self._do_drive(i, c) for i, c in servem]

    def drive_arquivo(self, url):
        return [self._do_drive(url, None)]

    # ---- endereço direto
    def baixavel(self, url, tipo):
        """A lista de nomes trazidos; o tipo do pendente (str) quando o site não deixa ou é página; o Desvio
        quando um salto leva pra um site de outro tipo."""
        numero = self._proximo()
        try:
            r = rede.baixar(url, self.tmp, numero, pode=_pode_baixar)
        except rede.Desvio as d:
            self.baixados -= 1
            return d
        except rede.Fechado:
            self.baixados -= 1
            return tipo if tipo in PASSES else "pagina"
        except rede.NaoEArquivo as e:
            self.baixados -= 1
            if e.html is None:
                raise ErroReferencia("%s não trouxe imagem nem PDF" % url)
            return self._pela_capa(url, tipo, e)
        except rede.ErroRede as e:
            raise ErroReferencia(str(e))
        return [self._aceitar(r["caminho"], url)]

    def _pela_capa(self, url, tipo, pagina):
        """A página veio: baixa a imagem que ela declara nos metadados. Sem imagem, imagem fora do que se baixa
        (Instagram, Drive, Canva: sem pedido), site fechado ou imagem que não vem: o tipo do pendente.
        O nome guardado é o da página, não o da imagem."""
        pendente = tipo if tipo in PASSES else "pagina"
        capa = rede.imagem_dos_metadados(pagina.html, pagina.url_final)
        try:
            if capa is None or classificar(capa) not in _BAIXAVEIS:
                return pendente
        except ErroReferencia:
            return pendente
        numero = self._proximo()
        try:
            r = rede.baixar(capa, self.tmp, numero, pode=_pode_baixar)
        except rede.ErroRede:   # Desvio, Fechado, outra página, 404, quebrada: o site é dela, não da pessoa
            self.baixados -= 1
            return pendente
        return [self._aceitar(r["caminho"], url)]

    def uma(self, origem, tipo, dada):
        """Traz uma origem (`dada` é como a pessoa escreveu, pra frase do pendente)."""
        if tipo == "local":       # o guardar confere e abre (pasta entra pelo primeiro nível)
            self.arquivos.append(origem)
            self.de.append(os.path.basename(os.path.normpath(origem)))   # sem o caminho do computador
            self.origens.append({"origem": dada, "tipo": tipo, "arquivos": [os.path.basename(origem)]})
            return
        if tipo in ("drive_pasta", "drive_arquivo"):
            nomes = getattr(self, tipo)(origem)
        elif tipo in _BAIXAVEIS:
            nomes = self.baixavel(origem, tipo)
            if isinstance(nomes, rede.Desvio):
                try:
                    novo = classificar(nomes.url)
                except ErroReferencia:
                    raise ErroReferencia("%s levou pra um endereço que eu não abro: %s" % (dada, nomes.url))
                return self.uma(nomes.url, novo, dada)
            if isinstance(nomes, str):
                tipo, nomes = nomes, None
        else:
            nomes = None
        if nomes is None:
            self.pendentes.append({"origem": dada, "tipo": tipo, "frase": PASSES[tipo]})
            self.origens.append({"origem": dada, "tipo": tipo, "arquivos": []})
            return
        self.de.append(dada)
        self.origens.append({"origem": dada, "tipo": tipo, "arquivos": nomes})


def _conferir_recorte(recortar, proporcao):
    """Erro antes de qualquer pedido: caixa mal escrita, proporção que não existe ou proporção sem recortar."""
    if proporcao is not None and recortar is None:
        raise ErroReferencia("--proporcao só vale com --recortar (ou --caixa)")
    try:
        if recortar not in (None, "auto"):
            quadro.caixa_de_fracao(recortar, 10000, 10000)
        if proporcao is not None and proporcao not in dict(quadro.PROPORCOES):
            raise quadro.ErroQuadro("--proporcao precisa ser uma de %s" % ", ".join(dict(quadro.PROPORCOES)))
    except quadro.ErroQuadro as e:
        raise ErroReferencia(str(e))


def _recortar(t, recortar, proporcao):
    """Troca os arquivos da chamada pelo quadro do post de cada um. PDF não se recorta: é erro."""
    arquivos = referencia._expandir(t.arquivos)
    nomes = {a: t.nomes.get(a, os.path.basename(a)) for a in arquivos}
    for a in arquivos:
        if a.lower().endswith(".pdf"):
            raise ErroReferencia("--recortar é pra prints e imagens, e %s é PDF: traga o PDF numa chamada sem "
                                 "--recortar" % nomes[a])
    pasta = os.path.join(t.tmp, "recorte")
    os.makedirs(pasta)
    try:
        feitos = quadro.recortar(arquivos, pasta, None if recortar == "auto" else recortar, proporcao, nomes=nomes)
    except quadro.ErroQuadro as e:
        raise ErroReferencia(str(e))
    t.arquivos = [f["arquivo"] for f in feitos]
    t.nomes = {f["arquivo"]: nomes[f["origem"]] for f in feitos}
    return [{"origem": nomes[f["origem"]], "caixa": list(f["caixa"]), "como": f["como"],
             "proporcao": f["proporcao"]} for f in feitos]


def trazer(nome_marca, origens, rotulo=None, paginas=None, de=None, recortar=None, proporcao=None):
    """Traz as origens (links, PDFs, imagens, pastas) e guarda o que deu numa referência só.

    Devolve {"guardado": <o dict do referencia.guardar> | None, "origens": [{"origem", "tipo", "arquivos"}],
    "pendentes": [{"origem", "tipo", "frase"}], "recortes": [{"origem", "caixa", "como", "proporcao"}]}.
    Erro em qualquer origem cancela tudo, sem resto em disco. `de` (o link de onde vieram prints locais) vai
    pro `origem.json` no lugar das origens. `recortar` ("auto", ou a caixa "x,y,l,a" em fração do print)
    guarda só o quadro do post de cada imagem; `proporcao` ("4:5", "3:4", "1:1") acerta esse quadro."""
    if not origens:
        raise ErroReferencia("passe pelo menos um link, PDF, imagem ou pasta de imagens")
    tipos = [(o, classificar(o)) for o in origens]      # esquema estranho é erro antes de qualquer pedido
    if de is not None and (not isinstance(de, str) or not de.strip()):
        raise ErroReferencia("--de precisa do endereço de onde vieram os arquivos")
    _conferir_recorte(recortar, proporcao)
    raiz = _raiz_segura(nome_marca)
    if rotulo is not None:
        referencia._rotulo(raiz, rotulo)               # rótulo inválido é erro antes de baixar
    os.makedirs(raiz, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix=".tmp-trazer-", dir=raiz)
    recortes = []
    try:
        t = _Trazendo(tmp)
        for origem, tipo in tipos:
            t.uma(origem.strip() if tipo != "local" else origem, tipo, origem)
        guardado = None
        if t.arquivos:
            if recortar is not None:
                recortes = _recortar(t, recortar, proporcao)
            proveniencia = {"de": [de.strip()] if de else t.de, "nomes": t.nomes}
            guardado = referencia.guardar(nome_marca, t.arquivos, rotulo, paginas, proveniencia=proveniencia)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return {"guardado": guardado, "origens": t.origens, "pendentes": t.pendentes, "recortes": recortes}
