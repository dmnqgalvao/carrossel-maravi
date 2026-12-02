"""Três caminhos antes de desenhar o carrossel inteiro: seguro, ousado e fora da caixa.

Cada caminho é um conceito, uma ideia visual e só dois cards (a capa e o card 2). Ficam no próprio projeto.json,
no campo `caminhos` (os cards de verdade, em `cards`, não são tocados), e o escolhido no campo `caminho`. A folha
põe os três lado a lado numa imagem só (`previa/caminhos.jpg`); escolher grava o conceito e a ideia do caminho no
projeto e deixa os dois cards dele em `caminho-escolhido.json`, pra servirem de começo do `cards.json`."""

import copy
import json
import os
import shutil
import tempfile

from PIL import Image, ImageDraw, ImageFont

from motor import gravar_por_troca, projeto
from motor.projeto import CAMINHO_MISTURADO, CARDS_DO_CAMINHO, NOMES_CAMINHO, ErroConflito, ErroProjeto

MISTURADO = CAMINHO_MISTURADO

ROTULOS = {"seguro": "seguro", "ousado": "ousado", "fora": "fora da caixa"}
ARQUIVO_ESCOLHIDO = "caminho-escolhido.json"
FOLHA = "caminhos.jpg"          # em previa/

COLUNA_L = 400
MARGEM = 16
ROTULO_TAM = 26
IDEIA_TAM = 17
IDEIA_LINHAS = 3
QUALIDADE = 88


def _nome(nome):
    if nome not in NOMES_CAMINHO:
        raise ErroProjeto("o caminho é seguro, ousado ou fora (veio %r)" % (nome,))
    return nome


def _frase(campo, v):
    if not isinstance(v, str) or not v.strip():
        raise ErroProjeto("o caminho precisa de %s: uma frase, não vazia" % campo)
    return v.strip()


@projeto._travado
def salvar(pasta, nome, conceito, ideia, cards):
    """Guarda (ou troca) o caminho `nome` com os 2 cards, validados como os do `cm compor`; devolve os cards com os
    ids. Salvar um caminho abre uma escolha nova: o escolhido volta a ser nenhum."""
    _nome(nome)
    conceito, ideia = _frase("conceito", conceito), _frase("ideia", ideia)
    if not isinstance(cards, list) or len(cards) != CARDS_DO_CAMINHO:
        raise ErroProjeto("o caminho tem %d cards, a capa e o card 2 (vieram %s)"
                          % (CARDS_DO_CAMINHO, len(cards) if isinstance(cards, list) else "outra coisa"))
    novos = copy.deepcopy(cards)
    projeto._dar_ids(novos)
    erros = projeto.validar({"versao": projeto.VERSAO, "nome": "caminho", "cards": novos}, exigir_ids=True)
    if erros:
        raise ErroProjeto("os cards do caminho %s estão inválidos:\n%s" % (nome, "\n".join(erros)))
    faltam = projeto.conferir_arquivos(pasta, novos)
    if faltam:
        raise ErroProjeto("\n".join(faltam))
    dados = projeto.ler(pasta)
    dados["caminhos"][nome] = {"conceito": conceito, "ideia": ideia, "cards": novos}
    dados["caminho"] = ""
    projeto.gravar(pasta, dados)
    return novos


@projeto._travado
def escolher(pasta, nome, base=None):
    """Grava o conceito e a ideia do caminho no projeto, marca ele como o escolhido e grava os 2 cards dele em
    `caminho-escolhido.json` (devolve o caminho desse arquivo). Com `base` (a versão do projeto em que a tela se
    baseou), levanta ErroConflito se o projeto mudou depois dela."""
    if base is not None:
        atual = projeto.versao(pasta)
        if atual != base:
            raise ErroConflito(projeto.ler(pasta), atual)
    dados = projeto.ler(pasta)
    if not isinstance(nome, str) or nome not in dados["caminhos"]:
        salvos = ", ".join(n for n in NOMES_CAMINHO if n in dados["caminhos"]) or "nenhum"
        raise ErroProjeto("o projeto não tem o caminho %r (os salvos: %s)" % (nome, salvos))
    c = dados["caminhos"][nome]
    dados.update(conceito=c["conceito"], ideia=c["ideia"], sem_ideia="", caminho=nome)
    projeto.gravar(pasta, dados)
    arquivo = os.path.join(os.path.abspath(pasta), ARQUIVO_ESCOLHIDO)
    texto = json.dumps(c["cards"], ensure_ascii=False, indent=2) + "\n"

    def escrever(tmp):
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(texto)
    gravar_por_troca(arquivo, escrever)
    return arquivo


def _salvos(dados):
    return [(n, dados["caminhos"][n]) for n in NOMES_CAMINHO if n in dados["caminhos"]]


def listar(pasta):
    """{"escolhido": nome ou "", "caminhos": [{nome, rotulo, conceito, ideia, escolhido}]} na ordem seguro, ousado, fora."""
    dados = projeto.ler(pasta)
    return {"escolhido": dados["caminho"],
            "caminhos": [{"nome": n, "rotulo": ROTULOS[n], "conceito": c["conceito"], "ideia": c["ideia"],
                          "escolhido": dados["caminho"] == n} for n, c in _salvos(dados)]}


def descrever(lista):
    if not lista["caminhos"]:
        return "nenhum caminho salvo"
    misturado = ["escolhido: misturado (o carrossel foi composto misturando os caminhos)"] if lista["escolhido"] == MISTURADO else []
    return "\n".join(misturado + ["%s%s: %s · ideia: %s" % (c["nome"], " (escolhido)" if c["escolhido"] else "",
                                                           c["conceito"], c["ideia"]) for c in lista["caminhos"]])


# ---------------------------------------------------------------- a folha

def _fonte(tam, negrito):
    from motor.previa import FONTE
    f = ImageFont.truetype(FONTE, tam)
    try:
        f.set_variation_by_name("Bold" if negrito else "Regular")
    except Exception:  # sem suporte a fonte variável: segue no peso padrão
        pass
    return f


def _quebrar(texto, fonte, largura, maximo):
    """As linhas do texto que cabem na largura (no máximo `maximo`; a última ganha … se sobrar)."""
    linhas, atual = [], ""
    for palavra in texto.split():
        tentativa = (atual + " " + palavra).strip()
        if atual and fonte.getlength(tentativa) > largura:
            linhas.append(atual)
            atual = palavra
        else:
            atual = tentativa
    if atual:
        linhas.append(atual)
    if len(linhas) > maximo:
        linhas = linhas[:maximo]
        while linhas[-1] and fonte.getlength(linhas[-1] + "…") > largura:
            linhas[-1] = linhas[-1][:-1]
        linhas[-1] = linhas[-1].rstrip() + "…"
    return linhas


def montar_folha(colunas):
    """colunas: [(rótulo, ideia, caminho da capa, caminho do card 2)] -> a imagem: uma coluna por caminho, com o
    rótulo em amarelo, a ideia em letra pequena, a capa em cima e o card 2 embaixo."""
    from motor.previa import AMARELO, FUNDO
    rotulo_f, ideia_f = _fonte(ROTULO_TAM, True), _fonte(IDEIA_TAM, False)
    card_a = round(COLUNA_L * 1350 / 1080)
    cabeca = ROTULO_TAM + 10 + IDEIA_LINHAS * (IDEIA_TAM + 5) + 10
    largura = len(colunas) * (COLUNA_L + MARGEM) + MARGEM
    altura = MARGEM + cabeca + card_a + MARGEM + card_a + MARGEM
    folha = Image.new("RGB", (largura, altura), FUNDO)
    desenho = ImageDraw.Draw(folha)
    for i, (rotulo, ideia, capa, card2) in enumerate(colunas):
        x = MARGEM + i * (COLUNA_L + MARGEM)
        desenho.text((x, MARGEM), rotulo, font=rotulo_f, fill=AMARELO)
        y = MARGEM + ROTULO_TAM + 10
        for linha in _quebrar(ideia, ideia_f, COLUNA_L, IDEIA_LINHAS):
            desenho.text((x, y), linha, font=ideia_f, fill="#e8e8e8")
            y += IDEIA_TAM + 5
        for j, caminho in enumerate((capa, card2)):
            with Image.open(caminho) as im:
                mini = im.convert("RGB").resize((COLUNA_L, card_a), Image.LANCZOS)
            topo = MARGEM + cabeca + j * (card_a + MARGEM)
            folha.paste(mini, (x, topo))
            # um fio em volta: card escuro não some no fundo da folha
            desenho.rectangle((x - 1, topo - 1, x + COLUNA_L, topo + card_a), outline="#5a5a5a")
    return folha


def folha(pasta):
    """Desenha os 2 cards de cada caminho e grava a folha lado a lado em previa/caminhos.jpg; devolve o caminho."""
    from motor.render import ErroRender, Sessao, pasta_de_saida
    pasta = os.path.abspath(pasta)
    salvos = _salvos(projeto.ler(pasta))
    if not salvos:
        raise ErroProjeto("o projeto não tem nenhum caminho salvo: salve com cm caminhos <prj> salvar")
    desenhar = []
    for nome, c in salvos:   # os ids ganham o nome do caminho: os seis cards vão juntos pra mesma página
        for card in c["cards"]:
            desenhar.append(dict(card, id="%s-%s" % (nome, card["id"])))
    destino = pasta_de_saida(pasta, "previa")
    tmp = tempfile.mkdtemp(prefix="cm-caminhos-")
    try:
        with Sessao(pasta, cards=desenhar) as s:
            pngs = s.png(tmp, escala=0.5)
        colunas = [(ROTULOS[nome], c["ideia"], pngs[2 * i], pngs[2 * i + 1]) for i, (nome, c) in enumerate(salvos)]
        imagem = montar_folha(colunas)
        os.makedirs(destino, exist_ok=True)
        saida = os.path.join(destino, FOLHA)
        gravar_por_troca(saida, lambda t: imagem.save(t, "JPEG", quality=QUALIDADE))
    except OSError as e:
        raise ErroRender("não consegui gravar a folha dos caminhos em %s (%s)" % (destino, e.strerror or e))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return saida
