"""POST /api/fotos e /api/recorte, sem navegador: a foto que a página manda entra em fotos/ com nome do servidor,
só se for foto de verdade (pelo conteúdo), dentro do limite, com segredo e origem; nada sobra quando é recusada."""

import io
import os

import pytest
from PIL import Image

from ajuda_tela import cards_de_exemplo, criar_fotos, pedido
from motor import foto, projeto
from motor.servidor import CABECALHO_SEGREDO, LIMITE_FOTO, Servidor, nome_limpo, tipo_da_imagem


@pytest.fixture
def prj(tmp_path, dados):
    pasta = os.path.join(str(tmp_path), "prj")
    os.makedirs(os.path.join(pasta, "fotos"))
    cards = cards_de_exemplo()
    criar_fotos(pasta, cards)
    projeto.gravar(pasta, {"versao": 1, "nome": "teste", "marca": {}, "cards": cards})
    return pasta


@pytest.fixture
def srv(prj):
    s = Servidor(prj, conferir=False).iniciar()
    yield s
    s.parar()


def _jpg(cor=(200, 30, 30), tam=(60, 40), exif=None):
    buf = io.BytesIO()
    img = Image.new("RGB", tam, cor)
    if exif is not None:
        img.save(buf, "JPEG", exif=exif)
    else:
        img.save(buf, "JPEG")
    return buf.getvalue()


def _png(cor=(200, 30, 30, 255), tam=(40, 30)):
    buf = io.BytesIO()
    Image.new("RGBA", tam, cor).save(buf, "PNG")
    return buf.getvalue()


def _enviar(srv, corpo, nome="minha.jpg", segredo=True, **cab):
    cabecalhos = {"Content-Type": "application/octet-stream"}
    if segredo:
        cabecalhos[CABECALHO_SEGREDO] = srv.segredo
    cabecalhos.update(cab)
    rota = "/api/fotos" if nome is None else "/api/fotos?nome=" + nome
    return pedido(srv, "POST", rota, corpo, cabecalhos)


def _fotos(prj):
    """Tudo que há em fotos/, escondidos inclusive (o temporário do envio não pode sobrar)."""
    return sorted(os.listdir(os.path.join(prj, "fotos")))


def test_envia_jpg_e_cai_em_fotos(srv, prj):
    status, dados = _enviar(srv, _jpg(), Origin="http://%s" % srv.host)
    assert status == 200 and dados == {"arquivo": "fotos/minha.jpg"}
    with Image.open(os.path.join(prj, "fotos", "minha.jpg")) as img:
        assert img.size == (60, 40)
    assert _fotos(prj) == ["azul.jpg", "minha.jpg"]


def test_envia_png_com_transparencia_fica_png(srv, prj):
    status, dados = _enviar(srv, _png(cor=(0, 0, 0, 0)), nome="vazada.png")
    assert status == 200 and dados["arquivo"] == "fotos/vazada.png"
    with Image.open(os.path.join(prj, "fotos", "vazada.png")) as img:
        assert img.mode == "RGBA"


def test_envio_sem_segredo_403_e_nada_em_fotos(srv, prj):
    antes = _fotos(prj)
    assert _enviar(srv, _jpg(), segredo=False)[0] == 403
    assert _enviar(srv, _jpg(), **{CABECALHO_SEGREDO: "errado"})[0] == 403
    assert _fotos(prj) == antes


def test_envio_de_outra_origem_ou_host_403_e_nada_em_fotos(srv, prj):
    antes = _fotos(prj)
    status, dados = _enviar(srv, _jpg(), Origin="https://exemplo.com")
    assert status == 403 and dados["erro"] == "origem"
    status, dados = _enviar(srv, _jpg(), Host="exemplo.com:%d" % srv.porta)
    assert status == 403 and dados["erro"] == "host"
    assert _fotos(prj) == antes


def test_envio_grande_413_sem_resto(srv, prj):
    antes = _fotos(prj)
    # diz 300 MB e manda só o começo: a recusa vem sem ler o corpo
    status, dados = _enviar(srv, _jpg(), **{"Content-Length": str(300 * 1024 * 1024)})
    assert status == 413 and dados["erro"] == "grande"
    status, _ = _enviar(srv, _jpg(), **{"Content-Length": str(LIMITE_FOTO + 1)})
    assert status == 413
    assert _fotos(prj) == antes


def test_envio_sem_tamanho_411_e_tipo_errado_415(srv, prj):
    antes = _fotos(prj)
    status, _ = _enviar(srv, _jpg(), **{"Content-Length": "x"})
    assert status == 411
    status, dados = _enviar(srv, _jpg(), **{"Content-Type": "image/jpeg"})
    assert status == 415 and dados["erro"] == "tipo"
    status, dados = _enviar(srv, b"")
    assert status == 415 and dados["erro"] == "nao_e_foto"
    assert _fotos(prj) == antes


def test_html_com_nome_de_jpg_415_sem_resto(srv, prj):
    antes = _fotos(prj)
    status, dados = _enviar(srv, b"<!doctype html><script>alert(1)</script>" * 10, nome="foto.jpg")
    assert status == 415 and dados["erro"] == "nao_e_foto" and dados["msg"]
    assert _fotos(prj) == antes


def test_imagem_quebrada_415_sem_resto(srv, prj):
    antes = _fotos(prj)
    quebrada = b"\xff\xd8\xff\xe0" + b"\x00" * 200    # começa como JPG, mas não abre
    status, dados = _enviar(srv, quebrada)
    assert status == 415 and dados["erro"] == "nao_e_foto" and "JPG" in dados["msg"]
    assert _fotos(prj) == antes


def test_bomba_de_pixels_recusada_sem_resto(srv, prj, monkeypatch):
    antes = _fotos(prj)
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", 1000)   # a foto de 60 x 40 passa do limite
    status, dados = _enviar(srv, _jpg())
    assert status == 413 and dados["erro"] == "grande"
    assert _fotos(prj) == antes


@pytest.mark.parametrize("nome", ["../../x.jpg", "..%2F..%2Fx.jpg", "%2Ftmp%2Fx.jpg", "fotos%2F..%2Fx.jpg",
                                  "..%5C..%5Cx.jpg"])
def test_nome_com_barras_fica_em_fotos(srv, prj, tmp_path, nome):
    status, dados = _enviar(srv, _jpg(), nome=nome)
    assert status == 200 and dados["arquivo"] == "fotos/x.jpg"
    assert os.path.isfile(os.path.join(prj, "fotos", "x.jpg"))
    assert not os.path.exists(os.path.join(str(tmp_path), "x.jpg"))
    assert not os.path.exists(os.path.join(prj, "x.jpg"))


@pytest.mark.parametrize("bruto, limpo", [
    ("Foto da Praia.JPG", "Foto-da-Praia"), ("ação.jpg", "acao"), (".escondida.jpg", "escondida"),
    ("", "foto"), ("....", "foto"), ("%00.jpg", "foto"), ("a/b\\c.png", "c"), ("x" * 200 + ".jpg", "x" * 60),
])
def test_nome_limpo(bruto, limpo):
    from urllib.parse import unquote
    assert nome_limpo(unquote(bruto)) == limpo


def test_sem_nome_vira_foto(srv, prj):
    status, dados = _enviar(srv, _jpg(), nome=None)
    assert status == 200 and dados["arquivo"] == "fotos/foto.jpg"


def test_tipo_pelo_conteudo():
    assert tipo_da_imagem(b"\xff\xd8\xff\xe0") == ".jpg"
    assert tipo_da_imagem(b"\x89PNG\r\n\x1a\n") == ".png"
    assert tipo_da_imagem(b"RIFF\x00\x00\x00\x00WEBP") == ".webp"
    assert tipo_da_imagem(b"\x00\x00\x00\x18ftypheic") == ".heic"
    assert tipo_da_imagem(b"\x00\x00\x00\x18ftypmif1") == ".heic"
    assert tipo_da_imagem(b"\x00\x00\x00\x18ftypisom") is None   # é vídeo
    assert tipo_da_imagem(b"GIF89a") is None
    assert tipo_da_imagem(b"<svg") is None


def test_nome_repetido_nao_sobrescreve(srv, prj):
    assert _enviar(srv, _jpg(cor=(250, 0, 0)), nome="igual.jpg")[1]["arquivo"] == "fotos/igual.jpg"
    assert _enviar(srv, _jpg(cor=(0, 250, 0)), nome="igual.jpg")[1]["arquivo"] == "fotos/igual-2.jpg"
    assert _enviar(srv, _jpg(), nome="azul.jpg")[1]["arquivo"] == "fotos/azul-2.jpg"   # a que o projeto usa fica
    with Image.open(os.path.join(prj, "fotos", "igual.jpg")) as img:
        assert img.getpixel((5, 5))[0] > 200
    with Image.open(os.path.join(prj, "fotos", "azul.jpg")) as img:
        assert img.getpixel((5, 5))[2] > 200


def test_exif_aplicado(srv, prj):
    exif = Image.Exif()
    exif[0x0112] = 6          # orientação: girar 90° pra ficar em pé
    status, dados = _enviar(srv, _jpg(tam=(60, 40), exif=exif.tobytes()), nome="deitada.jpg")
    assert status == 200
    with Image.open(os.path.join(prj, dados["arquivo"])) as img:
        assert img.size == (40, 60)


def test_pasta_fotos_que_e_atalho_400_e_nada_fora(srv, prj, tmp_path):
    fora = tmp_path / "fora"
    fora.mkdir()
    real = os.path.join(prj, "fotos")
    os.rename(real, os.path.join(prj, "fotos-de-verdade"))
    os.symlink(str(fora), real)
    status, dados = _enviar(srv, _jpg())
    assert status == 400 and dados["erro"] == "arquivo"
    assert os.listdir(str(fora)) == []


def test_rota_que_nao_existe_404(srv):
    status, _ = pedido(srv, "POST", "/api/outra", b"x", {CABECALHO_SEGREDO: srv.segredo})
    assert status == 404


# ---------------------------------------------------------------- recorte

def _dubla_recorte(monkeypatch, tem_pessoa=True):
    chamadas = []

    def recorte(pasta, arquivo):
        chamadas.append(arquivo)
        if not tem_pessoa:
            return None
        rel = "fotos/.analise/%s.recorte.png" % os.path.basename(arquivo)
        os.makedirs(os.path.join(pasta, "fotos", ".analise"), exist_ok=True)
        Image.new("RGBA", (10, 10), (0, 0, 0, 255)).save(os.path.join(pasta, rel))
        return rel
    monkeypatch.setattr(foto, "recorte", recorte)
    return chamadas


def _recortar(srv, arquivo):
    return pedido(srv, "POST", "/api/recorte", {"arquivo": arquivo}, {CABECALHO_SEGREDO: srv.segredo})


def test_recorte_pela_rota(srv, prj, monkeypatch):
    chamadas = _dubla_recorte(monkeypatch)
    status, dados = _recortar(srv, "fotos/azul.jpg")
    assert status == 200
    assert dados == {"arquivo": "fotos/azul.jpg", "recorte": "fotos/.analise/azul.jpg.recorte.png",
                     "tem_pessoa": True}
    assert chamadas == ["fotos/azul.jpg"]


def test_recorte_sem_pessoa(srv, monkeypatch):
    _dubla_recorte(monkeypatch, tem_pessoa=False)
    status, dados = _recortar(srv, "fotos/azul.jpg")
    assert status == 200 and dados["tem_pessoa"] is False and dados["recorte"] is None


@pytest.mark.parametrize("arquivo", ["../fora.jpg", "fotos/../projeto.json", "/etc/passwd", "fotos/nao.jpg",
                                     "projeto.json", "fotos/.analise/azul.jpg.json", None, 3, "fotos/atalho.jpg"])
def test_recorte_recusa_o_que_nao_e_foto_do_projeto(srv, prj, tmp_path, monkeypatch, arquivo):
    chamadas = _dubla_recorte(monkeypatch)
    fora = tmp_path / "fora.jpg"
    Image.new("RGB", (4, 4)).save(str(fora))
    os.symlink(str(fora), os.path.join(prj, "fotos", "atalho.jpg"))
    status, dados = _recortar(srv, arquivo)
    assert status == 400 and dados["erro"] == "arquivo"
    assert chamadas == []


def test_recorte_sem_segredo_403(srv, monkeypatch):
    chamadas = _dubla_recorte(monkeypatch)
    status, _ = pedido(srv, "POST", "/api/recorte", {"arquivo": "fotos/azul.jpg"})
    assert status == 403 and chamadas == []


def test_recorte_com_erro_do_modelo_vira_frase(srv, monkeypatch):
    def quebra(pasta, arquivo):
        raise foto.ErroFoto("não consegui baixar o modelo")
    monkeypatch.setattr(foto, "recorte", quebra)
    status, dados = _recortar(srv, "fotos/azul.jpg")
    assert status == 400 and dados == {"erro": "foto", "msg": "não consegui baixar o modelo"}
