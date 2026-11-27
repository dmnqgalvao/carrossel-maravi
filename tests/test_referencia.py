import json
import os
import re
import subprocess
import sys

import pymupdf
import pytest
from PIL import Image

from motor import marca, referencia
from motor.referencia import ErroReferencia

CLI = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "plugins", "carrossel-maravi", "skills", "desenhar", "motor", "cli.py")

PRETO, BRANCO = (0, 0, 0), (1, 1, 1)


def rodar(dados, *args):
    env = dict(os.environ, CARROSSEL_MARAVI_DADOS=dados)
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, encoding="utf-8", env=env)


def fazer_pdf(caminho, paginas, largura=810, altura=1012.5):
    """paginas: lista de listas de (texto, x, y, tamanho, cor, fonte)."""
    doc = pymupdf.open()
    for textos in paginas:
        pg = doc.new_page(width=largura, height=altura)
        for t in textos:
            texto, x, y, tam = t[:4]
            cor = t[4] if len(t) > 4 else PRETO
            fonte = t[5] if len(t) > 5 else "helv"
            pg.insert_text((x, y), texto, fontsize=tam, color=cor, fontname=fonte)
    doc.save(caminho)
    doc.close()
    return str(caminho)


def fazer_png(caminho, cor, tamanho=(600, 750)):
    Image.new("RGB", tamanho, cor).save(caminho)
    return str(caminho)


def ficha_dita(valor="regra"):
    """Uma ficha que passa no `--gravar` sem referência nenhuma: todo campo é `[dito]`."""
    from motor import ficha
    fechados = {"caixa do título": "normal", "cantos": "retos", "enfeite": "seco", "legibilidade": "escurecer",
                "película": "preta"}
    linhas = ["# Estilo de Loja Verde", "", "ficha: 2", ""]
    for secao in ficha.SECOES:
        linhas.append("## " + secao)
        linhas += ["- %s: %s [dito]" % (c, fechados.get(c, valor)) for c in ficha.CAMPOS[secao]]
        linhas.append("")
    return "\n".join(linhas)


def medidas(info):
    with open(os.path.join(info["pasta"], "medidas.json"), encoding="utf-8") as f:
        return json.load(f)


def test_guardar_pdf_gera_paginas_folhas_e_medidas(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("Primeira", 81, 200, 30)], [("Segunda", 81, 200, 30)], [("Terceira", 81, 200, 30)]])
    info = referencia.guardar("Loja Verde", [pdf])
    assert info["paginas"] == 3 and len(info["folhas"]) == 1
    assert info["pasta"] == os.path.join(dados, "marcas", "loja-verde", "referencias", "ref-1")
    nomes = sorted(os.listdir(os.path.join(info["pasta"], "paginas")))
    assert nomes == ["p001.jpg", "p002.jpg", "p003.jpg"]
    for n in nomes:
        with Image.open(os.path.join(info["pasta"], "paginas", n)) as im:
            assert im.size[0] == 540 and im.size[1] == 675
    assert os.path.basename(info["folhas"][0]) == "folha_001-003.jpg" and os.path.isfile(info["folhas"][0])
    m = medidas(info)
    assert len(m) == 3 and all(p["l"] == 1080 and p["a"] == 1350 for p in m)
    assert m[0]["textos"][0]["t"] == "Primeira"


def test_medidas_normalizam_pra_1080(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("Titulo", 81, 200, 30, (1, 0, 0))]])
    t = medidas(referencia.guardar("m", [pdf]))[0]["textos"][0]
    assert abs(t["tam"] - 40) <= 0.5
    assert abs(t["x"] - 81 * 1080 / 810) <= 1.5 and abs(t["l"] - t["l"]) == 0 and t["a"] > 0
    assert t["cor"] == "#ff0000" and t["fonte"] == "Helvetica"
    assert set(t) == {"t", "fonte", "tam", "cor", "x", "y", "l", "a"}


def test_texto_com_sombra_nao_duplica(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("Sombra", 81, 200, 30, PRETO), ("Sombra", 81, 200, 30, BRANCO)]])
    textos = medidas(referencia.guardar("m", [pdf]))[0]["textos"]
    assert len(textos) == 1 and textos[0]["cor"] == "#ffffff"


def test_texto_so_de_espaco_e_descartado(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("   ", 81, 200, 30), ("Oi", 81, 300, 30)]])
    assert [t["t"] for t in medidas(referencia.guardar("m", [pdf]))[0]["textos"]] == ["Oi"]


def test_resumo_conta_fontes_e_palavras(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [
        [("Um dois tres", 81, 200, 30), ("corpo de texto", 81, 300, 15, PRETO, "tiro")],
        [("um dois tres quatro cinco", 81, 200, 30)],
        [("so", 81, 200, 30)],
    ])
    r = referencia.guardar("m", [pdf])["resumo"]
    assert r["paginas"] == 3 and r["formatos"] == {"1080x1350": 3}
    assert r["palavras_por_pagina"] == {"mediana": 5, "min": 1, "max": 6}
    assert r["fontes"][0]["nome"] == "Helvetica" and r["fontes"][0]["tamanhos"][0] == 40
    assert [f["nome"] for f in r["fontes"]] == ["Helvetica", "Times-Roman"]
    assert r["fontes"][0]["letras"] > r["fontes"][1]["letras"]
    assert r["cores_texto"] == ["#000000"]
    assert r["cores_fundo"] and r["cores_fundo"][0] == "#ffffff"
    assert abs(r["margem_esquerda"] - 108) <= 2


def test_resumo_conta_palavras_como_o_resto_do_motor(dados, tmp_path):
    """Travessão, seta e vírgula soltos não são palavra: é a mesma conta do `resumo` e do A4."""
    from motor import projeto
    pdf = fazer_pdf(tmp_path / "a.pdf", [
        [("Um - dois", 81, 200, 30), ("-", 81, 300, 30), ("... 3 , fim", 81, 400, 30)],
    ])
    r = referencia.guardar("m", [pdf])["resumo"]
    assert r["palavras_por_pagina"] == {"mediana": 4, "min": 4, "max": 4}
    assert referencia._palavras({"textos": [{"t": "Um - dois"}, {"t": "-"}, {"t": "fim"}]}) == \
        sum(projeto.contar_palavras([t]) for t in ({"t": "Um - dois"}, {"t": "-"}, {"t": "fim"})) == 3
    # cada pedaço de texto do PDF é uma caixa: o fim de um não emenda no começo do outro
    assert referencia._palavras({"textos": [{"t": "fim"}, {"t": "começo"}]}) == 2


def test_guardar_imagens(dados, tmp_path):
    pasta = tmp_path / "prints"
    pasta.mkdir()
    fazer_png(pasta / "b.png", (200, 30, 40))
    fazer_png(pasta / "a.png", (200, 30, 40))
    (pasta / "notas.txt").write_text("nao e imagem")
    info = referencia.guardar("m", [str(pasta)])
    assert info["paginas"] == 2
    m = medidas(info)
    assert [p["textos"] for p in m] == [[], []] and m[0]["l"] == 1080 and m[0]["a"] == 1350
    r = info["resumo"]
    assert r["fontes"] == [] and r["cores_fundo"][0] == "#c81e28"
    assert r["formatos"] == {"1080x1350": 2}
    assert r["margem_esquerda"] is None and r["palavras_por_pagina"] == {"mediana": None, "min": None, "max": None}


def test_ordem_das_origens_e_numeracao(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("A", 81, 200, 30)], [("B", 81, 200, 30)]])
    png = fazer_png(tmp_path / "z.png", (10, 20, 30))
    info = referencia.guardar("m", [png, pdf])
    m = medidas(info)
    assert [p["textos"][0]["t"] if p["textos"] else None for p in m] == [None, "A", "B"]
    assert sorted(os.listdir(os.path.join(info["pasta"], "paginas"))) == ["p001.jpg", "p002.jpg", "p003.jpg"]


def test_rotulo_proximo_livre_e_substituicao(dados, tmp_path):
    pdf3 = fazer_pdf(tmp_path / "tres.pdf", [[("a", 81, 200, 30)]] * 3)
    pdf1 = fazer_pdf(tmp_path / "um.pdf", [[("a", 81, 200, 30)]])
    a = referencia.guardar("m", [pdf3])
    b = referencia.guardar("m", [pdf1])
    assert os.path.basename(a["pasta"]) == "ref-1" and os.path.basename(b["pasta"]) == "ref-2"
    c = referencia.guardar("m", [pdf1], rotulo="ref-1")
    assert c["pasta"] == a["pasta"] and c["paginas"] == 1
    assert os.listdir(os.path.join(c["pasta"], "paginas")) == ["p001.jpg"]
    assert [f for f in os.listdir(os.path.dirname(c["pasta"])) if f.startswith(".")] == []


def test_folha_tem_20_por_folha(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("a", 81, 200, 30)]] * 23)
    info = referencia.guardar("m", [pdf])
    assert [os.path.basename(f) for f in info["folhas"]] == ["folha_001-020.jpg", "folha_021-023.jpg"]
    with Image.open(info["folhas"][0]) as im:
        assert im.size[0] == 5 * (320 + 8) + 8


def test_limite_de_paginas_e_intervalo(dados, tmp_path):
    doc = pymupdf.open()
    for _ in range(601):
        doc.new_page(width=810, height=1012.5)
    doc.save(str(tmp_path / "grande.pdf"))
    doc.close()
    with pytest.raises(ErroReferencia, match="--paginas"):
        referencia.guardar("m", [str(tmp_path / "grande.pdf")])
    assert not os.path.exists(os.path.join(dados, "marcas", "m", "referencias"))  # nem chegou a renderizar
    info = referencia.guardar("m", [str(tmp_path / "grande.pdf")], paginas=(1, 5))
    assert info["paginas"] == 5
    info = referencia.guardar("m", [str(tmp_path / "grande.pdf")], paginas=(3, 7), rotulo="parte")
    assert sorted(os.listdir(os.path.join(info["pasta"], "paginas"))) == ["p003.jpg", "p004.jpg", "p005.jpg", "p006.jpg", "p007.jpg"]
    assert os.path.basename(info["folhas"][0]) == "folha_003-007.jpg"


def test_paginas_so_com_um_pdf(dados, tmp_path):
    a = fazer_pdf(tmp_path / "a.pdf", [[("a", 81, 200, 30)]] * 3)
    b = fazer_pdf(tmp_path / "b.pdf", [[("a", 81, 200, 30)]] * 3)
    with pytest.raises(ErroReferencia, match="--paginas"):
        referencia.guardar("m", [a, b], paginas=(1, 2))
    with pytest.raises(ErroReferencia, match="--paginas"):
        referencia.guardar("m", [fazer_png(tmp_path / "x.png", (1, 2, 3))], paginas=(1, 1))
    with pytest.raises(ErroReferencia, match="intervalo"):
        referencia.guardar("m", [a], paginas=(2, 9))


def test_estilo_grava_e_le(dados):
    assert referencia.estilo("Loja Verde") is None
    caminho = referencia.gravar_estilo("Loja Verde", ficha_dita())
    assert caminho == os.path.join(dados, "marcas", "loja-verde", "estilo.md")
    assert referencia.estilo("Loja Verde") == ficha_dita()
    referencia.gravar_estilo("Loja Verde", ficha_dita("novo"))
    assert referencia.estilo("loja verde") == ficha_dita("novo")
    with pytest.raises(ErroReferencia, match="ficha: 2"):          # texto livre não é mais gravado
        referencia.gravar_estilo("Loja Verde", "# Estilo\n\nregra")
    assert referencia.estilo("loja verde") == ficha_dita("novo")
    assert [f for f in os.listdir(os.path.dirname(caminho)) if f != "estilo.md"] == []


def test_listar(dados, tmp_path):
    assert referencia.listar("m") == []
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("a", 81, 200, 30)]] * 2)
    referencia.guardar("m", [pdf])
    referencia.guardar("m", [fazer_png(tmp_path / "x.png", (1, 2, 3))])
    assert referencia.listar("m") == [{"rotulo": "ref-1", "paginas": 2, "medidas_de_texto": True, "de": None},
                                      {"rotulo": "ref-2", "paginas": 1, "medidas_de_texto": False, "de": None}]


def test_guardar_grava_origem_json(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("a", 81, 200, 30)]] * 3)
    png = fazer_png(tmp_path / "001.png", (1, 2, 3))
    info = referencia.guardar("m", [png, pdf], proveniencia={"de": ["https://exemplo.com/a.jpg", str(pdf)],
                                                             "nomes": {png: "a.jpg"}})
    with open(os.path.join(info["pasta"], "origem.json"), encoding="utf-8") as f:
        o = json.load(f)
    assert set(o) == {"trazido_em", "de", "arquivos"} and len(o["trazido_em"]) == 10
    assert o["de"] == ["https://exemplo.com/a.jpg", str(pdf)]
    assert o["arquivos"] == [{"nome": "a.jpg", "paginas": [1, 1]}, {"nome": "a.pdf", "paginas": [2, 4]}]
    info = referencia.guardar("m", [pdf], paginas=(2, 3), proveniencia={"de": [str(pdf)]})
    with open(os.path.join(info["pasta"], "origem.json"), encoding="utf-8") as f:
        assert json.load(f)["arquivos"] == [{"nome": "a.pdf", "paginas": [2, 3]}]
    sem = referencia.guardar("m", [pdf])                          # sem proveniência: sem origem.json
    assert not os.path.exists(os.path.join(sem["pasta"], "origem.json"))


def test_listar_mostra_de_onde_veio(dados, tmp_path):
    png = fazer_png(tmp_path / "x.png", (1, 2, 3))
    referencia.guardar("m", [png], rotulo="post-1", proveniencia={"de": ["https://www.instagram.com/p/ABC123/"]})
    referencia.guardar("m", [png], rotulo="solto")
    os.makedirs(os.path.join(dados, "marcas", "m", "referencias", "quebrado"))
    with open(os.path.join(dados, "marcas", "m", "referencias", "quebrado", "medidas.json"), "w") as f:
        f.write("[]")
    with open(os.path.join(dados, "marcas", "m", "referencias", "quebrado", "origem.json"), "w") as f:
        f.write("{nao e json")
    assert [(r["rotulo"], r["de"]) for r in referencia.listar("m")] == [
        ("post-1", ["https://www.instagram.com/p/ABC123/"]), ("quebrado", None), ("solto", None)]
    r = rodar(dados, "referencia", "listar", "m")
    assert r.returncode == 0
    assert r.stdout.splitlines()[0] == "post-1: 1 páginas, só imagem, de https://www.instagram.com/p/ABC123/"
    assert r.stdout.splitlines()[2] == "solto: 1 páginas, só imagem"


def test_origem_inexistente_da_erro_claro(dados, tmp_path):
    with pytest.raises(ErroReferencia, match="nao-existe"):
        referencia.guardar("m", [str(tmp_path / "nao-existe.pdf")])
    (tmp_path / "vazia").mkdir()
    with pytest.raises(ErroReferencia, match="vazia"):
        referencia.guardar("m", [str(tmp_path / "vazia")])
    (tmp_path / "x.txt").write_text("oi")
    with pytest.raises(ErroReferencia, match="x.txt"):
        referencia.guardar("m", [str(tmp_path / "x.txt")])
    (tmp_path / "quebrado.png").write_text("nao e png")
    with pytest.raises(ErroReferencia, match="quebrado.png"):
        referencia.guardar("m", [str(tmp_path / "quebrado.png")])
    with pytest.raises(ErroReferencia):
        referencia.guardar("m", [])
    assert referencia.listar("m") == []
    assert os.listdir(os.path.join(dados, "marcas", "m", "referencias")) == []  # nada pela metade


def test_marca_nao_precisa_existir_e_a_identidade_vem_depois(dados, tmp_path):
    referencia.guardar("Nova", [fazer_png(tmp_path / "x.png", (1, 2, 3))])
    assert os.path.isfile(os.path.join(dados, "marcas", "nova", "referencias", "ref-1", "resumo.json"))
    marca.salvar(marca.completar({"nome": "Nova"}))
    assert marca.ler("Nova")["nome"] == "Nova"
    assert os.path.isdir(os.path.join(dados, "marcas", "nova", "referencias"))


def test_cli_guardar_listar_estilo(dados, tmp_path):
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("Oi mundo", 81, 200, 30)]] * 2)
    r = rodar(dados, "referencia", "guardar", "Loja Verde", pdf, "--rotulo", "feed")
    assert r.returncode == 0, r.stderr
    linhas = r.stdout.splitlines()
    assert linhas[0].endswith("folha_001-002.jpg") and os.path.isfile(linhas[0])
    assert "Helvetica" in r.stdout and "#000000" in r.stdout and "2" in r.stdout
    r = rodar(dados, "referencia", "guardar", "Loja Verde", pdf, "--json", "--paginas", "2-2")
    d = json.loads(r.stdout)
    assert d["paginas"] == 1 and d["resumo"]["paginas"] == 1 and d["pasta"].endswith("ref-1")
    r = rodar(dados, "referencia", "listar", "Loja Verde")
    assert r.returncode == 0 and "feed" in r.stdout and "ref-1" in r.stdout
    r = rodar(dados, "referencia", "estilo", "Loja Verde")          # marca sem estilo é uma resposta, não um erro
    assert r.returncode == 0 and r.stdout.strip() == "a marca não tem estilo aprendido" and r.stderr == ""
    md = tmp_path / "estilo.md"
    md.write_text(ficha_dita("fio fino"), encoding="utf-8")
    assert rodar(dados, "referencia", "estilo", "Loja Verde", "--gravar", str(md)).returncode == 0
    r = rodar(dados, "referencia", "estilo", "Loja Verde")
    assert r.returncode == 0 and "fio fino" in r.stdout


def test_cli_erro_vai_pra_stderr_com_saida_2(dados, tmp_path):
    r = rodar(dados, "referencia", "guardar", "m", str(tmp_path / "nada.pdf"))
    assert r.returncode == 2 and "nada.pdf" in r.stderr and r.stdout == ""
    r = rodar(dados, "referencia", "guardar", "m", "x.pdf", "--paginas", "abc")
    assert r.returncode == 2 and "--paginas" in r.stderr


def test_motor_usa_o_nome_novo_do_pymupdf():
    """`import fitz` imprime um aviso de obsoleto na saída no PyMuPDF 1.28, e a saída do cm é lida."""
    motor = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "plugins", "carrossel-maravi", "skills", "desenhar", "motor")
    for nome in os.listdir(motor):
        if nome.endswith(".py"):
            with open(os.path.join(motor, nome), encoding="utf-8") as f:
                assert "import fitz" not in f.read(), nome


def _mentira():
    import importlib.util
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location("marca_de_mentira", os.path.join(raiz, "tools", "marca_de_mentira.py"))
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _post(tmp_path, n=1):
    mentira = _mentira()
    pasta = tmp_path / ("post-%d" % n)
    pasta.mkdir()
    for i, card in enumerate(mentira.carrossel(n), 1):
        card.save(str(pasta / ("%02d.png" % i)))
    return mentira, str(pasta)


def test_guardar_mede_as_imagens(dados, tmp_path):
    mentira, pasta = _post(tmp_path)
    info = referencia.guardar("m", [pasta], rotulo="post-1")
    m = medidas(info)
    espec = mentira.ESPEC["carrosseis"][1]
    assert [p["imagem"]["forma"] for p in m] == [c["forma"] for c in espec]
    assert [p["imagem"]["moldura"] is not None for p in m] == [c["moldura"] for c in espec]
    im = info["resumo"]["imagem"]
    assert set(im) == {"paleta", "formas", "fundos", "moldura"}
    assert im["moldura"]["paginas"] == [3, 4] and abs(im["moldura"]["esp"] - 24) <= 3
    with open(os.path.join(info["pasta"], "resumo.json"), encoding="utf-8") as f:
        assert json.load(f)["imagem"] == im
    # PDF também é medido, com os números das páginas do PDF
    pdf = fazer_pdf(tmp_path / "a.pdf", [[("a", 81, 200, 30)]] * 4)
    r = referencia.guardar("m", [pdf], paginas=(2, 3))["resumo"]["imagem"]
    assert r["formas"] == {"tipografia": 2} and r["paleta"][0]["paginas"] == [2, 3]


def test_medidas_de_referencia_antiga_sao_calculadas(dados, tmp_path):
    _, pasta = _post(tmp_path)
    info = referencia.guardar("m", [pasta], rotulo="post-1")
    novas = medidas(info)
    arq = os.path.join(info["pasta"], "medidas.json")
    with open(arq, "w", encoding="utf-8") as f:
        json.dump([{k: v for k, v in p.items() if k != "imagem"} for p in novas], f)
    lidas = referencia.medidas("m", "post-1")
    assert [p["imagem"]["forma"] for p in lidas] == [p["imagem"]["forma"] for p in novas]
    assert [p["imagem"]["moldura"] is not None for p in lidas] == [p["imagem"]["moldura"] is not None for p in novas]
    with open(arq, encoding="utf-8") as f:
        assert "imagem" not in json.load(f)[0], "ler não regrava o medidas.json"
    assert referencia.medidas("m", "post-1")[0]["l"] == 1080
    with pytest.raises(ErroReferencia, match="nada"):
        referencia.medidas("m", "nada")
    os.remove(os.path.join(info["pasta"], "paginas", "p005.jpg"))
    with pytest.raises(ErroReferencia, match="incompleta"):
        referencia.medidas("m", "post-1")
    for ruim in ("../post-1", None, ".tmp-x"):
        with pytest.raises(ErroReferencia, match="rótulo"):
            referencia.medidas("m", ruim)


def test_descrever_fala_das_cores_lisas(dados, tmp_path):
    _, pasta = _post(tmp_path)
    texto = referencia.descrever(referencia.guardar("m", [pasta])["resumo"])
    linhas = {l.split(" ")[0].rstrip(":"): l for l in texto.splitlines()}
    lisas = [l for l in texto.splitlines() if l.startswith("cores lisas: ")][0]
    cores = re.findall(r"#[0-9a-f]{6}", lisas)
    escuro = (0x1f, 0x2a, 0x24)
    assert any(max(abs(int(c[1 + 2 * k:3 + 2 * k], 16) - escuro[k]) for k in range(3)) <= 8 for c in cores)
    assert "de 5 páginas" in lisas
    assert "card-partido 1" in linhas["formas"] and "estimativa" in linhas["formas"]
    assert linhas["moldura"].startswith("moldura: #d") and "nas páginas 3, 4" in linhas["moldura"]
    # resumo de antes desta medida continua sendo descrito, sem as linhas novas
    antigo = {k: v for k, v in referencia.guardar("m", [pasta])["resumo"].items() if k != "imagem"}
    assert "cores lisas" not in referencia.descrever(antigo)
    sem = referencia.guardar("m", [fazer_png(tmp_path / "x.png", (10, 20, 30))])["resumo"]
    assert "moldura: nenhuma" in referencia.descrever(sem)
