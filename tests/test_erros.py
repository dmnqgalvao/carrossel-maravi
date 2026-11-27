"""Códigos de saída e erros: 0 ok, 1 erro de design no conferir, 2 erro do domínio, 3 fonte faltando,
70 defeito do plugin (uma linha simples; traceback só com CARROSSEL_MARAVI_DEBUG=1)."""

import json
import os
import subprocess
import sys

import pytest
from PIL import Image

from motor import cli, foto, projeto, referencia, render
from motor.foto import ErroFoto
from motor.marca import ErroMarca
from motor.referencia import ErroReferencia
from motor.render import ErroFonteFaltando, ErroRender

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")
MARCA_QUEBRADA = {"fontes": {"grita": "Arial"}}   # a fonte precisa ser {familia, peso}


@pytest.fixture(autouse=True)
def _dados(dados):
    return dados


def _cli(*args, **env):
    e = dict(os.environ)
    e.update(env)
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, encoding="utf-8", env=e)


def _cru(pasta, cards=(), marca_=None):
    os.makedirs(os.path.join(pasta, "fotos"), exist_ok=True)
    with open(os.path.join(pasta, "projeto.json"), "w", encoding="utf-8") as f:
        json.dump({"versao": 1, "nome": "x", "marca": marca_ or {}, "cards": list(cards)}, f)
    return pasta


def _card(pecas=()):
    return {"id": "c1", "papel": "meio", "pecas": list(pecas), "fundo": {"tipo": "cor", "cor": "#336699"}}


# ---------------------------------------------------------------- marca do projeto malformada

@pytest.mark.parametrize("comando", [("medir",), ("exportar", "png"), ("previa",), ("conferir",),
                                     ("fonte", "conferir")])
def test_marca_quebrada_no_projeto_sai_com_2_sem_traceback(tmp_path, comando):
    """A reprodução do revisor: marca malformada dava AttributeError com traceback e código 1."""
    pasta = _cru(str(tmp_path / "prj"), [_card()], MARCA_QUEBRADA)
    args = list(comando)
    args.insert(2 if comando[0] == "fonte" else 1, pasta)
    r = _cli(*args)
    assert r.returncode == 2, (r.returncode, r.stderr)
    assert "Traceback" not in r.stderr
    assert "fontes.grita" in r.stderr and "marca" in r.stderr


def test_sessao_valida_a_marca(tmp_path):
    pasta = _cru(str(tmp_path / "prj"), [_card()], MARCA_QUEBRADA)
    with pytest.raises(ErroMarca):
        with render.Sessao(pasta):
            pass


# ---------------------------------------------------------------- 3 = fonte faltando, nos dois caminhos

def test_fonte_conferir_com_fonte_faltando_sai_com_3(tmp_path):
    marca_ = {"fontes": {"grita": {"familia": "Fonte Que Nao Existe", "peso": 700}}}
    pasta = _cru(str(tmp_path / "prj"), [_card()], marca_)
    r = _cli("fonte", "conferir", pasta)
    assert r.returncode == 3 and "Fonte Que Nao Existe" in r.stderr


@pytest.mark.navegador
def test_fonte_do_sistema_que_o_navegador_nao_carrega_da_erro(tmp_path, monkeypatch):
    """Família que o índice diz instalada, mas que o navegador não acha: antes caía em sans-serif calada."""
    from motor import fontes
    original = fontes.achar

    def achar(familia):
        if familia == "Fonte Fantasma":
            return [{"arquivo": "/nao/existe.ttf", "peso_min": 400, "peso_max": 400, "italico": False, "sistema": True}]
        return original(familia)
    monkeypatch.setattr(fontes, "achar", achar)
    texto = {"id": "p1", "tipo": "texto", "x": 108, "y": 108, "l": 800, "tam": 80, "papel": "titulo",
             "trechos": [{"t": "oi", "voz": "grita"}]}
    marca_ = {"fontes": {"grita": {"familia": "Fonte Fantasma", "peso": 400}}}
    pasta = _cru(str(tmp_path / "prj"), [_card([texto])], marca_)
    with pytest.raises(ErroFonteFaltando) as e:
        render.png(pasta)
    assert "Fonte Fantasma" in str(e.value)


@pytest.mark.navegador
def test_fontes_que_carregam_passam_na_conferencia(tmp_path):
    from motor import fontes
    texto = {"id": "p1", "tipo": "texto", "x": 108, "y": 108, "l": 800, "tam": 80, "papel": "titulo",
             "trechos": [{"t": "oi", "voz": "grita"}, {"t": " tudo", "voz": "conversa"}]}
    # uma fonte do sistema de verdade, quando esta máquina tem (no Mac, a Helvetica)
    sistema = next((f for f in ("Helvetica", "Arial", "DejaVu Sans")
                    if any(a["sistema"] for a in fontes.achar(f))), "Work Sans")
    marca_ = {"fontes": {"grita": {"familia": "Archivo Black", "peso": 400},
                         "conversa": {"familia": sistema, "peso": 400}}}
    pasta = _cru(str(tmp_path / "prj"), [_card([texto])], marca_)
    (saida,) = render.png(pasta)
    assert os.path.exists(saida)


# ---------------------------------------------------------------- 70 = defeito do plugin

def test_erro_inesperado_sai_com_70_numa_linha(tmp_path, monkeypatch, capsys):
    pasta = projeto.novo(str(tmp_path), "x")

    def quebra(_):
        raise KeyError("chave que ninguém esperava")
    monkeypatch.setattr(projeto, "resumo", quebra)
    monkeypatch.delenv("CARROSSEL_MARAVI_DEBUG", raising=False)
    assert cli.main(["resumo", pasta]) == 70
    err = capsys.readouterr().err
    assert "Traceback" not in err
    assert err.strip().splitlines() == ["deu um erro inesperado no plugin: KeyError: 'chave que ninguém esperava'"]


def test_erro_inesperado_com_debug_mostra_o_traceback(tmp_path, monkeypatch, capsys):
    pasta = projeto.novo(str(tmp_path), "x")

    def quebra(_):
        raise RuntimeError("defeito\nem duas linhas")
    monkeypatch.setattr(projeto, "resumo", quebra)
    monkeypatch.setenv("CARROSSEL_MARAVI_DEBUG", "1")
    assert cli.main(["resumo", pasta]) == 70
    err = capsys.readouterr().err
    assert "Traceback" in err and err.strip().splitlines()[-1] == \
        "deu um erro inesperado no plugin: RuntimeError: defeito"


# ---------------------------------------------------------------- erros esperados viram erro do domínio

def test_cm_fotos_em_pasta_que_nao_e_projeto(tmp_path):
    r = _cli("fotos", str(tmp_path))
    assert r.returncode == 2 and "projeto.json" in r.stderr and r.stdout == ""


def test_pagina_danificada_da_referencia_vira_erro_de_referencia(tmp_path, monkeypatch):
    import pymupdf
    pdf = str(tmp_path / "ref.pdf")
    doc = pymupdf.open()
    doc.new_page(width=200, height=250)
    doc.save(pdf)
    doc.close()

    def quebra(doc_, numero):
        raise RuntimeError("code=7: cannot find page tree")
    monkeypatch.setattr(referencia, "_pagina_pdf", quebra)
    with pytest.raises(ErroReferencia) as e:
        referencia.guardar("Loja", [pdf])
    assert "página 1" in str(e.value) and "ref.pdf" in str(e.value)


def test_erro_do_onnxruntime_vira_erro_de_foto(tmp_path, monkeypatch):
    class Quebrado:
        def run(self, *a, **k):
            raise RuntimeError("[ONNXRuntimeError] : 6 : RUNTIME_EXCEPTION")
    monkeypatch.setattr(foto, "_modelo", lambda: Quebrado())
    pasta = projeto.novo(str(tmp_path), "x")
    Image.new("RGB", (60, 80), (10, 20, 30)).save(os.path.join(pasta, "fotos", "a.jpg"))
    with pytest.raises(ErroFoto) as e:
        foto.analisar(pasta, "a.jpg")
    assert "a.jpg" in str(e.value)


def test_disco_cheio_no_recorte_vira_erro_de_foto(tmp_path, monkeypatch):
    import numpy as np
    pasta = projeto.novo(str(tmp_path), "x")
    Image.new("RGB", (60, 80), (10, 20, 30)).save(os.path.join(pasta, "fotos", "a.jpg"))
    monkeypatch.setattr(foto, "_mascara", lambda img: np.ones((80, 64), np.float32))

    def cheio(caminho, gravar):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(foto, "gravar_por_troca", cheio)
    with pytest.raises(ErroFoto) as e:
        foto.recorte(pasta, "a.jpg")
    assert "a.jpg" in str(e.value)


@pytest.mark.navegador
def test_falha_ao_tirar_a_imagem_vira_erro_de_render(tmp_path, monkeypatch):
    pasta = _cru(str(tmp_path / "prj"), [_card()])

    class CardQuebrado:
        def screenshot(self, **k):
            raise RuntimeError("Target page, context or browser has been closed")
    monkeypatch.setattr(render.Sessao, "_card", lambda self, pagina, card_id: CardQuebrado())
    with pytest.raises(ErroRender) as e:
        render.png(pasta)
    assert "c1" in str(e.value)


@pytest.mark.navegador
def test_falha_ao_medir_vira_erro_de_render(tmp_path):
    pasta = _cru(str(tmp_path / "prj"), [_card()])
    with render.Sessao(pasta) as s:
        s._pagina().evaluate("() => { CM.medidas = () => { throw new Error('quebrou'); }; }")
        with pytest.raises(ErroRender) as e:
            s.medir()
    assert "medir" in str(e.value)
