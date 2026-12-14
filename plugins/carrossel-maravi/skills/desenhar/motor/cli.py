"""Linha de comando `cm`. Só lê argumentos e chama o motor; sem lógica de negócio.

Rodar: python .../motor/cli.py <comando> ...
Novos subcomandos: escreva uma função `registrar_xxx(sub)` e coloque em REGISTRADORES.
"""

import argparse
import json
import os
import re
import sys
import traceback

# Rodado como script: sys.path[0] é motor/, então põe a pasta acima (skills/desenhar) pra achar `motor`.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from motor import (buscar, caminhos, canva, colagem, conferir, editorial, estrutura, ficha, fontes, foto, furo, gosto, marca, objeto, origens, previa, revisar,  # noqa: E402
                   projeto, prova, referencia, render, repertorio, servidor, sistema, versao, video)
from motor.fontes import ErroFonte  # noqa: E402
from motor.foto import ErroFoto  # noqa: E402
from motor.marca import ErroMarca  # noqa: E402
from motor.projeto import ErroProjeto  # noqa: E402
from motor.referencia import ErroReferencia  # noqa: E402
from motor.render import ErroFonteFaltando, ErroRender  # noqa: E402
from motor.repertorio import ErroRepertorio  # noqa: E402


def _json(texto):
    try:
        return json.loads(texto)
    except ValueError as e:
        raise ErroProjeto("--json inválido: %s" % e)


def _arquivo_json(caminho):
    try:
        with open(caminho, encoding="utf-8") as f:
            return json.load(f)
    except OSError as e:
        raise ErroProjeto("não consegui abrir %s: %s" % (caminho, e))
    except ValueError as e:
        raise ErroProjeto("%s não é JSON válido: %s" % (caminho, e))


def _conceito(a):
    if a.frase is None and a.ideia is None and a.sem_ideia is None:
        d = projeto.ler(a.prj)
        print("\n".join([d["conceito"]] + [l for l in [projeto.linha_da_ideia(d)] if l]))
        return
    d = projeto.definir_conceito(a.prj, a.frase, ideia=a.ideia, sem_ideia=a.sem_ideia)
    if a.frase is not None:
        print("conceito gravado: %s" % d["conceito"] if d["conceito"] else "conceito apagado")
    if a.ideia is not None:
        print("ideia gravada: %s" % d["ideia"] if d["ideia"] else "ideia apagada")
    if a.sem_ideia is not None:
        print("sem ideia: %s" % d["sem_ideia"] if d["sem_ideia"] else "motivo apagado")


MSG_SEM_IDEIA = ("falta a ideia visual: antes de compor, responda que objeto ou cena mostra esse conteúdo e grave com "
                 'cm conceito "%s" "<frase>" --ideia "<objeto ou cena>". Só se não cabe uma (faz igual a esse post, '
                 'ela pediu só tipografia, a marca proíbe), grave o motivo com --sem-ideia "<motivo>".')


def _compor(a):
    if not projeto.tem_ideia(projeto.ler(a.prj)):
        raise ErroProjeto(MSG_SEM_IDEIA % a.prj)
    linhas = projeto.ids(projeto.compor(a.prj, _arquivo_json(a.arquivo)))
    if linhas:                      # lista vazia: nada a dizer, nem linha em branco
        print(linhas)


def registrar_projeto(sub):
    p = sub.add_parser("novo", help="cria um projeto na pasta atual")
    p.add_argument("nome")
    p.set_defaults(func=lambda a: print(projeto.novo(os.getcwd(), a.nome)))

    p = sub.add_parser("compor", help="substitui todos os cards pelos de um arquivo .json e imprime os ids "
                                      "(pede a ideia visual antes: cm conceito --ideia)")
    p.add_argument("prj")
    p.add_argument("arquivo")
    p.set_defaults(func=_compor)

    p = sub.add_parser("ler", help="mostra o projeto.json")
    p.add_argument("prj")
    p.set_defaults(func=lambda a: print(json.dumps(projeto.ler(a.prj), ensure_ascii=False, indent=2)))

    p = sub.add_parser("conceito", help="grava o conceito visual do carrossel e a ideia visual (sem nada: mostra)")
    p.add_argument("prj")
    p.add_argument("frase", nargs="?")
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--ideia", metavar="objeto ou cena", help="o objeto ou a cena que mostra o conteúdo")
    grupo.add_argument("--sem-ideia", metavar="motivo", help="por que este carrossel não tem ideia visual")
    p.set_defaults(func=_conceito)

    p = sub.add_parser("resumo", help="uma linha por card")
    p.add_argument("prj")
    p.set_defaults(func=lambda a: print(projeto.resumo(a.prj)))

    card = sub.add_parser("card", help="operações de card").add_subparsers(dest="acao", required=True, metavar="ação")
    p = card.add_parser("adicionar")
    p.add_argument("prj")
    p.add_argument("--json", required=True, dest="dados")
    p.add_argument("--posicao", type=int)
    p.set_defaults(func=lambda a: print(projeto.adicionar_card(a.prj, _json(a.dados), a.posicao)))
    p = card.add_parser("mudar", help="muda papel, tipo ou fundo do card sem mexer nas peças")
    p.add_argument("prj")
    p.add_argument("card")
    p.add_argument("--json", required=True, dest="dados")
    p.set_defaults(func=lambda a: projeto.mudar_card(a.prj, a.card, _json(a.dados)))
    p = card.add_parser("remover")
    p.add_argument("prj")
    p.add_argument("card")
    p.set_defaults(func=lambda a: projeto.remover_card(a.prj, a.card))
    p = card.add_parser("mover")
    p.add_argument("prj")
    p.add_argument("card")
    p.add_argument("posicao", type=int)
    p.set_defaults(func=lambda a: projeto.mover_card(a.prj, a.card, a.posicao))
    p = card.add_parser("duplicar")
    p.add_argument("prj")
    p.add_argument("card")
    p.set_defaults(func=lambda a: print(projeto.duplicar_card(a.prj, a.card)))

    peca = sub.add_parser("peca", help="operações de peça").add_subparsers(dest="acao", required=True, metavar="ação")
    p = peca.add_parser("adicionar")
    p.add_argument("prj")
    p.add_argument("card")
    p.add_argument("--json", required=True, dest="dados")
    p.add_argument("--posicao", type=int)
    p.set_defaults(func=lambda a: print(projeto.adicionar_peca(a.prj, a.card, _json(a.dados), a.posicao)))
    p = peca.add_parser("mudar")
    p.add_argument("prj")
    p.add_argument("card")
    p.add_argument("peca")
    p.add_argument("--json", required=True, dest="dados")
    p.set_defaults(func=lambda a: projeto.mudar_peca(a.prj, a.card, a.peca, _json(a.dados)))
    p = peca.add_parser("remover")
    p.add_argument("prj")
    p.add_argument("card")
    p.add_argument("peca")
    p.set_defaults(func=lambda a: projeto.remover_peca(a.prj, a.card, a.peca))


def _caminhos(a):
    _exigir_projeto(a.prj)
    if a.acao == "salvar":
        cards = caminhos.salvar(a.prj, a.nome, a.conceito, a.ideia, _arquivo_json(a.arquivo))
        print("\n".join("%s: %s" % (a.nome, linha) for linha in projeto.ids(cards).splitlines()))
    elif a.acao == "folha":
        print(caminhos.folha(a.prj))
    elif a.acao == "escolher":
        print(caminhos.escolher(a.prj, a.nome))
    elif a.json:
        _mostrar(caminhos.listar(a.prj))
    else:
        print(caminhos.descrever(caminhos.listar(a.prj)))


def registrar_caminhos(sub):
    acoes = sub.add_parser("caminhos", help="três caminhos antes de compor (seguro, ousado, fora): só a capa e o card "
                           "2 de cada; salvar, folha, escolher, listar").add_subparsers(dest="acao", required=True,
                                                                                         metavar="ação")
    p = acoes.add_parser("salvar", help="guarda (ou troca) um caminho com os 2 cards de um arquivo .json")
    p.add_argument("prj")
    p.add_argument("nome", choices=projeto.NOMES_CAMINHO)
    p.add_argument("--conceito", required=True, help="a frase do conceito deste caminho")
    p.add_argument("--ideia", required=True, metavar="objeto ou cena", help="a ideia visual deste caminho")
    p.add_argument("--json", required=True, dest="arquivo", metavar="arquivo.json",
                   help="a lista com a capa e o card 2, no formato dos cards do compor")
    p.set_defaults(func=_caminhos)
    p = acoes.add_parser("folha", help="desenha os caminhos lado a lado em previa/caminhos.jpg e imprime o caminho")
    p.add_argument("prj")
    p.set_defaults(func=_caminhos)
    p = acoes.add_parser("escolher", help="grava o conceito e a ideia do caminho no projeto e imprime o arquivo com "
                         "os 2 cards dele (o começo do cards.json)")
    p.add_argument("prj")
    p.add_argument("nome")
    p.set_defaults(func=_caminhos)
    p = acoes.add_parser("listar", help="os caminhos salvos e qual foi escolhido")
    p.add_argument("prj")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_caminhos)


def _gosto(a):
    if a.acao == "marcar":
        _exigir_projeto(a.prj)
        r = gosto.marcar(a.prj, a.card, a.voto, a.nota, imagem=not a.sem_imagem)
        print("%s: card %d (%s), na gaveta do gosto da marca %s" % (gosto.NOMES_VOTO[r["voto"]], r["posicao"],
                                                                   r["card"], r["marca"]))
    elif a.acao == "desmarcar":
        _exigir_projeto(a.prj)
        tirou = gosto.desmarcar(a.prj, a.card)
        print("desmarcado: card %s" % a.card if tirou else "o card %s não estava marcado" % a.card)
    elif a.acao == "imagem":
        _exigir_projeto(a.prj)
        print(gosto.desenhar(a.prj, a.card) or "o card %s não está marcado" % a.card)
    elif a.acao == "ver":
        r = gosto.ver(a.marca, a.pagina)
        if r is None:
            print("nada marcado ainda" if a.pagina == 1 else "a página %d passou do fim" % a.pagina)
            return
        print(r["folha"])
        fora = ["%d %s" % (n, gosto.NOMES_VOTO[v]) for v, n in r["fora"].items() if n]
        if fora:
            print("ficaram de fora %s, das mais antigas: --pagina %d mostra" % (" e ".join(fora), a.pagina + 1))
    elif a.json:
        _mostrar(gosto.listar(a.marca))
    else:
        print(gosto.descrever(gosto.listar(a.marca)))


def registrar_gosto(sub):
    acoes = sub.add_parser("gosto", help="gostei / não gostei de cada card, guardado por marca na gaveta particular"
                           ).add_subparsers(dest="acao", required=True, metavar="ação")
    p = acoes.add_parser("marcar", help="marca um card (o número ou o id) com gostei ou nao (marcar de novo troca)")
    p.add_argument("prj")
    p.add_argument("card", help="o número do card (3) ou o id (c3)")
    p.add_argument("voto", choices=gosto.VOTOS)
    p.add_argument("--nota", default="", help="por quê, numa linha")
    p.add_argument("--sem-imagem", action="store_true", help="não desenha o PNG agora (fica pra depois)")
    p.set_defaults(func=_gosto)
    p = acoes.add_parser("desmarcar", help="tira a marcação de um card")
    p.add_argument("prj")
    p.add_argument("card")
    p.set_defaults(func=_gosto)
    p = acoes.add_parser("ver", help="folha de contato dos gostei e dos não gostei, com a nota (imprime o caminho)")
    p.add_argument("marca", nargs="?", help="sem marca: todas")
    p.add_argument("--pagina", type=int, default=1, help="as %d mais novas de cada voto por folha; 2: as seguintes"
                   % gosto.POR_FOLHA)
    p.set_defaults(func=_gosto)
    p = acoes.add_parser("listar", help="as marcações, da mais nova pra mais velha")
    p.add_argument("marca", nargs="?", help="sem marca: todas")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_gosto)
    p = acoes.add_parser("imagem", help="desenha de novo o PNG da marcação de um card (a tela usa)")
    p.add_argument("prj")
    p.add_argument("card")
    p.set_defaults(func=_gosto)


def _marca_criar(a):
    parcial = _json(a.dados) if a.dados else {}
    if not isinstance(parcial, dict):
        raise ErroMarca("--json precisa ser um objeto")
    parcial["nome"] = a.nome
    print(marca.salvar(marca.completar(parcial)))


def _marca_mudar(a):
    print(marca.mudar(a.nome, _json(a.dados)))


def _marca_elementos(a):
    if not a.trazer:
        marca.ler(a.nome)           # marca que não existe é erro, não "nenhum elemento"
        print("\n".join(marca.elementos(a.nome)) or "nenhum elemento")
        return
    r = marca.trazer_elementos(a.nome, a.trazer)
    print("\n".join(r["trazidos"]))
    for nome, motivo in r["recusados"]:
        print("ficou de fora: %s (%s)" % (nome, motivo))


def _fonte_listar(a):
    lista = fontes.listar(a.busca)
    if a.json:
        _mostrar(lista)
    elif a.busca:
        print(fontes.descrever(lista) or "nenhuma família tem “%s” no nome" % a.busca.strip())
    elif a.todas:
        print(fontes.descrever(lista))
    else:
        print(fontes.resumir(lista))


def _fonte_conferir(a):
    faltam = fontes.faltando(marca.conferir_do_projeto(projeto.ler(a.prj)["marca"]))
    if faltam:
        raise ErroFonteFaltando("faltam fontes: %s. Use: fonte adicionar <arquivo> com o arquivo de cada uma."
                                % ", ".join(faltam))
    print("todas as fontes da marca estão disponíveis")


def _mostrar(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def registrar_marca(sub):
    mc = sub.add_parser("marca", help="identidade de marca (criar, listar, mostrar, mudar, elementos, aplicar, sugerir)"
                        ).add_subparsers(dest="acao", required=True, metavar="ação")
    p = mc.add_parser("criar", help="guarda uma marca (o que faltar fica com o padrão)")
    p.add_argument("nome")
    p.add_argument("--json", dest="dados", help="marca parcial em JSON")
    p.set_defaults(func=_marca_criar)
    p = mc.add_parser("listar", help="lista as marcas guardadas")
    p.set_defaults(func=lambda a: print("\n".join(marca.listar()) or "nenhuma marca salva"))
    p = mc.add_parser("mostrar", help="mostra uma marca guardada")
    p.add_argument("nome")
    p.set_defaults(func=lambda a: _mostrar(dict(marca.ler(a.nome), elementos=marca.elementos(a.nome))))
    p = mc.add_parser("mudar", help="muda campos de uma marca guardada (só o que vier no --json muda)")
    p.add_argument("nome")
    p.add_argument("--json", required=True, dest="dados",
                   help='os campos que mudam; {"observacoes": "+ texto"} acrescenta uma observação')
    p.set_defaults(func=_marca_mudar)
    p = mc.add_parser("elementos", help="lista os elementos da marca, ou traz imagens e SVGs pra ela com --trazer")
    p.add_argument("nome")
    p.add_argument("--trazer", nargs="+", metavar="origem", help="arquivo ou pasta de imagens e SVGs")
    p.set_defaults(func=_marca_elementos)
    p = mc.add_parser("aplicar", help="copia a marca para o projeto")
    p.add_argument("prj")
    p.add_argument("nome")
    p.set_defaults(func=lambda a: marca.aplicar(a.prj, a.nome))
    p = mc.add_parser("sugerir", help="fontes e cores de um PDF ou imagem")
    p.add_argument("arquivo")
    p.set_defaults(func=lambda a: _mostrar(marca.sugerir(a.arquivo)))

    ft = sub.add_parser("fonte", help="fontes").add_subparsers(dest="acao", required=True, metavar="ação")
    p = ft.add_parser("adicionar", help="guarda um .ttf/.otf")
    p.add_argument("arquivo")
    p.set_defaults(func=lambda a: _mostrar(fontes.adicionar(a.arquivo)))
    p = ft.add_parser("listar", help="as famílias do plugin e as que você adicionou, com os pesos de cada uma")
    p.add_argument("--todas", action="store_true", help="também as instaladas no computador")
    p.add_argument("--busca", metavar="trecho", help="só as que têm o trecho no nome, das três origens")
    p.add_argument("--json", action="store_true", help="em JSON, sempre com as três origens")
    p.set_defaults(func=_fonte_listar)
    p = ft.add_parser("conferir", help="diz se faltam fontes da marca do projeto")
    p.add_argument("prj")
    p.set_defaults(func=_fonte_conferir)


def registrar_render(sub):
    p = sub.add_parser("medir", help="mede os textos e grava a altura real de cada um (JSON)")
    p.add_argument("prj")
    p.set_defaults(func=lambda a: _mostrar(render.medir(a.prj)))

    p = sub.add_parser("exportar", help="exporta os cards: png põe em exportados/ um PNG por card (e um MP4 pro "
                                        "card com vídeo); canva: um PDF que abre editável no Canva")
    p.add_argument("prj")
    p.add_argument("formato", choices=["png", "canva"])
    p.add_argument("--json", action="store_true", help="a saída em JSON")
    p.set_defaults(func=_exportar)


def _exportar(a):
    if a.formato == "png":
        saidas = render.exportar(a.prj)
        if a.json:
            _mostrar(saidas)
        else:
            print("\n".join(saidas))
        return
    r = canva.gerar(a.prj)
    if a.json:
        _mostrar(r)
        return
    linhas = [r["pdf"]]
    tem = [f["familia"] for f in r["fontes"] if f["o_canva_tem"]]
    falta = [f["familia"] for f in r["fontes"] if not f["o_canva_tem"]]
    if tem:
        linhas.append("o Canva já tem: " + ", ".join(tem))
    if falta:
        linhas.append("suba no Canva antes de importar: " + ", ".join(falta))
    linhas += ["- " + aviso for aviso in r["avisos"]]
    print("\n".join(linhas))


def _correcao(a):
    """(pessoa, rosto) do --json que acompanha o --corrigir."""
    exemplo = '--json \'{"pessoa": {"x": 0.5, "y": 0, "l": 0.5, "a": 1}, "rosto": null}\''
    if not isinstance(a.json, str):
        raise ErroFoto("--corrigir precisa da correção em %s (null = não tem)" % exemplo)
    try:
        dados = json.loads(a.json)
    except ValueError as e:
        raise ErroFoto("--json inválido: %s" % e)
    if not isinstance(dados, dict) or "pessoa" not in dados or "rosto" not in dados:
        raise ErroFoto("a correção precisa das duas chaves, pessoa e rosto (null = não tem): %s" % exemplo)
    return dados["pessoa"], dados["rosto"]


def _exigir_projeto(prj):
    if not os.path.isfile(os.path.join(prj, projeto.ARQUIVO)):
        raise ErroProjeto("%s não é a pasta de um projeto (falta o %s). Crie com cm novo ou confira o caminho."
                          % (prj, projeto.ARQUIVO))


def _fotos(a):
    _exigir_projeto(a.prj)
    if a.trazer:
        for origem in a.trazer:
            buscar.trazer(origem, a.prj)
    if a.corrigir:
        pessoa, rosto = _correcao(a)
        print(foto.descrever(os.path.basename(a.corrigir), foto.corrigir(a.prj, a.corrigir, pessoa, rosto)))
        return
    if a.descartar_correcao:
        r = foto.descartar_correcao(a.prj, a.descartar_correcao)
        print(foto.descrever(os.path.basename(a.descartar_correcao), r))
        return
    if a.ver:
        print(os.path.normpath(os.path.join(os.path.abspath(a.prj), foto.conferencia(a.prj))))
        return
    pasta = os.path.join(a.prj, "fotos")
    nomes = sorted(n for n in os.listdir(pasta) if foto.eh_foto(n) or video.eh_video(n)) \
        if os.path.isdir(pasta) else []
    if not video.ffmpeg() and any(video.eh_video(n) for n in nomes):
        print("os vídeos ficam sem análise: " + video.SEM_FFMPEG, file=sys.stderr)
        nomes = [n for n in nomes if not video.eh_video(n)]
    resultados = [(n, foto.analisar(a.prj, n, refazer=a.refazer)) for n in nomes]
    if a.json:
        _mostrar([dict({"arquivo": "fotos/" + n}, **r) for n, r in resultados])
    else:
        for n, r in resultados:
            print(foto.descrever(n, r))


def registrar_fotos(sub):
    p = sub.add_parser("fotos", help="traz e analisa as fotos e vídeos do projeto (pessoa, rosto, área calma, luz)")
    p.add_argument("prj")
    p.add_argument("--trazer", nargs="+", metavar="origem",
                   help="arquivo, pasta ou link do Google Drive (foto ou vídeo: mp4, mov, m4v, webm)")
    p.add_argument("--refazer", action="store_true", help="ignora a análise guardada (a correção manual fica)")
    p.add_argument("--json", nargs="?", const=True, default=False, metavar="correção",
                   help="saída em JSON; com --corrigir, a correção {\"pessoa\": …, \"rosto\": …}")
    acao = p.add_mutually_exclusive_group()
    acao.add_argument("--ver", action="store_true",
                      help="grava a folha de conferência (fotos/.analise/conferencia.jpg) e imprime o caminho")
    acao.add_argument("--corrigir", metavar="arquivo", help="grava a pessoa e o rosto certos de uma foto de fotos/")
    acao.add_argument("--descartar-correcao", metavar="arquivo", help="volta a foto à análise automática")
    p.set_defaults(func=_fotos)


def _furo(a):
    _exigir_projeto(a.prj)
    r = furo.medir(a.prj, a.arquivo)
    if a.json:
        _mostrar(r)
    else:
        print(furo.descrever(r))


def registrar_furo(sub):
    p = sub.add_parser("furo", help="a caixa do furo transparente de um PNG de moldura do projeto, em px do card")
    p.add_argument("prj")
    p.add_argument("arquivo", help="caminho dentro do projeto, como marca/elementos/moldura.png")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_furo)


def _conferir(a):
    achados = conferir.rodar(a.prj)
    if a.json:
        _mostrar(achados)
    else:
        print(conferir.formatar(achados, conferir.cards_de(a.prj)))
    if any(x["nivel"] == "erro" for x in achados):
        a.saida = 1


def registrar_conferir(sub):
    p = sub.add_parser("conferir", help="confere o carrossel contra as regras de design (1 se houver erro)")
    p.add_argument("prj")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_conferir)


def registrar_previa(sub):
    p = sub.add_parser("previa", help="folha de contato com todos os cards (imprime o caminho da imagem)")
    p.add_argument("prj")
    p.set_defaults(func=lambda a: print(os.path.normpath(os.path.join(os.path.abspath(a.prj), previa.gerar(a.prj)["folha"]))))


def _intervalo(texto):
    m = re.match(r"^\s*(\d+)\s*(?:-\s*(\d+))?\s*$", texto or "")
    if not m:
        raise ErroReferencia("--paginas precisa de um intervalo como 1-200 (ou um número só)")
    return int(m.group(1)), int(m.group(2) or m.group(1))


def _referencia_guardar(a):
    paginas = _intervalo(a.paginas) if a.paginas else None
    r = referencia.guardar(a.marca, a.origem, a.rotulo, paginas)
    if a.json:
        _mostrar(r)
        return
    print("\n".join(r["folhas"]))
    print(referencia.descrever(r["resumo"]))


_COMO = {"achado": "quadro achado", "inteiro": "inteiro (já tinha a proporção de um post)", "caixa": "caixa dada"}


def _referencia_trazer(a):
    paginas = _intervalo(a.paginas) if a.paginas else None
    recortar = a.caixa if a.caixa is not None else ("auto" if a.recortar else None)
    r = origens.trazer(a.marca, a.origem, a.rotulo, paginas, a.de, recortar=recortar, proporcao=a.proporcao)
    if a.json:
        _mostrar(r)
    elif r["guardado"]:
        for c in r["recortes"]:
            print("%s: %s, %s" % (c["origem"], _COMO[c["como"]],
                                  "proporção livre: confira na folha" if c["proporcao"] == "livre" else c["proporcao"]))
        print("\n".join(r["guardado"]["folhas"]))
        print(referencia.descrever(r["guardado"]["resumo"]))
    for p in r["pendentes"]:
        print("%s: %s" % (p["origem"], p["frase"]), file=sys.stderr)
    if r["pendentes"]:
        a.saida = 4


def _referencia_listar(a):
    for r in referencia.listar(a.marca):
        print("%s: %d páginas, %s%s" % (r["rotulo"], r["paginas"],
                                        "com medidas de texto" if r["medidas_de_texto"] else "só imagem",
                                        ", de " + ", ".join(r["de"]) if r["de"] else ""))


def _referencia_estilo(a):
    if a.gravar:
        try:
            with open(a.gravar, encoding="utf-8") as f:
                texto = f.read()
        except OSError as e:
            raise ErroReferencia("não consegui abrir %s: %s" % (a.gravar, e))
        print(referencia.gravar_estilo(a.marca, texto))
        duvidas = ficha.conferir(a.marca, texto)["duvidas"]
        print("%d dúvida%s em aberto: %s" % (len(duvidas), "s" if len(duvidas) > 1 else "", ", ".join(duvidas))
              if duvidas else "nenhuma dúvida em aberto")
        return
    texto = referencia.estilo(a.marca)
    if a.identidade:
        if texto is None:
            raise ErroReferencia("a marca não tem estilo aprendido: grave a ficha com cm referencia estilo <marca> "
                                 "--gravar <arquivo>")
        if not ficha.e_ficha(texto):
            raise ErroReferencia("o estilo.md desta marca é de antes da ficha: a identidade só sai de uma ficha "
                                 "(cm referencia ficha <marca>, depois --gravar)")
        _mostrar(ficha.identidade(texto))
        return
    print("a marca não tem estilo aprendido" if texto is None else texto)   # é uma resposta, não um erro: sai com 0


def _referencia_estrutura(a):
    paginas = _intervalo(a.paginas) if a.paginas else None
    if a.rascunho:
        _mostrar(estrutura.rascunho(a.marca, a.rotulo, paginas))
    elif a.gravar:
        try:
            with open(a.gravar, encoding="utf-8") as f:
                dados = json.load(f)
        except OSError as e:
            raise ErroReferencia("não consegui abrir %s: %s" % (a.gravar, e))
        except ValueError as e:
            raise ErroReferencia("%s não é JSON válido: %s" % (a.gravar, e))
        print(estrutura.gravar(a.marca, a.rotulo, dados))
    else:
        guardada = estrutura.ler(a.marca, a.rotulo, paginas)
        if guardada is None:   # é uma resposta, não um erro: sai com 0
            print("a referência %s não tem estrutura guardada dessas páginas: comece com --rascunho" % a.rotulo)
        else:
            _mostrar(guardada)


def _linha_de_comparar(texto):
    """`nome=pasta[#A-B]` -> (nome, [caminhos])."""
    nome, igual, pasta = texto.partition("=")
    if not igual or not nome.strip() or not pasta:
        raise ErroReferencia("cada linha do comparar é nome=pasta (ou nome=pasta#A-B), e veio %r" % texto)
    m = re.match(r"^(.*)#(\d+)(?:-(\d+))?$", pasta)
    intervalo = None
    if m:
        pasta, intervalo = m.group(1), (int(m.group(2)), int(m.group(3) or m.group(2)))
    return nome.strip(), prova.imagens_de(pasta, intervalo)


def _referencia_comparar(a):
    if len(a.linha) < 2:
        raise ErroReferencia("pra comparar são duas linhas ou mais: referência=<pasta> amostra=<pasta>")
    prova.comparar(a.destino, [_linha_de_comparar(t) for t in a.linha])
    print(a.destino)


def registrar_referencia(sub):
    rf = sub.add_parser("referencia", help="aprende o estilo de uma marca a partir de designs existentes"
                        ).add_subparsers(dest="acao", required=True, metavar="ação")
    p = rf.add_parser("guardar", help="guarda e mede PDFs, imagens ou pastas de imagens (imprime as folhas de contato)")
    p.add_argument("marca")
    p.add_argument("origem", nargs="+", help="PDF, imagem ou pasta de imagens")
    p.add_argument("--rotulo", help="nome da referência (padrão: ref-1, ref-2…; repetir substitui)")
    p.add_argument("--paginas", metavar="A-B", help="só estas páginas, de um PDF único (o limite é 600 por chamada)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_referencia_guardar)
    p = rf.add_parser("trazer", help="traz links (Drive, imagem, PDF), arquivos e pastas e guarda como o guardar; "
                      "o que não traz sozinho sai em stderr com o que fazer (código 4)")
    p.add_argument("marca")
    p.add_argument("origem", nargs="+", help="link, PDF, imagem ou pasta de imagens")
    p.add_argument("--rotulo", help="nome da referência (padrão: ref-1, ref-2…; repetir substitui)")
    p.add_argument("--paginas", metavar="A-B", help="só estas páginas, de um PDF único (o limite é 600 por chamada)")
    p.add_argument("--de", metavar="endereço", help="o link de onde vieram os arquivos (prints de um post)")
    p.add_argument("--recortar", action="store_true", help="prints de tela: guarda só o quadro do post de cada um")
    p.add_argument("--caixa", metavar="x,y,l,a", help="a caixa do post em fração do print, a mesma pra todos "
                   "(já implica --recortar)")
    p.add_argument("--proporcao", choices=["4:5", "3:4", "1:1"], help="acerta o quadro recortado nesta proporção")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_referencia_trazer)
    p = rf.add_parser("listar", help="as referências guardadas da marca (e de que link vieram)")
    p.add_argument("marca")
    p.set_defaults(func=_referencia_listar)
    p = rf.add_parser("ficha", help="o que o motor mediu nas referências e a ficha de estilo a preencher")
    p.add_argument("marca")
    p.set_defaults(func=lambda a: print(ficha.esqueleto(a.marca), end=""))
    p = rf.add_parser("estilo", help="mostra o estilo.md da marca; --gravar confere e grava uma ficha, "
                      "--identidade imprime o JSON da marca que sai dela")
    p.add_argument("marca")
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--gravar", metavar="arquivo.md")
    grupo.add_argument("--identidade", action="store_true", help="a marca parcial pra cm marca criar ou mudar")
    p.set_defaults(func=_referencia_estilo)
    p = rf.add_parser("estrutura", help="o modelo de estrutura de um post da referência, card a card, pra fazer "
                      "igual (sem opção: mostra o guardado)")
    p.add_argument("marca")
    p.add_argument("rotulo", help="o rótulo da referência (um post)")
    p.add_argument("--paginas", metavar="A-B", help="só estas páginas da referência (os números delas)")
    grupo = p.add_mutually_exclusive_group()
    grupo.add_argument("--rascunho", action="store_true", help="imprime o rascunho que sai das medidas, em JSON")
    grupo.add_argument("--gravar", metavar="arquivo.json", help="confere e guarda o modelo corrigido")
    p.set_defaults(func=_referencia_estrutura)
    p = rf.add_parser("amostra", help="prepara o projeto de uma amostra a partir de um carrossel da referência: "
                      "fotos de mentira e, de PDF, o texto")
    p.add_argument("marca")
    p.add_argument("rotulo", help="o rótulo da referência (um carrossel)")
    p.add_argument("prj", help="a pasta do projeto da amostra (cm novo)")
    p.add_argument("--paginas", metavar="A-B", help="só estas páginas da referência (os números delas)")
    p.set_defaults(func=lambda a: print(prova.descrever(prova.amostra(
        a.marca, a.rotulo, a.prj, _intervalo(a.paginas) if a.paginas else None))))
    p = rf.add_parser("comparar", help="o lado a lado: uma linha de miniaturas por pasta (imprime o caminho)")
    p.add_argument("destino", metavar="saida.jpg", help="o JPG do lado a lado")   # `saida` é o código de saída
    p.add_argument("linha", nargs="+", metavar="nome=pasta[#A-B]", help="duas ou mais: a referência e a amostra")
    p.set_defaults(func=_referencia_comparar)


def _repertorio_listar(a):
    lista = repertorio.listar()
    if a.json or a.json_geral:
        _mostrar(dict({"existe": lista is not None, "pasta": repertorio.pasta()},
                      **(lista or {"catalogos": [], "elementos": []})))
    else:
        print(repertorio.descrever(lista))


def _repertorio_guardar(a):
    r = repertorio.guardar(a.origem)
    print("\n".join("guardado: " + n for n in r["guardados"]))
    for nome, motivo in r["recusados"]:
        print("ficou de fora: %s (%s)" % (nome, motivo))


def registrar_repertorio(sub):
    rp = sub.add_parser("repertorio", help="a sua gaveta particular de formas e elementos (sem ação: lista)")
    rp.add_argument("--json", action="store_true", dest="json_geral", help="a lista em JSON")
    rp.set_defaults(func=_repertorio_listar, json=False)
    acoes = rp.add_subparsers(dest="acao", metavar="ação")
    p = acoes.add_parser("listar", help="os catálogos (nome, tamanho, título) e os elementos da gaveta")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_repertorio_listar)
    p = acoes.add_parser("mostrar", help="imprime um catálogo da gaveta")
    p.add_argument("nome", help="o nome do catálogo, com ou sem .md")
    p.set_defaults(func=lambda a: print(repertorio.mostrar(a.nome), end=""))
    p = acoes.add_parser("guardar", help="copia catálogos .md, imagens e SVGs pra gaveta (o de mesmo nome é trocado)")
    p.add_argument("origem", nargs="+", help="arquivo ou pasta")
    p.set_defaults(func=_repertorio_guardar)
    p = acoes.add_parser("usar", help="copia um elemento da gaveta pro projeto e imprime o caminho pra peça")
    p.add_argument("prj")
    p.add_argument("elemento")
    p.set_defaults(func=lambda a: print(repertorio.usar(a.prj, a.elemento)))


def _servir(a):
    _exigir_projeto(a.prj)
    try:
        servidor.servir(a.prj, porta=a.porta, abrir=not a.sem_abrir)
    except OSError as e:   # a porta pedida está ocupada (ou não pode ser usada)
        raise ErroProjeto("não consegui ligar a tela na porta %d (%s): tire o --porta pra usar uma livre"
                          % (a.porta, e.strerror or e))


def registrar_tela(sub):
    p = sub.add_parser("servir", help="abre a tela de ajuste do projeto no navegador (Ctrl+C fecha)")
    p.add_argument("prj")
    p.add_argument("--porta", type=int, default=0, help="a porta em 127.0.0.1 (padrão: uma livre)")
    p.add_argument("--sem-abrir", action="store_true", help="só liga a tela e imprime o endereço")
    p.set_defaults(func=_servir)


def _versao(a):
    if not a.checar:
        if a.json:
            _mostrar({"instalada": versao.instalada()})
        else:
            print(versao.instalada())
        return
    try:                # o aviso nunca atrapalha o carrossel: qualquer problema é silêncio, código 0
        r = versao.checar()
    except Exception:
        return
    if a.json:
        _mostrar(r)
    elif r["aviso"]:
        print(r["aviso"])


def registrar_versao(sub):
    p = sub.add_parser("versao", help="a versão instalada; --checar avisa se tem versão nova (consulta 1 vez por dia)")
    p.add_argument("--checar", action="store_true", help="compara com a versão publicada e imprime o aviso, se tiver")
    p.add_argument("--json", action="store_true", help="a saída em JSON")
    p.set_defaults(func=_versao)


def _recorte_objeto(a):
    _exigir_projeto(a.prj)
    r = objeto.recortar(a.prj, a.foto, objeto.ler_ponto(a.ponto), objeto.ler_caixa(a.caixa), a.motor)
    if a.json:
        _mostrar(r)
        return
    print(r["arquivo"])
    print(objeto.descrever(r))


def registrar_recorte(sub):
    acoes = sub.add_parser("recorte", help="recorta o objeto de uma foto (produto, xícara, livro, planta) num PNG "
                           "transparente").add_subparsers(dest="acao", required=True, metavar="ação")
    p = acoes.add_parser("objeto", help="grava recortes/<foto>-<chave>.png e imprime o caminho, pra peça desenho")
    p.add_argument("prj")
    p.add_argument("foto", help="a foto de fotos/ (o nome, ou fotos/nome.jpg)")
    dica = p.add_mutually_exclusive_group()
    dica.add_argument("--ponto", metavar="x,y", help="fica com o objeto que contém este ponto (frações da foto)")
    dica.add_argument("--caixa", metavar="x,y,l,a", help="recorta só dentro desta caixa (frações da foto)")
    p.add_argument("--motor", choices=objeto.MOTORES, default="auto",
                   help="auto (padrão: o Vision no Mac 14+, senão o modelo), vision ou onnx")
    p.add_argument("--json", action="store_true", help="a saída em JSON (caminho, tamanho, onde fica na foto)")
    p.set_defaults(func=_recorte_objeto)


def _colagem(a):
    _exigir_projeto(a.prj)
    area = colagem.ler_area(a.area) if a.area else None
    r = colagem.montar(a.prj, a.card, a.fotos, area, a.variacao, a.semente, gravar=not a.so_mostrar)
    if a.json:
        _mostrar(r)
        return
    print(json.dumps(r["pecas"], ensure_ascii=False, indent=2))
    ar = r["area"]
    print("colagem %s (variação %d, semente %d) no card %s, na área %d,%d,%d,%d (%s)%s" % (
        r["arranjo"], r["variacao"], r["semente"], r["card"], ar["x"], ar["y"], ar["l"], ar["a"], r["motivo"],
        "" if r["gravado"] else ": só mostrei, não gravei"))
    for aviso in r["avisos"]:
        print("aviso: " + aviso)



def _editorial(a):
    try:
        params = json.loads(a.json or "{}")
    except ValueError as e:
        raise SystemExit("--json inválido: %s" % e)
    m = None
    if a.prj:
        _exigir_projeto(a.prj)
        m = projeto.ler(a.prj).get("marca")
    try:
        pecas = editorial.montar(a.peca, params, m)
    except editorial.ErroEditorial as e:
        raise SystemExit("cm editorial %s: %s" % (a.peca, e))
    if a.prj and a.card:
        with projeto.trava(a.prj):
            dados = projeto.ler(a.prj)
            card = colagem._card(dados, a.card)
            card["pecas"].extend(pecas)
            projeto._dar_ids_peca(card)
            projeto.gravar(a.prj, dados)
            pecas = card["pecas"][-len(pecas):]
        print(json.dumps(pecas, ensure_ascii=False, indent=2))
        print("%d peça(s) da %s no card %s, por cima das outras (rode cm medir)" % (len(pecas), a.peca, card["id"]))
    else:
        print(json.dumps(pecas, ensure_ascii=False, indent=2))


def registrar_editorial(sub):
    p = sub.add_parser("editorial", help="peças prontas da colagem editorial: alcas, janela, polaroide, post, "
                                         "teclas, citacao (imprime as peças; com --prj e --card, grava no card)")
    p.add_argument("peca", choices=sorted(editorial.PECAS))
    p.add_argument("--json", help="os parâmetros (veja base/pecas.md, seção Peças prontas da colagem editorial)")
    p.add_argument("--prj", help="o projeto: as cores da marca valem por nome")
    p.add_argument("--card", help="o card (número ou id) onde gravar; sem ele, só imprime")
    p.set_defaults(func=_editorial)

def registrar_colagem(sub):
    p = sub.add_parser("colagem", help="monta uma colagem (fotos e recortes sobrepostos, levemente girados) num card")
    p.add_argument("prj")
    p.add_argument("card", help="o card, pelo número (2) ou pelo id (c2)")
    p.add_argument("--fotos", nargs="+", required=True, metavar="arquivo",
                   help="fotos de fotos/ e PNGs do cm recorte objeto (recortes/…), de 2 a 12")
    p.add_argument("--area", metavar="x,y,l,a", help="a área da colagem em px do card (padrão: fora do texto)")
    p.add_argument("--variacao", type=int, choices=sorted(colagem.VARIACOES), default=1,
                   help="1 espalhada, 2 pilha, 3 diagonal")
    p.add_argument("--semente", type=int, default=0, help="outro número, outro arranjo (o mesmo número repete)")
    p.add_argument("--so-mostrar", action="store_true", help="só imprime as peças, sem gravar no card")
    p.add_argument("--json", action="store_true", help="a saída em JSON (peças, área, avisos)")
    p.set_defaults(func=_colagem)


def _revisar(a):
    _exigir_projeto(a.prj)
    if any(v is not None for v in (a.achou, a.mudou, a.mais_fraco)):
        import datetime
        r = projeto.anotar_revisao(a.prj, achou=a.achou, mudou=a.mudou, mais_fraco=a.mais_fraco,
                                   quando=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"))
        if a.json:
            _mostrar(r)
        else:
            print("revisão gravada no projeto: " + "; ".join("%s: %s" % (k.replace("_", " "), v) for k, v in r.items()
                                                             if k != "quando"))
        return
    r = revisar.rodar(a.prj)
    if a.json:
        _mostrar(r)
    else:
        print(revisar.formatar(a.prj, r))


def registrar_revisar(sub):
    p = sub.add_parser("revisar", help="revisão de diretora de arte antes de mostrar: folha previa/revisao.jpg e os "
                       "números (escala, texto, arranjo repetido, ideia, capa no feed)")
    p.add_argument("prj")
    p.add_argument("--achou", metavar="texto", help="grava no projeto o que a revisão achou (uma frase)")
    p.add_argument("--mudou", metavar="texto", help="grava no projeto o que a revisão mudou (uma frase)")
    p.add_argument("--mais-fraco", dest="mais_fraco", metavar="card", help="grava qual foi o card mais fraco")
    p.add_argument("--json", action="store_true", help="a saída em JSON")
    p.set_defaults(func=_revisar)


REGISTRADORES = [registrar_projeto, registrar_caminhos, registrar_gosto, registrar_marca, registrar_render, registrar_fotos, registrar_furo,
                 registrar_conferir, registrar_previa, registrar_referencia, registrar_repertorio, registrar_tela,
                 registrar_versao, registrar_recorte, registrar_colagem, registrar_editorial, registrar_revisar]


ACOES_CAMINHOS = ("salvar", "folha", "escolher", "listar")
ACOES_RECORTE = ("objeto",)
ACOES_DO_GRUPO = {"caminhos": ACOES_CAMINHOS, "recorte": ACOES_RECORTE}


def _ordem_dos_caminhos(argv):
    """`cm caminhos <prj> <ação>` (e `cm recorte <prj> objeto …`) também vale: vira `cm <grupo> <ação> <prj>` (a
    ordem dos outros grupos)."""
    acoes = ACOES_DO_GRUPO.get(argv[0]) if argv else None
    if acoes and len(argv) >= 3 and argv[1] not in acoes and argv[2] in acoes:
        return [argv[0], argv[2], argv[1]] + argv[3:]
    return argv


def main(argv=None):
    argv = _ordem_dos_caminhos(list(sys.argv[1:] if argv is None else argv))
    parser = argparse.ArgumentParser(prog="cm", description="carrossel maravi")
    sub = parser.add_subparsers(dest="comando", required=True, metavar="comando")
    for registrar in REGISTRADORES:
        registrar(sub)
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except ErroFonteFaltando as e:
        print(str(e), file=sys.stderr)
        return 3
    except (ErroProjeto, ErroMarca, ErroFonte, ErroRender, ErroFoto, ErroReferencia, ErroRepertorio) as e:
        print(str(e), file=sys.stderr)
        return 2
    except Exception as e:  # defeito do plugin: uma linha simples; o traceback só pra quem pedir
        if os.environ.get("CARROSSEL_MARAVI_DEBUG") == "1":
            traceback.print_exc()
        primeira = (str(e).splitlines() or [""])[0]
        print("deu um erro inesperado no plugin: %s: %s" % (type(e).__name__, primeira), file=sys.stderr)
        return 70
    return getattr(args, "saida", 0)


if __name__ == "__main__":
    sistema.saida_em_utf8()
    sys.exit(main())
