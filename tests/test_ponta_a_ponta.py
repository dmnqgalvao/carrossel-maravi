"""Ponta a ponta: o roteiro do `SKILL.md` rodado pela linha de comando, do projeto novo aos PNGs.

O exemplo (`tests/exemplo/`) é inventado: uma loja de plantas que não existe, com cinco cards.
As fotos são desenhadas aqui mesmo, e a análise automática delas entra pronta (o que o `cm fotos`
guardaria), pra o teste não baixar nem rodar o modelo de 25 MB que acha a pessoa na foto. Em duas das
três fotos o modelo errou de verdade, e o teste faz o que o roteiro manda: confere e corrige.

Os outros testes conferem o que o `SKILL.md` e o README prometem: todo comando do `cli.py` é
citado, e nada do que eles citam deixa de existir."""

import argparse
import json
import os
import re
import signal
import subprocess
import sys

import pytest
from PIL import Image, ImageDraw

from motor import cli, projeto
from test_base import _achados, _arrobas, _termos_privados

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLUGIN = os.path.join(RAIZ, "plugins", "carrossel-maravi")
SKILL = os.path.join(PLUGIN, "skills", "desenhar")
CLI = os.path.join(SKILL, "motor", "cli.py")
SKILL_MD = os.path.join(SKILL, "SKILL.md")
README = os.path.join(PLUGIN, "README.md")
EXEMPLO = os.path.join(RAIZ, "tests", "exemplo")
CARDS = os.path.join(EXEMPLO, "cards.json")
COPY = os.path.join(EXEMPLO, "copy.md")

MARCA = {"enfeite": "medio"}  # o resto é o padrão; a tarja do exemplo pede pelo menos `medio`
CONCEITO = "Da sombra pra luz: a capa é a planta no canto escuro e o fecho é a mesma cena na janela, clara."
IDEIA = "a planta que sai do escuro pra janela"
ACENTO = (251, 118, 178)  # o acento da marca padrão, #fb76b2

# A cabeça desenhada em cada foto com gente: centro (x, y) e raio, em px de uma foto de 1080 x 1350.
CABECAS = {"canto.jpg": (800, 405, 92), "janela.jpg": (324, 810, 92)}

# O que o modelo achou de verdade nestes três desenhos (rodado uma vez à mão e copiado pra cá). Acertou a
# primeira e errou as outras duas: viu uma pessoa onde só há um vaso, e pôs o rosto no vaso da janela.
ANALISE_AUTOMATICA = {
    "canto.jpg": {"l": 1080, "a": 1350, "lum_media": 0.283,
                  "pessoa": {"x": 0.2715, "y": 0.2234, "l": 0.6465, "a": 0.7766},
                  "rosto": {"x": 0.6533, "y": 0.225, "l": 0.1738, "a": 0.1808},
                  "calma": [{"x": 0.0, "y": 0.0, "l": 0.5, "a": 0.6, "nota": 0.9943, "lum": 0.2402}]},
    "folha.jpg": {"l": 1080, "a": 1350, "lum_media": 0.65,
                  "pessoa": {"x": 0.4746, "y": 0.0609, "l": 0.4883, "a": 0.7391},
                  "rosto": {"x": 0.5459, "y": 0.4547, "l": 0.043, "a": 0.0447},
                  "calma": [{"x": 0.0, "y": 0.0, "l": 1.0, "a": 0.4667, "nota": 0.9931, "lum": 0.6798}]},
    "janela.jpg": {"l": 1080, "a": 1350, "lum_media": 0.7811,
                   "pessoa": {"x": 0.0371, "y": 0.3047, "l": 0.4395, "a": 0.6953},
                   "rosto": {"x": 0.04, "y": 0.3047, "l": 0.1953, "a": 0.2031},
                   "calma": [{"x": 0.5, "y": 0.0, "l": 0.5, "a": 1.0, "nota": 0.9924, "lum": 0.828}]},
}
# As correções que quem olha a folha de conferência faz (`cm fotos --corrigir`).
CORRECOES = {
    "folha.jpg": {"pessoa": None, "rosto": None},
    "janela.jpg": {"pessoa": {"x": 0.124, "y": 0.524, "l": 0.352, "a": 0.476},
                   "rosto": {"x": 0.215, "y": 0.532, "l": 0.17, "a": 0.136}},
}


# ---------------------------------------------------------------- fotos sintéticas

def _parede(cima, baixo):
    im = Image.new("RGB", (1080, 1350))
    d = ImageDraw.Draw(im)
    for y in range(1350):
        f = y / 1349.0
        d.line([(0, y), (1080, y)], fill=tuple(round(a + (b - a) * f) for a, b in zip(cima, baixo)))
    return im, d


def _pessoa(d, cabeca, camisa):
    cx, cy, r = cabeca
    d.rounded_rectangle([cx - 190, cy + r + 20, cx + 190, 1400], radius=90, fill=camisa)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(206, 160, 130))
    d.pieslice([cx - r - 6, cy - r - 10, cx + r + 6, cy + r], 180, 360, fill=(52, 38, 32))


def _planta(d, cx, base, folhas, escala=1.0):
    e = escala
    d.polygon([(cx - 70 * e, base - 120 * e), (cx + 70 * e, base - 120 * e), (cx + 50 * e, base), (cx - 50 * e, base)],
              fill=(176, 96, 62))
    for i, cor in enumerate(folhas):
        dx = (i - (len(folhas) - 1) / 2.0) * 62 * e
        topo = base - (300 - 28 * abs(i - (len(folhas) - 1) / 2.0)) * e
        d.ellipse([cx + dx - 44 * e, topo, cx + dx + 44 * e, base - 110 * e], fill=cor)


def fotos_sinteticas(pasta):
    """Três fotos 4:5 de uma mesma série inventada, gravadas em `pasta`; devolve os nomes.

    canto.jpg: a pessoa à direita, com a planta, numa sala escura (a parede da esquerda é lisa).
    janela.jpg: a mesma cena perto da janela, clara, com a pessoa à esquerda e o rosto mais embaixo.
    folha.jpg: só a planta, colorida e à direita, pra se ver a diferença entre cor e preto e branco."""
    os.makedirs(pasta, exist_ok=True)
    verde, verde2, amarelo = (62, 120, 72), (84, 142, 80), (212, 186, 70)

    im, d = _parede((74, 64, 58), (56, 48, 44))
    d.rectangle([0, 1180, 1080, 1350], fill=(40, 34, 30))
    _pessoa(d, CABECAS["canto.jpg"], (150, 108, 88))
    _planta(d, 690, 900, [verde, amarelo, verde2, amarelo])
    im.save(os.path.join(pasta, "canto.jpg"), quality=90)

    im, d = _parede((230, 219, 202), (212, 200, 182))
    d.rectangle([40, 80, 440, 640], fill=(247, 244, 232), outline=(186, 170, 146), width=14)
    d.line([(240, 80), (240, 640)], fill=(186, 170, 146), width=10)
    d.line([(40, 360), (440, 360)], fill=(186, 170, 146), width=10)
    _planta(d, 150, 640, [verde, verde2, verde, verde2], escala=0.8)
    _pessoa(d, CABECAS["janela.jpg"], (150, 108, 88))
    im.save(os.path.join(pasta, "janela.jpg"), quality=90)

    im, d = _parede((150, 196, 160), (128, 176, 142))
    _planta(d, 820, 1060, [verde, amarelo, verde2, verde, amarelo, verde2], escala=1.1)
    im.save(os.path.join(pasta, "folha.jpg"), quality=90)
    return ["canto.jpg", "janela.jpg", "folha.jpg"]


# ---------------------------------------------------------------- ajudantes

def _cm(*args, **kw):
    """Roda o `cm` como a skill roda: outro processo, com a pasta de dados temporária do teste."""
    return subprocess.run([sys.executable, CLI] + list(args), capture_output=True, encoding="utf-8",
                          env=dict(os.environ), **kw)


def _ok(r):
    assert r.returncode == 0, r.stderr or r.stdout
    return r.stdout


def _ler(caminho):
    assert os.path.exists(caminho), "falta %s" % os.path.relpath(caminho, RAIZ)
    with open(caminho, encoding="utf-8") as f:
        return f.read()


def _cards():
    return json.loads(_ler(CARDS))


def _comandos():
    """{"novo": {opções}, "marca aplicar": {opções}, …} tirado do parser de verdade do `cli.py`."""
    sub = argparse.ArgumentParser(prog="cm").add_subparsers(dest="comando")
    for registrar in cli.REGISTRADORES:
        registrar(sub)

    def opcoes(p):
        return set(o for a in p._actions for o in a.option_strings if o.startswith("--")) - {"--help"}

    comandos = {}
    for nome, p in sub.choices.items():
        grupos = [a for a in p._actions if isinstance(a, argparse._SubParsersAction)]
        if grupos:
            for acao, q in grupos[0].choices.items():
                comandos["%s %s" % (nome, acao)] = opcoes(q)
        else:
            comandos[nome] = opcoes(p)
    return comandos


def _citacoes(texto):
    """Cada `cm …` escrito como código (linha de bloco cercado, ou trecho entre crases): [palavras]."""
    pedacos, corrido, em_bloco = [], [], False
    for linha in texto.splitlines():
        if linha.strip().startswith("```"):
            em_bloco = not em_bloco
        elif em_bloco:
            pedacos.append(linha.split(" #")[0])
        else:
            corrido.append(linha)
    pedacos += re.findall(r"`([^`]+)`", "\n".join(corrido))  # o trecho entre crases pode quebrar de linha
    return [p.split() for p in pedacos if p.split()[:1] == ["cm"] and len(p.split()) > 1]


def _citacoes_erradas(texto, comandos):
    """Os `cm …` do texto que não existem no parser, ou que usam opção que o comando não tem."""
    grupos = set(n.split()[0] for n in comandos if " " in n)
    erradas = []
    for palavras in _citacoes(texto):
        if palavras[1:] in [[g] for g in grupos]:
            continue  # o grupo citado sozinho (`cm card`), sem ação
        nome = " ".join(palavras[1:3]) if palavras[1] in grupos else palavras[1]
        linha = " ".join(palavras)
        if nome not in comandos:
            erradas.append("não existe: " + linha)
        elif set(re.findall(r"--[a-z-]+", linha)) - comandos[nome]:
            erradas.append("opção que o comando não tem: " + linha)
    return erradas


def _texto_de(peca):
    campos = peca["texto"] if peca["tipo"] == "tarja" else peca
    return campos.get("papel"), "".join(tr["t"] for tr in campos["trechos"])


def _junto(texto):
    return " ".join(texto.split())


# ---------------------------------------------------------------- o exemplo

def test_exemplo_tem_cinco_cards_inventados():
    cards = _cards()
    assert [c["papel"] for c in cards] == ["capa", "meio", "meio", "meio", "fecho"]
    tipos = [c.get("tipo") for c in cards]
    assert all(tipos) and len(set(tipos[1:4])) == 3, "os três cards do meio são de tipos diferentes: %s" % tipos
    assert projeto.validar({"versao": 1, "nome": "exemplo", "cards": cards}) == []
    assert cards[0]["fundo"]["tipo"] == "foto", "a capa é foto no card todo"
    pecas = [(i, p) for i, c in enumerate(cards) for p in c["pecas"]]
    assert not any(p["tipo"] == "recorte" for _, p in pecas), "o exemplo não pode depender do modelo de recorte"
    com_tarja = set(i for i, p in pecas if p["tipo"] == "tarja")
    com_ajuste = set()
    for i, c in enumerate(cards):
        trats = [c["fundo"].get("trat") or {}] + [p.get("trat") or {} for p in c["pecas"] if p["tipo"] == "foto"]
        if any(t.get(k, padrao) != padrao for t in trats for k, (_, _, padrao) in projeto.AJUSTES_COR.items()):
            com_ajuste.add(i)
    assert com_tarja and com_ajuste and com_tarja != com_ajuste, "um card com tarja e outro com ajuste de cor"


def test_exemplo_nao_reescreve_a_copy():
    """Cada texto dos cards está na copy, palavra por palavra (só a quebra de linha é de quem diagrama)."""
    copy = _junto(_ler(COPY))
    for i, card in enumerate(_cards(), 1):
        for p in card["pecas"]:
            if p["tipo"] not in ("texto", "tarja"):
                continue
            papel, texto = _texto_de(p)
            if papel != "assinatura":
                assert _junto(texto) in copy, "card %d: “%s” não está na copy" % (i, _junto(texto))


def test_exemplo_e_readme_sem_cliente_nem_arroba():
    arquivos = [COPY, CARDS, README]
    for caminho in arquivos:
        texto = _ler(caminho).replace("carrossel-maravi@carrossel-maravi", "")  # o id do plugin no marketplace
        assert _arrobas(texto) == [], "%s tem arroba de verdade" % os.path.basename(caminho)
    padroes = _termos_privados()
    if padroes is None:
        pytest.skip("a lista privada de termos não está nesta máquina")
    assert _achados(arquivos, padroes) == []


# ---------------------------------------------------------------- o que o SKILL.md e o README prometem

def test_skill_tem_gatilho_e_cabe_na_leitura():
    texto = _ler(SKILL_MD)
    m = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    assert m, "o SKILL.md começa pelo frontmatter"
    campos = dict(l.split(": ", 1) for l in m.group(1).splitlines())
    assert campos["name"] == "desenhar"
    for gatilho in ("maravi", "faz um design maravi", "carrossel maravi", "maravi nessa copy", "1080x1350"):
        assert gatilho in campos["description"], "a description não traz %r" % gatilho
    for doc in ("regras.md", "conteudo-para-forma.md", "conceitos.md", "referencia.md", "pecas.md"):
        assert "base/" + doc in texto, "o SKILL.md não manda ler base/%s" % doc
    assert "## Se algo der errado" in texto
    assert "instalar.py" in texto and "${CLAUDE_SKILL_DIR}" in texto
    assert len(texto.splitlines()) <= 350, "o SKILL.md passou de umas 350 linhas: o detalhe de design mora em base/"


def test_skill_usa_os_comandos_novos_e_nao_os_contornos():
    texto = _ler(SKILL_MD)
    for trecho in ("--ver", "--corrigir", "--descartar-correcao", "conferencia.jpg", "`ancora`", "A8", "A9",
                   "cm conceito", "cm card mudar", "cm servir", "cm versao --checar", 'cm exportar "$PRJ" canva',
                   "nunca desfaça o que ela fez na tela", "Importar arquivo", "1080 × 1350"):
        assert trecho in texto, "o SKILL.md não fala de %s" % trecho
    for velho in ("Ainda não existem", "a tela de ajuste no navegador, a ida pro"):
        assert velho not in texto, "o SKILL.md ainda diz que a tela ou o Canva não existem: %r" % velho
    for contorno in ("playwright install", "edite só essa linha", "com o mesmo `id`"):
        assert contorno not in texto, "o SKILL.md ainda ensina o contorno de uma lacuna que o motor fechou: %r" % contorno


def test_skill_ensina_o_que_a_primeira_prova_mostrou():
    texto = _ler(SKILL_MD)
    for trecho in ("A10", "A11", "card partido", "base/pecas.md"):
        assert trecho in texto, "o SKILL.md não fala de %s" % trecho
    fotos = texto.split("## 6. Fotos")[1].split("## 7.")[0]
    for trecho in ("sem gente", '"pessoa": null, "rosto": null', "inventa"):
        assert trecho in fotos, "o passo das fotos não avisa da análise em imagem sem gente (%s)" % trecho
    compor = texto.split("## 7. Compor")[1].split("## 8.")[0]
    assert "base/pecas.md" in compor, "o passo de compor aponta pra página de campos"
    assert "aplique o modo de legibilidade" not in texto


def test_skill_ensina_o_que_a_segunda_prova_mostrou():
    texto = _ler(SKILL_MD)
    compor = texto.split("## 7. Compor")[1].split("## 8.")[0]
    for trecho in ("foto em janela", "foto cheia", "card partido", "foto por foto", "A12", "A5", "`trat.cor`"):
        assert trecho in compor, "o passo de compor não fala de %s" % trecho
    assert "Cinco casos" not in compor, "a lista de casos do conferir cresceu"
    fotos = texto.split("## 6. Fotos")[1].split("## 7.")[0]
    for trecho in ("capa", "foto real", "gerar"):
        assert trecho in fotos, "o passo das fotos não firma a capa com o único rosto (%s)" % trecho


def test_skill_ensina_o_que_a_terceira_prova_mostrou():
    texto = _ler(SKILL_MD)
    marca = texto.split("## 3. A marca")[1].split("## 4.")[0]
    for trecho in ("cm fonte listar", "cm marca mudar", "cm marca elementos", "--trazer", "todos os projetos",
                   "dois cantos", "`observacoes`", '"+ '):
        assert trecho in marca, "o passo da marca não fala de %s" % trecho
    assert "aspas" in texto.split("## 4. Dividir")[1].split("## 5.")[0], "as aspas da copy ficam como vieram"
    fotos = texto.split("## 6. Fotos")[1].split("## 7.")[0]
    for trecho in ("não viu", "enche o quadro", "foto livre"):
        assert trecho in fotos, "o passo das fotos não fala de %s" % trecho
    compor = texto.split("## 7. Compor")[1].split("## 8.")[0]
    for trecho in ("E3", "A6", "massa escura", "60 pra cima"):
        assert trecho in compor, "o passo de compor não fala de %s" % trecho
    assert re.search(r"A0[^.]*`fotos/`", texto), "o SKILL.md não diz que o A0 é só de foto de fotos/"
    ajustes = texto.split("## 10. Ajustes")[1].split("## 11.")[0]
    assert "cm marca mudar" in ajustes and "marca aplicar" in ajustes, "mudança na marca: `marca mudar` e `marca aplicar`"


def test_skill_ensina_o_que_o_fecho_das_provas_decidiu():
    texto = _ler(SKILL_MD)
    marca = texto.split("## 3. A marca")[1].split("## 4.")[0]
    junto = re.sub(r"\s+", " ", marca)
    assert re.search(r"chutes? de partida[^.]*`cm marca mudar`[^.]*sem refazer a marca", junto), \
        "legibilidade e texto são chutes de partida, acertados com `cm marca mudar`"
    assert "cm fonte listar --busca" in marca and "qual entrou no lugar" in junto, "fonte que falta e a pessoa manda seguir"
    assert "--todas" in marca
    fotos = re.sub(r"\s+", " ", texto.split("## 6. Fotos")[1].split("## 7.")[0])
    assert re.search(r"[Pp]rint de tela[^.]*janela[^.]*análise", fotos), "print de tela em janela: a análise não serve pra ele"
    compor = re.sub(r"\s+", " ", texto.split("## 7. Compor")[1].split("## 8.")[0])
    assert "cm furo" in compor
    a10 = compor[compor.find("A10, texto sobre"):compor.find("A11, dois blocos")]
    assert re.search(r"fecho[^.]*parte", a10) and "capa não parte" in a10, "a exceção do A10 não liga o fecho que parte"
    pecas = _ler(os.path.join(SKILL, "base", "pecas.md"))
    assert "`cm furo" in pecas and "--busca" in pecas and "--todas" in pecas


def test_skill_ensina_a_area_segura():
    compor = re.sub(r"\s+", " ", _ler(SKILL_MD).split("## 7. Compor")[1].split("## 8.")[0])
    e7 = compor[compor.find("- E7, margem"):compor.find("- A6, capa")]
    for trecho in ("área segura", "em cima e embaixo", "64 px", "assinatura", "sangram ou recuam", "recuando",
                   "não com letra abaixo da escala", "A17 (antigo E5)", "A18 (antigo E6)", "`sangra: true`", "E8", "E9",
                   "E10", "E11", "24 px ou mais"):
        assert trecho in e7, "o SKILL.md não diz %r no E7" % trecho
    assert "escolha a grade do carrossel" in compor


def test_skill_diz_o_que_o_compor_imprime(tmp_path):
    """A linha de exemplo do SKILL.md é a que o motor imprime de verdade pra um card daqueles."""
    texto = _ler(SKILL_MD)
    m = re.search(r"`(c(\d+) (capa|meio|fecho): ((?:p\d+ \w+(?:, )?)+))`", texto)
    assert m, "o SKILL.md não mostra a linha que o `cm compor` imprime"
    linha, n, papel, pecas = m.group(1), int(m.group(2)), m.group(3), m.group(4).split(", ")
    modelos = {"texto": {"tipo": "texto", "x": 0, "y": 0, "l": 10, "tam": 40, "papel": "corpo", "trechos": [{"t": "a", "voz": "conversa"}]},
               "foto": {"tipo": "foto", "x": 0, "y": 0, "l": 10, "a": 10, "arquivo": "fotos/a.jpg"},
               "forma": {"tipo": "forma", "forma": "ret", "x": 0, "y": 0, "l": 10, "a": 10, "cor": "acento"}}
    cards = [{"papel": "meio", "pecas": []} for _ in range(n - 1)] + [
        {"papel": papel, "pecas": [dict(modelos[p.split()[1]]) for p in pecas]}]
    arquivo = tmp_path / "cards.json"
    arquivo.write_text(json.dumps(cards), encoding="utf-8")
    prj = projeto.novo(str(tmp_path), "ids")
    _ok(_cm("conceito", prj, "um conceito", "--ideia", "uma ideia"))
    assert _ok(_cm("compor", prj, str(arquivo))).splitlines()[-1] == linha


def test_skill_cita_todos_os_comandos():
    texto = _ler(SKILL_MD)
    comandos = _comandos()
    assert {"novo", "card adicionar", "marca aplicar", "referencia estilo"} <= set(comandos)
    for nome in comandos:
        assert re.search(r"\bcm %s\b" % re.escape(nome), texto), "o SKILL.md não cita `cm %s`" % nome


def test_skill_e_readme_so_citam_o_que_existe():
    comandos = _comandos()
    for caminho in (SKILL_MD, README):
        assert _citacoes_erradas(_ler(caminho), comandos) == [], os.path.basename(caminho)
    assert len(_citacoes(_ler(SKILL_MD))) >= len(comandos)


def test_o_teste_das_citacoes_pega_comando_e_opcao_inventados():
    texto = ("rode `cm fotos <prj> [--traser\na.jpg]` e depois\n```bash\ncm pintar \"$PRJ\"   # não existe\n```\n"
             "`cm` sozinho, `cmd x` e `outro cm y` não contam; `cm peca` e `cm medir <prj>` existem")
    assert _citacoes(texto) == [["cm", "pintar", '"$PRJ"'], ["cm", "fotos", "<prj>", "[--traser", "a.jpg]"],
                                ["cm", "peca"], ["cm", "medir", "<prj>"]]
    assert _citacoes_erradas(texto, _comandos()) == [
        'não existe: cm pintar "$PRJ"', "opção que o comando não tem: cm fotos <prj> [--traser a.jpg]"]


def test_readme_do_plugin_ensina_a_instalar_e_a_pedir():
    texto = _ler(README)
    for trecho in ("/plugin marketplace add", "/plugin install carrossel-maravi@carrossel-maravi",
                   "faz um design maravi", "carrossel maravi", "Canva"):
        assert trecho in texto, "o README do plugin não traz %r" % trecho
    assert not re.search(r"Carrossel Maravi|CARROSSEL MARAVI", texto), "o nome é sempre em minúsculas"


# ---------------------------------------------------------------- o roteiro inteiro

@pytest.mark.navegador
def test_roteiro_inteiro_pela_linha_de_comando(tmp_path, dados):
    # a marca: criar, achar na lista, aplicar no projeto e conferir as fontes
    _ok(_cm("marca", "criar", "exemplo", "--json", json.dumps(MARCA)))
    assert _ok(_cm("marca", "listar")).split() == ["exemplo"]
    prj = _ok(_cm("novo", "Loja de plantas (exemplo)", cwd=str(tmp_path))).strip()
    assert os.path.samefile(prj, os.path.join(str(tmp_path), "carrossel-maravi", "loja-de-plantas-exemplo"))
    _ok(_cm("marca", "aplicar", prj, "exemplo"))
    assert "todas as fontes" in _ok(_cm("fonte", "conferir", prj))

    # as fotos e a análise automática delas, já guardadas na pasta do projeto
    fotos_sinteticas(os.path.join(prj, "fotos"))
    os.makedirs(os.path.join(prj, "fotos", ".analise"))
    for nome, analise in ANALISE_AUTOMATICA.items():
        with open(os.path.join(prj, "fotos", ".analise", nome + ".json"), "w", encoding="utf-8") as f:
            json.dump(analise, f)

    # conferir a análise: a folha de conferência, e a correção das duas fotos em que o modelo errou
    linhas = _ok(_cm("fotos", prj)).splitlines()
    assert len(linhas) == 3 and linhas[1].startswith("folha.jpg · pessoa")
    conferencia = _ok(_cm("fotos", prj, "--ver")).strip()
    assert conferencia == os.path.join(prj, "fotos", ".analise", "conferencia.jpg")
    with Image.open(conferencia) as im:
        assert im.size[0] == 3 * 400
    corrigidas = [_ok(_cm("fotos", prj, "--corrigir", nome, "--json", json.dumps(c))) for nome, c in CORRECOES.items()]
    assert "sem pessoa" in corrigidas[0] and all("corrigida à mão" in linha for linha in corrigidas)

    # o conceito, e depois compor, medir, conferir
    _ok(_cm("conceito", prj, CONCEITO, "--ideia", IDEIA))
    _ok(_cm("compor", prj, CARDS))
    resumo = _ok(_cm("resumo", prj)).splitlines()
    assert resumo[:2] == ["conceito: " + CONCEITO, "ideia: " + IDEIA]
    assert len(resumo) == 7 and resumo[2].startswith("1. c1  capa") and resumo[6].startswith("5. c5  fecho")
    medidas = json.loads(_ok(_cm("medir", prj)))
    assert medidas and not any(m["estoura"] for m in medidas)
    r = _cm("conferir", prj, "--json")
    assert r.returncode == 0, r.stdout + r.stderr
    assert json.loads(r.stdout) == [], "o exemplo passa sem erro e sem aviso (nem o A8 do ritmo, nem o A9 da sobra)"
    assert "tudo certo" in _ok(_cm("conferir", prj))
    assert not os.path.exists(os.path.join(dados, "modelos", "modnet.onnx")), "o teste não pode baixar o modelo"

    # a folha de contato que o modelo olha antes de mostrar
    folha = _ok(_cm("previa", prj)).strip()
    assert folha == os.path.join(prj, "previa", "folha.jpg")
    with Image.open(folha) as im:
        assert im.size[0] == 5 * 328 + 8 and im.size[1] < 500, "cinco miniaturas numa fileira só"

    # os PNGs finais
    saidas = _ok(_cm("exportar", prj, "png")).split("\n")[:-1]
    assert saidas == [os.path.join(prj, "exportados", "%02d.png" % n) for n in range(1, 6)]
    imagens = []
    for caminho in saidas:
        with Image.open(caminho) as im:
            assert im.size == (1080, 1350)
            imagens.append(im.convert("RGB"))

    # o ajuste de cor e a tarja chegaram ao PNG
    cards = projeto.ler(prj)["cards"]
    (n_pb, pb), = [(i, p) for i, c in enumerate(cards) for p in c["pecas"]
                   if p["tipo"] == "foto" and p["trat"]["saturacao"] == 0]
    cor_, = [p for p in cards[n_pb]["pecas"] if p["tipo"] == "foto" and p["trat"]["saturacao"] == 1]

    def espalhamento(peca):
        px = imagens[n_pb].getpixel((int(peca["x"] + 40), int(peca["y"] + 40)))
        return max(px) - min(px)

    assert espalhamento(pb) <= 6 < 25 <= espalhamento(cor_), "a foto com saturacao 0 sai cinza e a outra, em cor"
    (n_tarja, tarja), = [(i, p) for i, c in enumerate(cards) for p in c["pecas"] if p["tipo"] == "tarja"]
    m, = [m for m in medidas if m["card"] == cards[n_tarja]["id"] and m["peca"] == tarja["id"]]
    px = imagens[n_tarja].getpixel((int(m["x"] + 5), int(m["y"] + 5)))
    assert all(abs(a - b) <= 12 for a, b in zip(px, ACENTO)), "a tarja sai na cor de acento"

    # ajustes pedidos no chat: mudar um campo sem perder os vizinhos, na peça e no fundo do card
    _ok(_cm("peca", "mudar", prj, cards[n_pb]["id"], pb["id"], "--json", '{"trat": {"contraste": 1.1}}'))
    capa = cards[0]["id"]
    _ok(_cm("card", "mudar", prj, capa, "--json", '{"fundo": {"trat": {"brilho": 1.1}}}'))
    depois = projeto.ler(prj)["cards"]
    trat, = [p["trat"] for p in depois[n_pb]["pecas"] if p["id"] == pb["id"]]
    assert trat["contraste"] == 1.1 and trat["saturacao"] == 0, "mudar o contraste não desfaz o preto e branco"
    assert depois[0]["fundo"]["trat"]["brilho"] == 1.1 and depois[0]["fundo"]["arquivo"] == cards[0]["fundo"]["arquivo"]
    assert [p["id"] for p in depois[0]["pecas"]] == [p["id"] for p in cards[0]["pecas"]]
    assert _cm("conferir", prj).returncode == 0

    # por que a análise é conferida: com o título em cima da cabeça de verdade, o conferir barra...
    (n_fecho, titulo), = [(i, p) for i, c in enumerate(cards) for p in c["pecas"]
                          if c["papel"] == "fecho" and p["tipo"] == "texto" and p["papel"] == "titulo"]
    cx, cy, r = CABECAS["janela.jpg"]
    _ok(_cm("peca", "mudar", prj, cards[n_fecho]["id"], titulo["id"], "--json",
            json.dumps({"x": cx - r - 100, "y": cy - r + 10, "alinhamento": "esq"})))
    r1 = _cm("conferir", prj, "--json")
    assert r1.returncode == 1
    # (o A10 vem junto e está certo: a cabeça é a parte mais movimentada daquela foto, e o título foi posto nela)
    fecho = cards[n_fecho]["id"]
    # (e o A23 também: o título do fecho saiu da coluna em que os outros começam)
    assert [(a["regra"], a["card"], a["peca"]) for a in json.loads(r1.stdout) if a["regra"] != "A23"] == [
        ("E1", fecho, titulo["id"]), ("A10", fecho, titulo["id"])]
    # ...e sem a correção daquela foto o rosto fica sem proteção: o erro some, e só o aviso do fundo movimentado fica
    assert "janela.jpg · pessoa" in _ok(_cm("fotos", prj, "--descartar-correcao", "janela.jpg"))
    r2 = _cm("conferir", prj, "--json")
    assert r2.returncode == 0 and [a["regra"] for a in json.loads(r2.stdout) if a["regra"] != "A23"] == ["A10"]


@pytest.mark.navegador
def test_ponta_a_ponta_com_a_tela(tmp_path, dados, navegador):
    """O `cm servir` de verdade, noutro processo: a tela abre, um arraste vai pro projeto, um `cm peca mudar`
    aparece na tela, o PDF do Canva sai, e Ctrl+C fecha a tela e tira o `.tela.json`."""
    from ajuda_sistema import grupo_novo, pedir_pra_fechar
    pytest.importorskip("fontTools")
    prj = _ok(_cm("novo", "Com a tela", cwd=str(tmp_path))).strip()
    fotos_sinteticas(os.path.join(prj, "fotos"))
    os.makedirs(os.path.join(prj, "fotos", ".analise"))
    for nome, analise in ANALISE_AUTOMATICA.items():
        with open(os.path.join(prj, "fotos", ".analise", nome + ".json"), "w", encoding="utf-8") as f:
            json.dump(analise, f)
    for nome, c in CORRECOES.items():
        _ok(_cm("fotos", prj, "--corrigir", nome, "--json", json.dumps(c)))
    _ok(_cm("conceito", prj, CONCEITO, "--ideia", IDEIA))
    _ok(_cm("compor", prj, CARDS))
    _ok(_cm("medir", prj))
    capa = projeto.ler(prj)["cards"][0]
    titulo = next(p for p in capa["pecas"] if p["tipo"] == "texto" and p["papel"] == "titulo")
    outra = next(p for p in capa["pecas"] if p["id"] != titulo["id"] and p["tipo"] == "texto")

    servir = subprocess.Popen([sys.executable, CLI, "servir", prj, "--sem-abrir"], stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, encoding="utf-8", env=dict(os.environ), **grupo_novo())
    contexto = None
    try:
        endereco = None
        for linha in servir.stdout:
            if linha.startswith("tela aberta em "):
                endereco = linha.split("tela aberta em ", 1)[1].strip()
                break
        assert endereco, servir.stderr.read()
        assert os.path.isfile(os.path.join(prj, ".tela.json"))
        contexto = navegador.new_context(viewport={"width": 1280, "height": 860})
        pagina = contexto.new_page()
        pagina.goto(endereco)
        pagina.wait_for_function("() => document.documentElement.dataset.pronto === '1'", timeout=20000)

        # arrastar o título da capa 80 px de tela pra baixo
        k = pagina.evaluate("() => Tela.palco.escala")
        caixa = pagina.locator("#palco-card").bounding_box()
        sx = caixa["x"] + (titulo["x"] + 20) * k
        sy = caixa["y"] + (titulo["y"] + 20) * k
        pagina.mouse.move(sx, sy)
        pagina.mouse.down()
        pagina.mouse.move(sx, sy + 80, steps=8)
        pagina.mouse.up()
        pagina.wait_for_function("() => document.documentElement.dataset.salvo === '1'", timeout=10000)

        def no_disco():
            lido = json.loads(_ok(_cm("ler", prj)))
            return next(p for p in lido["cards"][0]["pecas"] if p["id"] == titulo["id"])
        novo_y = no_disco()["y"]
        assert abs(novo_y - (titulo["y"] + round(80 / k))) <= 2, "o arraste não chegou no projeto"
        assert capa["id"] in _ok(_cm("resumo", prj))

        # o Claude muda outra peça pelo chat: a tela mostra, e o arraste dela fica
        _ok(_cm("peca", "mudar", prj, capa["id"], outra["id"], "--json", '{"x": 300}'))
        pagina.wait_for_function(
            "([c, p]) => { const x = Tela.principal.estado.atual.cards[0].pecas.find(q => q.id === p); return x && x.x === 300 }",
            arg=[capa["id"], outra["id"]], timeout=10000)
        assert no_disco()["y"] == novo_y

        # o PDF do Canva
        r = json.loads(_ok(_cm("exportar", prj, "canva", "--json")))
        assert os.path.isfile(r["pdf"]) and r["paginas"] == len(_cards())

        # rodar de novo só repete o endereço
        de_novo = _cm("servir", prj, "--sem-abrir", timeout=30)
        assert de_novo.returncode == 0 and endereco in de_novo.stdout
    finally:
        if contexto is not None:
            contexto.close()
        if servir.poll() is None:
            pedir_pra_fechar(servir, signal.SIGINT)   # o Ctrl+C (no Windows, o Ctrl+Break)
        try:
            servir.communicate(timeout=30)
        finally:
            if servir.poll() is None:
                servir.kill()
    assert servir.returncode == 0
    assert not os.path.exists(os.path.join(prj, ".tela.json"))
