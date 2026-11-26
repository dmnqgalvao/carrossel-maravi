"""Um projeto (que pode ter vindo de outra pessoa) só escreve, apaga e desenha o que está dentro da pasta dele.

Cada teste monta a vítima dentro da pasta temporária do teste, fora da pasta do projeto.
"""

import json
import os

import pytest
from PIL import Image

from motor import foto, marca, previa, projeto, render
from motor.marca import ErroMarca
from motor.projeto import ErroProjeto
from motor.render import ErroRender

VERMELHO = (255, 0, 0)


@pytest.fixture(autouse=True)
def _dados(dados):
    return dados


def _gravar_cru(pasta, cards, marca_=None):
    """projeto.json escrito à mão, sem passar pela validação (como chegaria de outra pessoa)."""
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    with open(os.path.join(pasta, "projeto.json"), "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "nome": "x", "marca": marca_ or {}, "cards": cards}, f)


def _card(id="c1", pecas=None, fundo=None):
    return {"id": id, "papel": "meio", "pecas": pecas or [], "fundo": fundo or {"tipo": "cor", "cor": "#336699"}}


def _vitima(caminho, conteudo=b"VITIMA"):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(conteudo)
    return caminho


def _ler(caminho):
    with open(caminho, "rb") as f:
        return f.read()


# ---------------------------------------------------------------- o ajudante comum

def test_dentro_resolve_links_e_ponto_ponto(tmp_path):
    from motor import dentro
    base = tmp_path / "prj"
    (base / "fotos").mkdir(parents=True)
    (tmp_path / "fora").mkdir()
    os.symlink(str(tmp_path / "fora"), str(base / "link"))
    assert dentro(str(base / "fotos" / "x.jpg"), str(base))
    assert dentro(str(base), str(base))
    assert not dentro(str(base / ".." / "fora" / "x.jpg"), str(base))
    assert not dentro(str(base / "link" / "x.jpg"), str(base))
    assert not dentro(str(tmp_path / "prj-irmao"), str(base))


# ---------------------------------------------------------------- C1: id de card vira nome de arquivo

@pytest.mark.parametrize("id_ruim", ["../../fora/vitima", "../fotos/capa", "c1\\", "a/b", "", "x" * 41, "olá", "folha"])
def test_id_de_card_fora_do_padrao_e_recusado(id_ruim):
    erros = projeto.validar({"versao": 1, "nome": "x", "cards": [_card(id_ruim)]})
    assert any(e.startswith("cards[0].id:") for e in erros), erros


@pytest.mark.parametrize("id_ruim", ["../p", "p 1", "p/1", "x" * 41])
def test_id_de_peca_fora_do_padrao_e_recusado(id_ruim):
    peca = {"id": id_ruim, "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 10, "a": 10}
    erros = projeto.validar({"versao": 1, "nome": "x", "cards": [_card(pecas=[peca])]})
    assert any(e.startswith("cards[0].pecas[0].id:") for e in erros), erros


def test_ids_comuns_passam():
    pecas = [{"id": i, "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 10, "a": 10}
             for i in ("p1", "P_2", "titulo-capa", "x" * 40)]
    assert projeto.validar({"versao": 1, "nome": "x", "cards": [_card("c1", pecas), _card("capa_2-B")]}) == []


def test_folha_so_e_reservada_pra_card():
    peca = {"id": "folha", "tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 10, "a": 10}
    assert projeto.validar({"versao": 1, "nome": "x", "cards": [_card(pecas=[peca])]}) == []


@pytest.mark.navegador
def test_previa_nao_sobrescreve_jpg_fora_do_projeto(tmp_path):
    """A reprodução do revisor: card com id ../../fora/vitima fazia `cm previa` trocar um JPG de fora."""
    pasta = str(tmp_path / "prj")
    vitima = _vitima(str(tmp_path / "fora" / "vitima.jpg"))
    capa = _vitima(os.path.join(pasta, "fotos", "capa.jpg"), b"FOTO DA CAPA")
    _gravar_cru(pasta, [_card("../../fora/vitima"), _card("../fotos/capa")])
    with pytest.raises(ErroProjeto) as e:
        previa.gerar(pasta)
    assert "cards[0].id" in str(e.value) and "cards[1].id" in str(e.value)
    assert _ler(vitima) == b"VITIMA"
    assert _ler(capa) == b"FOTO DA CAPA"


# ---------------------------------------------------------------- C2: pastas de saída que apontam pra fora

@pytest.mark.navegador
def test_previa_nao_apaga_pasta_pra_onde_previa_aponta(tmp_path):
    """A reprodução do revisor: com previa/ sendo link pra outra pasta, `cm previa` apagava o que estava lá."""
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1")]})
    fora = tmp_path / "fora"
    nomes = ["a.txt", "b.jpg", "c.png", "d.json"]
    for n in nomes:
        _vitima(str(fora / n))
    os.symlink(str(fora), os.path.join(pasta, "previa"))
    with pytest.raises(ErroRender) as e:
        previa.gerar(pasta)
    assert "previa" in str(e.value)
    assert sorted(os.listdir(str(fora))) == nomes
    assert all(_ler(str(fora / n)) == b"VITIMA" for n in nomes)


@pytest.mark.navegador
def test_previa_apaga_so_os_jpg_que_ela_mesma_cria(tmp_path):
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1"), _card("c2")]})
    previa.gerar(pasta)
    _vitima(os.path.join(pasta, "previa", "anotacoes.txt"))
    _vitima(os.path.join(pasta, "previa", "pasta", "x.jpg"))
    projeto.remover_card(pasta, "c2")
    previa.gerar(pasta)
    assert sorted(os.listdir(os.path.join(pasta, "previa"))) == ["anotacoes.txt", "c1.jpg", "folha.jpg", "pasta"]


@pytest.mark.navegador
def test_previa_nao_escreve_atraves_de_link_no_lugar_do_jpg(tmp_path):
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1")]})
    vitima = _vitima(str(tmp_path / "fora" / "vitima.jpg"))
    os.makedirs(os.path.join(pasta, "previa"))
    os.symlink(vitima, os.path.join(pasta, "previa", "c1.jpg"))
    os.symlink(vitima, os.path.join(pasta, "previa", "folha.jpg"))
    previa.gerar(pasta)
    assert _ler(vitima) == b"VITIMA"
    assert not os.path.islink(os.path.join(pasta, "previa", "c1.jpg"))


@pytest.mark.navegador
def test_exportar_nao_apaga_nem_escreve_fora_do_projeto(tmp_path):
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1")]})
    fora = tmp_path / "fora"
    _vitima(str(fora / "01.png"))
    _vitima(str(fora / "02.png"))
    os.symlink(str(fora), os.path.join(pasta, "exportados"))
    with pytest.raises(ErroRender) as e:
        render.png(pasta)
    assert "exportados" in str(e.value)
    assert sorted(os.listdir(str(fora))) == ["01.png", "02.png"]
    assert _ler(str(fora / "01.png")) == b"VITIMA"


@pytest.mark.navegador
def test_exportar_nao_escreve_atraves_de_link_no_lugar_do_png(tmp_path):
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1")]})
    vitima = _vitima(str(tmp_path / "fora" / "vitima.png"))
    os.makedirs(os.path.join(pasta, "exportados"), exist_ok=True)
    os.symlink(vitima, os.path.join(pasta, "exportados", "01.png"))
    (saida,) = render.png(pasta)
    assert _ler(vitima) == b"VITIMA"
    assert not os.path.islink(saida) and Image.open(saida).size == (1080, 1350)


def _analise_falsa(img):
    return {"l": img.width, "a": img.height, "lum_media": 0.5, "pessoa": None, "rosto": None, "calma": []}


def test_analise_nao_escreve_em_analise_que_aponta_pra_fora(tmp_path, monkeypatch):
    monkeypatch.setattr(foto, "_analise_automatica", _analise_falsa)
    pasta = str(tmp_path / "prj")
    _gravar_cru(pasta, [])
    Image.new("RGB", (40, 50), VERMELHO).save(os.path.join(pasta, "fotos", "a.jpg"))
    fora = tmp_path / "fora"
    fora.mkdir()
    os.symlink(str(fora), os.path.join(pasta, "fotos", ".analise"))
    with pytest.raises(foto.ErroFoto) as e:
        foto.analisar(pasta, "a.jpg")
    assert ".analise" in str(e.value)
    with pytest.raises(foto.ErroFoto):
        foto.conferencia(pasta)
    assert os.listdir(str(fora)) == []


def test_analise_nao_escreve_atraves_de_link_no_lugar_do_json(tmp_path, monkeypatch):
    monkeypatch.setattr(foto, "_analise_automatica", _analise_falsa)
    pasta = str(tmp_path / "prj")
    _gravar_cru(pasta, [])
    Image.new("RGB", (40, 50), VERMELHO).save(os.path.join(pasta, "fotos", "a.jpg"))
    vitima = _vitima(str(tmp_path / "fora" / "vitima.json"))
    os.makedirs(os.path.join(pasta, "fotos", ".analise"))
    os.symlink(vitima, os.path.join(pasta, "fotos", ".analise", "a.jpg.json.tmp"))
    os.symlink(vitima, os.path.join(pasta, "fotos", ".analise", "a.jpg.json"))
    foto.analisar(pasta, "a.jpg")
    assert _ler(vitima) == b"VITIMA"


def test_marca_aplicar_recusa_marca_que_aponta_pra_fora(tmp_path):
    marca.salvar(marca.completar({"nome": "Teste"}))
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": []})
    fora = tmp_path / "fora"
    _vitima(str(fora / "guardado.txt"))
    os.symlink(str(fora), os.path.join(pasta, "marca"))
    with pytest.raises(ErroMarca) as e:
        marca.aplicar(pasta, "Teste")
    assert "marca" in str(e.value)
    assert os.listdir(str(fora)) == ["guardado.txt"]


# ---------------------------------------------------------------- I5: só se desenha o que está dentro do projeto

@pytest.mark.parametrize("arquivo", ["/tmp/x.jpg", "C:\\fotos\\x.jpg", "c:/x.jpg", "\\\\host\\share\\x.png",
                                     "//host/share/x.png", "../fora/x.jpg", "fotos/../../x.jpg", "fotos\\..\\..\\x.jpg"])
def test_arquivo_absoluto_ou_com_ponto_ponto_e_recusado(arquivo):
    foto_ = {"id": "p1", "tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": arquivo}
    recorte = dict(foto_, id="p2", tipo="recorte")
    desenho = dict(foto_, id="p3", tipo="desenho")
    cards = [_card("c1", [foto_, recorte, desenho], fundo={"tipo": "foto", "arquivo": arquivo})]
    erros = projeto.validar({"versao": 1, "nome": "x", "cards": cards})
    for campo in ("cards[0].fundo.arquivo", "cards[0].pecas[0].arquivo", "cards[0].pecas[1].arquivo",
                  "cards[0].pecas[2].arquivo"):
        assert any(e.startswith(campo + ":") for e in erros), (campo, erros)


def test_arquivo_relativo_comum_passa():
    foto_ = {"id": "p1", "tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "fotos/foto ação..jpg"}
    logo = {"id": "p2", "tipo": "desenho", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "marca/logo.png"}
    assert projeto.validar({"versao": 1, "nome": "x", "cards": [_card("c1", [foto_, logo])]}) == []


@pytest.mark.navegador
def test_foto_com_caminho_absoluto_de_fora_nao_e_desenhada(tmp_path):
    """A reprodução do revisor: peça foto com caminho absoluto pra uma imagem fora do projeto."""
    segredo = str(tmp_path / "fora" / "segredo.png")
    os.makedirs(os.path.dirname(segredo))
    Image.new("RGB", (50, 50), VERMELHO).save(segredo)
    pasta = str(tmp_path / "prj")
    peca = {"id": "p1", "tipo": "foto", "x": 0, "y": 0, "l": 1080, "a": 1350, "arquivo": segredo}
    _gravar_cru(pasta, [_card("c1", [peca])])
    with pytest.raises(ErroProjeto) as e:
        render.png(pasta)
    assert "cards[0].pecas[0].arquivo" in str(e.value)
    assert not os.path.exists(os.path.join(pasta, "exportados"))


@pytest.mark.navegador
def test_link_em_fotos_pra_fora_e_cortado_no_navegador(tmp_path):
    """Caminho relativo que passa na validação, mas é link pra fora: a rota corta e o erro diz o arquivo."""
    segredo = str(tmp_path / "fora" / "segredo.png")
    os.makedirs(os.path.dirname(segredo))
    Image.new("RGB", (50, 50), VERMELHO).save(segredo)
    pasta = str(tmp_path / "prj")
    peca = {"id": "p1", "tipo": "foto", "x": 0, "y": 0, "l": 1080, "a": 1350, "arquivo": "fotos/link.png"}
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1", [peca])]})
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    os.symlink(segredo, os.path.join(pasta, "fotos", "link.png"))
    with render.Sessao(pasta) as s:
        with pytest.raises(ErroRender) as e:
            s.png(str(tmp_path / "saida"))
        assert "fotos/link.png" in str(e.value)
        assert s.rede["bloqueados"] >= 1
    assert not os.path.exists(str(tmp_path / "saida" / "01.png"))


@pytest.mark.navegador
def test_desenho_com_link_pra_fora_nao_aparece(tmp_path):
    """Imagem dentro do svg de um desenho, por um link do projeto que aponta pra fora: não carrega."""
    segredo = str(tmp_path / "fora" / "segredo.png")
    os.makedirs(os.path.dirname(segredo))
    Image.new("RGB", (50, 50), VERMELHO).save(segredo)
    pasta = str(tmp_path / "prj")
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400"><image href="fotos/link.png" '
           'width="400" height="400" preserveAspectRatio="none"/></svg>')
    peca = {"id": "p1", "tipo": "desenho", "x": 100, "y": 100, "l": 400, "a": 400, "svg": svg}
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1", [peca], {"tipo": "cor", "cor": "#ffffff"})]})
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    os.symlink(segredo, os.path.join(pasta, "fotos", "link.png"))
    with render.Sessao(pasta) as s:
        (saida,) = s.png(str(tmp_path / "saida"))
        assert s.rede["bloqueados"] >= 1
    with Image.open(saida) as im:
        px = im.convert("RGB").getpixel((300, 300))
    assert not (px[0] > 200 and px[1] < 60 and px[2] < 60), px


@pytest.mark.navegador
def test_svg_sem_atributo_style(tmp_path):
    """O atributo style sai inteiro do svg (fecha o image-set() e qualquer outro jeito de carregar por CSS)."""
    pasta = str(tmp_path / "prj")
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10" style="background:red">'
           '<rect width="10" height="10" fill="#00ff00" style="fill:#0000ff"/></svg>')
    peca = {"id": "p1", "tipo": "desenho", "x": 100, "y": 100, "l": 400, "a": 400, "svg": svg}
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1", [peca], {"tipo": "cor", "cor": "#ffffff"})]})
    with render.Sessao(pasta) as s:
        n = s._pagina().evaluate("() => document.querySelectorAll('.peca[data-id=\"p1\"] [style]').length")
        (saida,) = s.png(str(tmp_path / "saida"))
    assert n == 0
    with Image.open(saida) as im:
        px = im.convert("RGB").getpixel((300, 300))
    assert px[1] > 200 and px[2] < 60, px  # a cor do atributo fill, não a do style


@pytest.mark.navegador
def test_paginas_e_fontes_do_plugin_continuam_liberadas(tmp_path):
    """A página, o card.js, o card.css e as fontes (do plugin e da pessoa) passam pela rota."""
    pasta = str(tmp_path / "prj")
    marca_ = {"fontes": {"grita": {"familia": "Archivo Black", "peso": 400}}}
    texto = {"id": "p1", "tipo": "texto", "x": 108, "y": 108, "l": 800, "tam": 80, "papel": "titulo",
             "trechos": [{"t": "oi", "voz": "grita"}]}
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "marca": marca_, "cards": [_card("c1", [texto])]})
    with render.Sessao(pasta) as s:
        s.png(str(tmp_path / "saida"))
        assert s.rede["bloqueados"] == 0
        assert s.rede["liberados"] >= 4


# ---------------------------------------------------------------- resíduos fechados antes de publicar

def test_foto_que_e_link_pra_fora_nao_e_analisada_nem_recortada(tmp_path, monkeypatch):
    """Um atalho de arquivo dentro de fotos/ apontando pra fora era lido pela análise e pelo recorte."""
    monkeypatch.setattr(foto, "_analise_automatica", _analise_falsa)
    pasta = str(tmp_path / "prj")
    _gravar_cru(pasta, [])
    fora = str(tmp_path / "fora" / "segredo.jpg")
    os.makedirs(os.path.dirname(fora))
    Image.new("RGB", (40, 50), VERMELHO).save(fora)
    os.symlink(fora, os.path.join(pasta, "fotos", "a.jpg"))
    with pytest.raises(foto.ErroFoto) as e:
        foto.analisar(pasta, "a.jpg")
    assert "atalho" in str(e.value)
    with pytest.raises(foto.ErroFoto):
        foto.recorte(pasta, "a.jpg")
    assert not os.path.exists(os.path.join(pasta, "fotos", ".analise", "a.jpg.json"))


def test_marca_aplicar_nao_copia_link_dos_elementos(tmp_path):
    marca.salvar(marca.completar({"nome": "Teste"}))
    elementos = os.path.join(marca._pasta("Teste"), "elementos")
    os.makedirs(elementos, exist_ok=True)
    Image.new("RGBA", (10, 10), (0, 0, 0, 0)).save(os.path.join(elementos, "ok.png"))
    fora = _vitima(str(tmp_path / "fora" / "segredo.png"))
    os.symlink(fora, os.path.join(elementos, "link.png"))
    os.symlink(os.path.dirname(fora), os.path.join(elementos, "pasta-link"))
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": []})
    marca.aplicar(pasta, "Teste")
    assert os.listdir(os.path.join(pasta, "marca", "elementos")) == ["ok.png"]


@pytest.mark.parametrize("id_ruim", ["c1\n", "c1\r\n", "\nc1"])
def test_id_com_quebra_de_linha_e_recusado(id_ruim):
    erros = projeto.validar({"versao": 1, "nome": "x", "cards": [_card(id_ruim)]})
    assert any(e.startswith("cards[0].id:") for e in erros), erros


@pytest.mark.parametrize("par", [("c1", "C1"), ("Capa", "capa")])
def test_ids_de_card_que_so_diferem_na_caixa_sao_repetidos(par):
    """No macOS e no Windows `C1.jpg` e `c1.jpg` são o mesmo arquivo da prévia."""
    erros = projeto.validar({"versao": 1, "nome": "x", "cards": [_card(par[0]), _card(par[1])]})
    assert any("repetido" in e for e in erros), erros


@pytest.mark.parametrize("id_ruim", ["Folha", "FOLHA"])
def test_folha_e_reservada_em_qualquer_caixa(id_ruim):
    erros = projeto.validar({"versao": 1, "nome": "x", "cards": [_card(id_ruim)]})
    assert any("reservado" in e for e in erros), erros


@pytest.mark.parametrize("arquivo", ["http://exemplo.com/x.jpg", "file:fotos/x.jpg", "data:image/png;base64,AAAA",
                                     "fotos/a:b.jpg"])
def test_arquivo_com_esquema_de_url_e_recusado(arquivo):
    peca = {"id": "p1", "tipo": "foto", "arquivo": arquivo, "x": 0, "y": 0, "l": 10, "a": 10}
    erros = projeto.validar({"versao": 1, "nome": "x", "cards": [_card(pecas=[peca])]})
    assert any("arquivo" in e for e in erros), erros


@pytest.mark.parametrize("nome", ["previa", "exportados"])
def test_pasta_de_saida_que_e_link_pra_dentro_do_projeto_e_recusada(tmp_path, nome):
    """`previa -> fotos` passava na conferência (fica dentro do projeto) e a limpeza apagava as fotos de origem."""
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "x", "cards": [_card("c1")]})
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    Image.new("RGB", (40, 50), VERMELHO).save(os.path.join(pasta, "fotos", "c9.jpg"))
    os.symlink(os.path.join(pasta, "fotos"), os.path.join(pasta, nome))
    with pytest.raises(ErroRender) as e:
        render.pasta_de_saida(pasta, nome)
    assert "atalho" in str(e.value)
    assert os.listdir(os.path.join(pasta, "fotos")) == ["c9.jpg"]
