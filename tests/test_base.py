"""A base de design que a skill lê antes de compor: estrutura, esquemas, privacidade e exemplos.

Os exemplos em json dos documentos são conferidos contra o esquema de verdade (`projeto.validar`),
contra a lista de campos que o motor conhece e contra as regras do `conferir` que não dependem de medida."""

import importlib.util
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

import pytest

from motor import conferir, projeto

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(RAIZ, "plugins", "carrossel-maravi", "skills", "desenhar")
BASE = os.path.join(SKILL, "base")
ESQUEMAS = os.path.join(BASE, "esquemas")
GERADOR = os.path.join(RAIZ, "tools", "gerar_esquemas.py")

CASOS = ["personagem-e-fato", "lista-em-serie", "lista-no-card", "comparacao", "processo", "numero",
         "dado-denso", "frase-de-efeito", "pergunta-e-resposta", "prova", "historia", "texto-literario", "tecnico"]
RECEITAS = ["capa"] + CASOS + ["fecho"]
PARTES = ["Quando", "Peças", "Variações", "Quanto cabe", "Esquema"]

# A lista de termos que não podem aparecer (nomes de quem serviu de referência) é privada:
# fica em `.termos-privados.txt` na raiz, fora do git. Uma expressão regular por linha; `#` é comentário.
TERMOS_PRIVADOS = os.path.join(RAIZ, ".termos-privados.txt")
ARROBA = re.compile(r"@\w{3,}")
ARROBA_GENERICA = "@suamarca"

# os campos que o motor conhece (projeto.py e app/card.js); `validar` deixa passar chave desconhecida
CAMPOS_CARD = {"id", "papel", "tipo", "fundo", "pecas"}
CAMPOS_FUNDO = {"cor": {"tipo", "cor"}, "foto": {"tipo", "arquivo", "enq", "trat"}}
CAMPOS_COMUNS = {"id", "tipo", "x", "y", "l", "a", "rot"}
CAMPOS_TEXTO = {"trechos", "tam", "papel", "entrelinha", "alinhamento", "caixa", "espaco_letras", "apoio", "sangra"}
CAMPOS_TRECHO = {"t", "voz", "peso", "italico", "sublinhado", "cor", "marca_texto"}
CAMPOS_PECA = {
    "texto": CAMPOS_TEXTO,
    "foto": {"arquivo", "enq", "trat", "raio"},
    "recorte": {"arquivo", "enq"},
    "forma": {"forma", "cor", "contorno", "raio"},
    "tarja": {"cor", "raio", "pad", "texto", "ancora"},
    "desenho": {"svg", "arquivo"},
}
CAMPOS_ENQ = {"x", "y", "zoom"}
CAMPOS_TRAT = {"escurecer", "degrade", "desfoque"} | set(projeto.AJUSTES_COR)


def _ler(*partes):
    with open(os.path.join(BASE, *partes), encoding="utf-8") as f:
        return f.read()


def _secoes(texto):
    """{título: corpo} de cada seção `## ` de um markdown (sem olhar dentro de blocos de código)."""
    secoes, atual, em_codigo = {}, None, False
    for linha in texto.splitlines():
        if linha.startswith("```"):
            em_codigo = not em_codigo
        if not em_codigo and linha.startswith("## "):
            atual = linha[3:].strip()
            secoes[atual] = []
        elif atual is not None:
            secoes[atual].append(linha)
    return {k: "\n".join(v) for k, v in secoes.items()}


def _parte(corpo, nome):
    """O trecho de uma receita que começa no rótulo `**nome**` e vai até o rótulo seguinte."""
    m = re.search(r"^\*\*%s[.:]?\*\*" % re.escape(nome), corpo, re.M)
    assert m, "falta a parte **%s**" % nome
    resto = corpo[m.end():]
    fim = re.search(r"^\*\*(%s)[.:]?\*\*" % "|".join(re.escape(p) for p in PARTES), resto, re.M)
    return resto[:fim.start()] if fim else resto


def _blocos_json(texto):
    return [json.loads(b) for b in re.findall(r"```json\n(.*?)```", texto, re.S)]


def _receitas():
    return _secoes(_ler("conteudo-para-forma.md"))


def _exemplos():
    """[(arquivo, card)] de todo bloco json dos três documentos."""
    saida = []
    for nome in ("regras.md", "conteudo-para-forma.md", "conceitos.md"):
        saida += [(nome, card) for card in _blocos_json(_ler(nome))]
    return saida


def _gerador():
    spec = importlib.util.spec_from_file_location("gerar_esquemas", GERADOR)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


# ---------------------------------------------------------------- estrutura

def test_treze_casos_mais_capa_e_fecho():
    secoes = _receitas()
    for slug in RECEITAS:
        assert slug in secoes, "falta a seção ## %s" % slug
        corpo = secoes[slug]
        posicoes = []
        for parte in PARTES:
            m = re.search(r"^\*\*%s[.:]?\*\*" % re.escape(parte), corpo, re.M)
            assert m, "%s: falta a parte **%s**" % (slug, parte)
            posicoes.append(m.start())
        assert posicoes == sorted(posicoes), "%s: as partes estão fora de ordem" % slug
        assert "(esquemas/%s.svg)" % slug in _parte(corpo, "Esquema"), "%s: falta o link do esquema" % slug


def test_cada_receita_diz_como_posicionar_e_como_muda_com_a_marca():
    for slug, corpo in _receitas().items():
        if slug not in RECEITAS:
            continue
        for termo in ("calma", "rosto", "seco", "medio", "enfeitado", "titulo_caixa"):
            assert termo in corpo, "%s: não fala de `%s`" % (slug, termo)
        assert _parte(corpo, "Variações").count("\n- ") >= 2, "%s: precisa de pelo menos duas variações" % slug
        assert re.search(r"\d+ (a \d+ )?palavras", _parte(corpo, "Quanto cabe")), "%s: quanto cabe, em palavras" % slug


def test_regras_tem_as_quatro_secoes():
    secoes = _secoes(_ler("regras.md"))
    for titulo in ("Sempre", "Depende da marca", "Medidas de partida", "Nunca"):
        assert titulo in secoes, "falta a seção ## %s" % titulo

    def numeros(titulo):
        return [int(n) for n in re.findall(r"^(\d+)\. ", secoes[titulo], re.M)]

    assert numeros("Sempre") == list(range(1, 16))
    assert numeros("Depende da marca") == list(range(16, 22))
    assert numeros("Nunca") == list(range(23, 31))
    for campo in ("fontes", "cores", "titulo_caixa", "legibilidade", "enfeite", "cantos", "assinatura",
                  "texto.alvo", "texto.teto", "margem", "observacoes"):
        assert campo in secoes["Depende da marca"], "Depende da marca: não cita o campo `%s`" % campo
    for nivel in ("seco", "medio", "enfeitado"):
        assert nivel in secoes["Depende da marca"]
    assert "108" in secoes["Medidas de partida"] and "|" in secoes["Medidas de partida"]


def test_regras_dizem_o_que_o_conferir_pega():
    texto = _ler("regras.md")
    codigos = [f.__name__.lstrip("_").upper() for f in conferir.REGRAS]
    assert codigos == ["E%d" % n for n in range(1, 7)] + ["A%d" % n for n in range(1, 10)]
    for codigo in codigos:
        assert re.search(r"\b%s\b" % codigo, texto), "regras.md não cita o código %s do conferir" % codigo
    assert "só o olho" in texto


def test_conceitos_ensina_o_metodo_com_doze_exemplos():
    texto = _ler("conceitos.md")
    tabelas = [t.strip().splitlines() for t in re.findall(r"(?:^\|.*\n)+", texto, re.M)]
    tabelas = [t for t in tabelas if "gancho" in t[0].lower()]
    assert len(tabelas) == 1, "conceitos.md precisa de uma tabela de exemplos que começa pela coluna do gancho"
    cabecalho = [c.strip().lower() for c in tabelas[0][0].strip("|").split("|")]
    assert len(cabecalho) == 3 and "gancho" in cabecalho[0] and "motivo" in cabecalho[1]
    exemplos = tabelas[0][2:]
    assert len(exemplos) == 12
    for l in exemplos:
        colunas = l.strip("|").split("|")
        assert len(colunas) == 3 and all(c.strip() for c in colunas), "exemplo fora das três colunas: %s" % l
    assert "regra 22" in texto
    for termo in ("capa", "fecho", "projeto.conceito"):
        assert termo in texto
    assert any("não forçar" in t.lower() for t in _secoes(texto)), "falta a seção de quando não forçar um conceito"


def test_tamanho_cabe_na_leitura():
    """O modelo lê os três inteiros a cada carrossel."""
    for nome, teto in (("regras.md", 250), ("conteudo-para-forma.md", 900), ("conceitos.md", 200),
                       ("referencia.md", 150)):
        assert len(_ler(nome).splitlines()) <= teto, "%s passou de %d linhas" % (nome, teto)


def test_referencia_tem_as_secoes():
    """Os oito pontos de `referencia.md`, em ordem, e os comandos e seções do `estilo.md` que o modelo vai citar."""
    texto = _ler("referencia.md")
    titulos = list(_secoes(texto))
    esperado = ["De onde vêm", "Guardar", "O que separar", "Medir", "O que perguntar", "Escrever o estilo",
                "Como usar depois", "Limite ético"]
    assert len(titulos) == 8, titulos
    for n, (titulo, trecho) in enumerate(zip(titulos, esperado), 1):
        assert titulo.startswith("%d. " % n) and trecho in titulo, "ponto %d: %r" % (n, titulo)
    for comando in ("cm referencia guardar", "cm referencia estilo", "cm referencia listar", "--gravar",
                    "--paginas", "cm marca criar", "estilo.md"):
        assert comando in texto, "referencia.md não cita `%s`" % comando
    for secao in ("Identidade", "Capa", "Miolo", "Fecho", "Ritmo", "Fotos", "Recursos", "Nunca", "Medidas"):
        assert "`## %s`" % secao in texto, "referencia.md não descreve a seção %s do estilo.md" % secao
    for termo in ("medidas.json", "folhas", "50 páginas", "600 páginas", "estimativa", "E1", "E2", "E3", "regras.md"):
        assert termo in texto, "referencia.md não fala de %s" % termo


# ---------------------------------------------------------------- o que o motor sabe fazer com a foto e a marca

def _trats(card):
    """Todo `trat` de foto do card: o do fundo e o de cada peça foto."""
    fundo = card.get("fundo") or {}
    return [fundo.get("trat") or {}] + [p.get("trat") or {} for p in card.get("pecas", []) if p["tipo"] == "foto"]


def test_regras_ensina_os_ajustes_de_cor():
    texto = _ler("regras.md")
    assert sorted(projeto.AJUSTES_COR) == ["brilho", "contraste", "realces", "saturacao", "sombras"]
    for campo in projeto.AJUSTES_COR:
        assert "`%s`" % campo in texto, "regras.md não ensina o ajuste `%s`" % campo
    for termo in ("escurecer", "degrade", "preto e branco"):
        assert termo in texto


def test_comparacao_tem_exemplo_em_preto_e_branco():
    cards = _blocos_json(_receitas()["comparacao"])
    assert any(t.get("saturacao") == 0 for card in cards for t in _trats(card)), \
        "a receita comparacao precisa de um exemplo com saturacao 0 de um lado"
    assert any(t.get("saturacao", 1) == 1 for t in _trats(cards[0])[1:]), "e o outro lado fica em cor"


NEGA_PB = re.compile(r"\b(não|nao|sem|nem|nunca)\b[^.\n]{0,40}\b(preto e branco|p&b)\b"
                     r"|\b(preto e branco|p&b)\b[^.\n]{0,30}\b(não|nao)\b (existe|tem|dá|funciona)", re.I)


def test_ninguem_diz_que_nao_tem_preto_e_branco():
    for nome in ("regras.md", "conteudo-para-forma.md", "conceitos.md"):
        m = NEGA_PB.search(_ler(nome))
        assert not m, "%s ainda diz que não há preto e branco: %r" % (nome, m.group(0))
    assert NEGA_PB.search("O motor não faz preto e branco; apagar é escurecer.")
    assert not NEGA_PB.search("Preto e branco é `saturacao: 0`. Não precisa de mais nada.")


def test_logo_e_elementos_tem_caminho_certo():
    texto = _ler("regras.md")
    for caminho in ("marca/logo", "marca/elementos/"):
        assert caminho in texto, "regras.md não diz onde fica `%s`" % caminho
    assert "cm marca aplicar" in texto and "cm marca mostrar" in texto


def test_assinatura_tem_as_seis_posicoes():
    from motor import marca
    secao = _secoes(_ler("regras.md"))["Depende da marca"]
    assert len(marca.POSICOES) == 6
    for posicao in marca.POSICOES:
        assert "`%s`" % posicao in secao, "a regra da assinatura não dá a posição `%s`" % posicao


# ---------------------------------------------------------------- precisão do que os documentos afirmam

DOCS = ("regras.md", "conteudo-para-forma.md", "conceitos.md")


def test_recorte_sai_igual_a_foto_sem_limite_de_escurecer():
    """O recorte leva o tratamento inteiro da foto de origem: não há mais limite de escurecimento."""
    for nome in DOCS:
        texto = _ler(nome)
        assert "0,25" not in texto, "%s ainda traz o limite de 0,25" % nome
        m = re.search(r"(mas não|não herda|nem)[^.\n]{0,30}`escurecer`", texto)
        assert not m, "%s ainda diz que o recorte não leva o escurecer: %r" % (nome, m.group(0))
    capa = _receitas()["capa"]
    for termo in ("`recorte`", "`desfoque`", "`escurecer`", "`degrade`", "`fundo`"):
        assert termo in _parte(capa, "Variações"), "a variação do recorte não fala de %s" % termo


def test_o_caminho_do_recorte_tem_exemplo_concreto():
    texto = _ler("conteudo-para-forma.md")
    assert "`fotos/.analise/capa.jpg.recorte.png`" in texto and "`fotos/capa.jpg`" in texto


def test_desenho_diz_que_o_svg_e_limpo_e_sem_internet():
    texto = _ler("conceitos.md")
    for termo in ("internet", "script"):
        assert termo in texto, "conceitos.md não fala de %s no svg de um desenho" % termo


def test_realces_nao_promete_salvar_area_estourada():
    texto = _ler("regras.md")
    assert "segura o que está estourado" not in texto
    assert "continua branco" in texto


def test_regra_20_da_as_contas_do_logo():
    secao = _secoes(_ler("regras.md"))["Depende da marca"]
    for conta in ("540 − l ÷ 2", "972 − l", "1280 − a"):
        assert conta in secao, "a regra da assinatura não dá a conta `%s`" % conta
    assert "proporção do arquivo" in secao


def _faixas(padrao, texto):
    m = re.search(padrao, texto)
    assert m, "não achei as faixas no texto: %s" % padrao
    return [int(n) for n in m.groups()]


def test_historia_nao_admite_razao_abaixo_da_tabela():
    """Qualquer par tirado das faixas da receita respeita a razão título ÷ corpo das medidas de partida."""
    historia = _receitas()["historia"]
    c0, c1, f0, f1 = _faixas(r"contexto de (\d+) a (\d+), frase forte de (\d+) a (\d+)", historia)
    assert f0 / float(c1) >= 1.5 and f1 / float(c0) <= 2, "historia: as faixas admitem razão fora de 1,5 a 2"
    (_, _, t0, t1, b0, b1), = [f for f in _escala() if f[0] == 16]
    assert t0 <= f0 and f1 <= t1, "historia: frase forte fora da faixa de título de 16 a 30 palavras"
    assert b0 <= c0 and c1 <= b1, "historia: contexto fora da faixa de corpo de 16 a 30 palavras"
    # em caixa alta vale a exceção escrita em regras.md: título até 46 e razão a partir de 1,25
    f0, f1, c0, c1 = _faixas(r"frase forte desce pra (\d+) a (\d+) e o contexto pra (\d+) a (\d+)", historia)
    excecao = _secoes(_ler("regras.md"))["Medidas de partida"]
    assert "caixa alta" in excecao and "até 46" in excecao and "1,25" in excecao
    assert f0 >= 46 and f0 / float(c1) >= 1.25 and c0 >= 36


def test_tarja_de_titulo_segue_o_tamanho_de_titulo():
    """A linha da tarja na tabela de medidas não pode contradizer as receitas que põem título em tarja,
    e dá a proporção de partida pra frase de apoio não ficar miúda ao lado de um título grande."""
    medidas = _secoes(_ler("regras.md"))["Medidas de partida"]
    linha = [l for l in medidas.splitlines() if l.startswith("| texto dentro de tarja")]
    assert len(linha) == 1 and "título" in linha[0]
    assert "30 a 46" not in linha[0], "a faixa antiga deixava a tarja miúda"
    assert re.search(r"\d+% a \d+% do título", linha[0]), "falta a proporção da tarja em relação ao título do card"


# ---------------------------------------------------------------- a letra do tamanho certo

TIPOGRAFICO_QUIETO = "texto-literario"
# receitas em que o título não sai da escala: a capa (palavra-chave de 2 a 4 vezes o resto), o número
# (o algarismo é o card) e a comparação (dois blocos iguais dividem a altura)
TITULO_FORA_DA_ESCALA = ("capa", "numero", "comparacao")


def _escala():
    """[(de, até, título mín, título máx, corpo mín, corpo máx)] da tabela por quantidade de texto de `regras.md`."""
    medidas = _secoes(_ler("regras.md"))["Medidas de partida"]
    faixas = []
    for de, ate, t0, t1, b0, b1 in re.findall(
            r"^\| (?:até|(\d+) a) (\d+) \| (\d+) a (\d+) \| (\d+) a (\d+) \|$", medidas, re.M):
        faixas.append((int(de or 0), int(ate), int(t0), int(t1), int(b0), int(b1)))
    return faixas


def _textos(card):
    """[(papel, tam, palavras)] de cada texto e tarja do card."""
    saida = []
    for p in card.get("pecas", []):
        campos = p if p["tipo"] == "texto" else p.get("texto") if p["tipo"] == "tarja" else None
        if campos:
            saida.append((campos["papel"], campos["tam"], sum(len(tr["t"].split()) for tr in campos["trechos"])))
    return saida


def _tipograficos():
    """[(slug, card)] dos exemplos só de tipografia: fundo de cor, sem foto, fora o card quieto."""
    saida = []
    for slug, corpo in _receitas().items():
        for card in _blocos_json(corpo) if slug in RECEITAS else []:
            so_cor = (card.get("fundo") or {}).get("tipo", "cor") == "cor"
            if so_cor and not any(p["tipo"] == "foto" for p in card["pecas"]) and card.get("tipo") != TIPOGRAFICO_QUIETO:
                saida.append((slug, card))
    return saida


def test_medidas_tem_a_escala_por_quantidade_de_texto():
    assert _escala() == [(0, 15, 90, 140, 44, 56), (16, 30, 68, 96, 40, 48), (31, 50, 55, 68, 36, 42)]
    texto = _ler("regras.md")
    assert "O texto ocupa o card" in texto, "regras.md não traz o princípio do texto que ocupa o card"
    for termo in ("metade a dois terços", "área calma", "texto-literario", "38%", "`cm medir`"):
        assert termo in texto, "o princípio do texto que ocupa o card não fala de %s" % termo


def test_exemplos_seguem_a_escala():
    """Título e corpo de cada exemplo ficam na faixa da quantidade de texto do card (assinatura e detalhe fora)."""
    escala = _escala()
    assert escala, "não achei a tabela da escala em regras.md"
    vistos = 0
    for slug, corpo in _receitas().items():
        for card in _blocos_json(corpo) if slug in RECEITAS else []:
            if card.get("tipo") == TIPOGRAFICO_QUIETO:
                continue
            textos = _textos(card)
            palavras = sum(n for papel, _, n in textos if papel != "assinatura")
            faixa = [f for f in escala if f[0] <= palavras <= f[1]]
            assert len(faixa) == 1, "%s: %d palavras não cabem em faixa nenhuma" % (slug, palavras)
            _, _, t0, t1, b0, b1 = faixa[0]
            for papel, tam, _ in textos:
                if papel == "titulo" and slug not in TITULO_FORA_DA_ESCALA:
                    assert t0 <= tam <= t1, "%s (%d palavras): título %s fora de %d a %d" % (slug, palavras, tam, t0, t1)
                if papel == "corpo" and slug != "capa":
                    assert b0 <= tam <= b1, "%s (%d palavras): corpo %s fora de %d a %d" % (slug, palavras, tam, b0, b1)
            vistos += 1
    assert vistos >= len(RECEITAS) - 1


@pytest.mark.navegador
def test_receitas_tipograficas_ocupam_o_card(tmp_path, dados):
    """Medido de verdade: nenhum exemplo só de tipografia dispara o A9, e o texto ocupa pelo menos metade da altura."""
    from motor import render
    exemplos = _tipograficos()
    assert set(s for s, _ in exemplos) >= {"lista-no-card", "processo", "numero", "frase-de-efeito", "pergunta-e-resposta"}
    cards = [dict(card, id="c%d" % i, pecas=[dict(p, id="p%d" % j) for j, p in enumerate(card["pecas"], 1)])
             for i, (_, card) in enumerate(exemplos, 1)]
    pasta = str(tmp_path / "prj")
    projeto.gravar(pasta, {"versao": 1, "nome": "receitas", "marca": {}, "cards": cards})
    achados = [a for a in conferir.rodar(pasta) if a["regra"] in ("A9", "E5", "E6")]
    assert achados == [], [a["msg"] for a in achados]
    medidas = render.medir(pasta)
    for (slug, _), card in zip(exemplos, cards):
        # só título e corpo: a fonte do dado no pé e a assinatura não enchem o card
        conta = set(p["id"] for p in card["pecas"]
                    if (p.get("texto") or p).get("papel") in ("titulo", "corpo"))
        caixas = [m for m in medidas if m["card"] == card["id"] and m["peca"] in conta]
        altura = max(m["y"] + m["a"] for m in caixas) - min(m["y"] for m in caixas)
        assert altura >= 0.5 * 1350, "%s: o texto ocupa só %d%% da altura do card" % (slug, 100 * altura / 1350)


# ---------------------------------------------------------------- esquemas

def test_esquemas_existem_e_sao_1080x1350():
    for slug in RECEITAS:
        caminho = os.path.join(ESQUEMAS, slug + ".svg")
        assert os.path.exists(caminho), "falta o esquema %s.svg" % slug
        with open(caminho, encoding="utf-8") as f:
            svg = f.read()
        assert 'viewBox="0 0 1080 1350"' in svg
        ET.fromstring(svg)  # é XML bem formado
        for cor in re.findall(r"#[0-9a-fA-F]{6}\b", svg):
            assert cor[1:3] == cor[3:5] == cor[5:7], "%s.svg: %s não é cinza" % (slug, cor)
    sobrando = set(n for n in os.listdir(ESQUEMAS) if not n.startswith(".")) - set(s + ".svg" for s in RECEITAS)
    assert not sobrando, "esquema sem receita: %s" % ", ".join(sorted(sobrando))


def test_esquemas_correspondem_ao_exemplo_da_receita():
    gerador = _gerador()
    secoes = _receitas()
    for slug in RECEITAS:
        card = _blocos_json(_parte(secoes[slug], "Peças"))[0]
        with open(os.path.join(ESQUEMAS, slug + ".svg"), encoding="utf-8") as f:
            svg = f.read()
        assert len(re.findall(r'class="peca', svg)) == len(card["pecas"]), "%s.svg: caixas diferentes do exemplo" % slug
        assert svg == gerador.svg(card, slug), "%s.svg está velho: rode python tools/gerar_esquemas.py" % slug


# ---------------------------------------------------------------- privacidade

def _arquivos_publicos():
    """Tudo que a skill publica de texto de design: `base/` inteira e o `SKILL.md`, quando existir."""
    arquivos = []
    for pasta, _, nomes in os.walk(BASE):
        arquivos += [os.path.join(pasta, n) for n in nomes if not n.startswith(".")]
    skill_md = os.path.join(SKILL, "SKILL.md")
    if os.path.exists(skill_md):  # só existe depois da Task 9
        arquivos.append(skill_md)
    return arquivos


def _termos_privados():
    """As expressões da lista privada; None se o arquivo não está nesta máquina."""
    if not os.path.exists(TERMOS_PRIVADOS):
        return None
    with open(TERMOS_PRIVADOS, encoding="utf-8") as f:
        linhas = [l.strip() for l in f.read().splitlines()]
    return [l for l in linhas if l and not l.startswith("#")]


def _achados(arquivos, padroes):
    """[(arquivo, trecho)] de cada lugar em que um dos padrões casa, sem diferenciar maiúsculas."""
    achados = []
    for caminho in arquivos:
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        for padrao in padroes:
            m = re.search(padrao, texto, re.I)
            if m:
                achados.append((os.path.basename(caminho), m.group(0)))
    return achados


def _arrobas(texto):
    return ARROBA.findall(texto.replace(ARROBA_GENERICA, ""))


def test_sem_nome_de_cliente():
    padroes = _termos_privados()
    if padroes is None:
        pytest.skip("a lista privada de termos (%s) não está nesta máquina" % os.path.basename(TERMOS_PRIVADOS))
    assert padroes, "a lista privada de termos está vazia"
    arquivos = _arquivos_publicos()
    assert len(arquivos) >= 3 + len(RECEITAS)
    assert _achados(arquivos, padroes) == []


def test_sem_nome_de_cliente_pula_quando_a_lista_nao_existe(monkeypatch, tmp_path):
    monkeypatch.setattr(sys.modules[__name__], "TERMOS_PRIVADOS", str(tmp_path / "nao-existe.txt"))
    with pytest.raises(pytest.skip.Exception, match="lista privada"):
        test_sem_nome_de_cliente()


def test_a_lista_privada_aceita_comentario_e_pega_o_termo(monkeypatch, tmp_path):
    lista = tmp_path / "termos.txt"
    lista.write_text("# comentário\n\n\\bzorblax\\b\n  quixote sa  \n", encoding="utf-8")
    monkeypatch.setattr(sys.modules[__name__], "TERMOS_PRIVADOS", str(lista))
    assert _termos_privados() == ["\\bzorblax\\b", "quixote sa"]
    limpo, sujo = tmp_path / "limpo.md", tmp_path / "sujo.md"
    limpo.write_text("o zorblaxo passou, e o quixote também", encoding="utf-8")
    sujo.write_text("feito pra Zorblax e pra QUIXOTE SA", encoding="utf-8")
    assert _achados([str(limpo)], _termos_privados()) == []
    assert _achados([str(sujo)], _termos_privados()) == [("sujo.md", "Zorblax"), ("sujo.md", "QUIXOTE SA")]


def test_sem_arroba_de_verdade():
    for caminho in _arquivos_publicos():
        with open(caminho, encoding="utf-8") as f:
            arrobas = _arrobas(f.read())
        assert arrobas == [], "%s tem %s (só %s pode)" % (os.path.relpath(caminho, SKILL), arrobas, ARROBA_GENERICA)


@pytest.mark.parametrize("texto, arrobas", [
    ("fale com @suamarca", []), ("e-mail a@b.co", []), ("nota 10 @ 2", []),
    ("siga @fulana", ["@fulana"]), ("@suamarca e @outra_loja", ["@outra_loja"]),
])
def test_a_regra_da_arroba(texto, arrobas):
    assert _arrobas(texto) == arrobas


# ---------------------------------------------------------------- exemplos

def test_cada_receita_tem_um_card_de_exemplo():
    secoes = _receitas()
    for slug in RECEITAS:
        blocos = _blocos_json(_parte(secoes[slug], "Peças"))
        assert blocos, "%s: falta o bloco json em Peças" % slug
        esperado = {"capa": "capa", "fecho": "fecho"}.get(slug, "meio")
        assert blocos[0].get("papel") == esperado, "%s: o exemplo tem que ser um card `%s`" % (slug, esperado)


def test_exemplos_json_passam_na_validacao():
    exemplos = _exemplos()
    assert len(exemplos) >= len(RECEITAS)
    for nome, card in exemplos:
        erros = projeto.validar({"versao": 1, "nome": "x", "cards": [card]})
        assert erros == [], "%s, card %s: %s" % (nome, card.get("tipo"), erros)


def _campos_estranhos(card):
    ruins = []

    def conferir_chaves(onde, obj, permitidas):
        ruins.extend("%s.%s" % (onde, k) for k in obj if k not in permitidas)

    conferir_chaves("card", card, CAMPOS_CARD)
    fundo = card.get("fundo")
    if fundo:
        conferir_chaves("fundo", fundo, CAMPOS_FUNDO[fundo["tipo"]])
        conferir_chaves("fundo.enq", fundo.get("enq", {}), CAMPOS_ENQ)
        conferir_chaves("fundo.trat", fundo.get("trat", {}), CAMPOS_TRAT)
    for i, p in enumerate(card.get("pecas", [])):
        onde = "pecas[%d]" % i
        conferir_chaves(onde, p, CAMPOS_COMUNS | CAMPOS_PECA[p["tipo"]])
        conferir_chaves(onde + ".enq", p.get("enq", {}), CAMPOS_ENQ)
        conferir_chaves(onde + ".trat", p.get("trat", {}), CAMPOS_TRAT)
        conferir_chaves(onde + ".pad", p.get("pad", {}), {"x", "y"})
        conferir_chaves(onde + ".contorno", p.get("contorno") or {}, {"cor", "esp"})
        texto = p if p["tipo"] == "texto" else p.get("texto") if p["tipo"] == "tarja" else None
        if texto:
            if p["tipo"] == "tarja":
                conferir_chaves(onde + ".texto", texto, CAMPOS_TEXTO)
            for j, tr in enumerate(texto["trechos"]):
                conferir_chaves("%s.trechos[%d]" % (onde, j), tr, CAMPOS_TRECHO)
    return ruins


def test_exemplos_so_usam_campos_que_o_motor_conhece():
    for nome, card in _exemplos():
        assert _campos_estranhos(card) == [], "%s, card %s" % (nome, card.get("tipo"))


def test_o_teste_de_campos_pega_erro_de_digitacao():
    card = {"papel": "meio", "pecas": [{"tipo": "texto", "x": 0, "y": 0, "l": 10, "tam": 40, "papel": "corpo",
                                         "alinhameto": "esq", "trechos": [{"t": "a", "voz": "conversa", "negrito": True}]}]}
    assert _campos_estranhos(card) == ["pecas[0].alinhameto", "pecas[0].trechos[0].negrito"]


def _cores(card):
    """Toda cor usada no card (fora de SVG de desenho, que só entende hex)."""
    cores = []
    if card.get("fundo", {}).get("tipo") == "cor":
        cores.append(card["fundo"]["cor"])
    for p in card.get("pecas", []):
        cores += [p.get("cor"), (p.get("contorno") or {}).get("cor")]
        texto = p if p["tipo"] == "texto" else p.get("texto") if p["tipo"] == "tarja" else None
        for tr in (texto or {}).get("trechos", []):
            cores += [tr.get("cor"), tr.get("marca_texto")]
    return [c for c in cores if c is not None]


def test_exemplos_usam_a_paleta_e_fotos_genericas():
    for nome, card in _exemplos():
        for cor in _cores(card):
            assert cor in projeto.NOMES_PALETA, "%s, card %s: cor %s fora da paleta" % (nome, card.get("tipo"), cor)
        fotos = [card["fundo"]] if card.get("fundo", {}).get("tipo") == "foto" else []
        fotos += [p for p in card.get("pecas", []) if p["tipo"] in ("foto", "recorte")]
        for f in fotos:
            assert re.match(r"^fotos/[a-z0-9-]+\.jpg$", f["arquivo"]), "%s: arquivo %s" % (nome, f["arquivo"])
        for p in card.get("pecas", []):
            if p["tipo"] in ("texto", "tarja"):
                texto = p if p["tipo"] == "texto" else p["texto"]
                # sem `cor` o trecho sai em texto_escuro: o exemplo diz a cor sempre, pra ensinar o hábito
                assert all("cor" in tr for tr in texto["trechos"]), "%s, card %s: trecho sem cor" % (nome, card.get("tipo"))


def test_exemplos_obedecem_as_regras_que_ensinam():
    """As regras do conferir que não dependem de medir no navegador: E2, E4, A1, A2, A4 e A6."""
    for nome, card in _exemplos():
        card = dict(card, id="c1", pecas=[dict(p, id="p%d" % i) for i, p in enumerate(card.get("pecas", []), 1)])
        achados = conferir.regras({"versao": 1, "nome": "x", "marca": {}, "cards": [card]}, [], {}, {})
        assert achados == [], "%s, card %s: %s" % (nome, card.get("tipo"), [a["msg"] for a in achados])
