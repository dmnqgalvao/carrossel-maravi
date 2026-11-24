"""Linha de comando `cm`. Só lê argumentos e chama o motor; sem lógica de negócio.

Rodar: python .../motor/cli.py <comando> ...
Novos subcomandos: escreva uma função `registrar_xxx(sub)` e coloque em REGISTRADORES.
"""

import argparse
import json
import os
import sys

# Rodado como script: sys.path[0] é motor/, então põe a pasta acima (skills/desenhar) pra achar `motor`.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from motor import buscar, conferir, fontes, foto, marca, previa, projeto, render  # noqa: E402
from motor.fontes import ErroFonte  # noqa: E402
from motor.foto import ErroFoto  # noqa: E402
from motor.marca import ErroMarca  # noqa: E402
from motor.projeto import ErroProjeto  # noqa: E402
from motor.render import ErroFonteFaltando, ErroRender  # noqa: E402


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


def registrar_projeto(sub):
    p = sub.add_parser("novo", help="cria um projeto na pasta atual")
    p.add_argument("nome")
    p.set_defaults(func=lambda a: print(projeto.novo(os.getcwd(), a.nome)))

    p = sub.add_parser("compor", help="substitui todos os cards por os de um arquivo .json")
    p.add_argument("prj")
    p.add_argument("arquivo")
    p.set_defaults(func=lambda a: projeto.compor(a.prj, _arquivo_json(a.arquivo)))

    p = sub.add_parser("ler", help="mostra o projeto.json")
    p.add_argument("prj")
    p.set_defaults(func=lambda a: print(json.dumps(projeto.ler(a.prj), ensure_ascii=False, indent=2)))

    p = sub.add_parser("resumo", help="uma linha por card")
    p.add_argument("prj")
    p.set_defaults(func=lambda a: print(projeto.resumo(a.prj)))

    card = sub.add_parser("card", help="operações de card").add_subparsers(dest="acao", required=True, metavar="ação")
    p = card.add_parser("adicionar")
    p.add_argument("prj")
    p.add_argument("--json", required=True, dest="dados")
    p.add_argument("--posicao", type=int)
    p.set_defaults(func=lambda a: print(projeto.adicionar_card(a.prj, _json(a.dados), a.posicao)))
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


def _marca_criar(a):
    parcial = _json(a.dados) if a.dados else {}
    if not isinstance(parcial, dict):
        raise ErroMarca("--json precisa ser um objeto")
    parcial["nome"] = a.nome
    print(marca.salvar(marca.completar(parcial)))


def _fonte_conferir(a):
    faltam = fontes.faltando(marca.completar(projeto.ler(a.prj)["marca"]))
    if faltam:
        raise ErroFonte("faltam fontes: %s. Use: fonte adicionar <arquivo> com o arquivo de cada uma." % ", ".join(faltam))
    print("todas as fontes da marca estão disponíveis")


def _mostrar(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=2))


def registrar_marca(sub):
    mc = sub.add_parser("marca", help="identidade de marca").add_subparsers(dest="acao", required=True, metavar="ação")
    p = mc.add_parser("criar", help="guarda uma marca (o que faltar fica com o padrão)")
    p.add_argument("nome")
    p.add_argument("--json", dest="dados", help="marca parcial em JSON")
    p.set_defaults(func=_marca_criar)
    p = mc.add_parser("listar")
    p.set_defaults(func=lambda a: print("\n".join(marca.listar())))
    p = mc.add_parser("mostrar")
    p.add_argument("nome")
    p.set_defaults(func=lambda a: _mostrar(dict(marca.ler(a.nome), elementos=marca.elementos(a.nome))))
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
    p = ft.add_parser("conferir", help="diz se faltam fontes da marca do projeto")
    p.add_argument("prj")
    p.set_defaults(func=_fonte_conferir)


def registrar_render(sub):
    p = sub.add_parser("medir", help="mede os textos e grava a altura real de cada um (JSON)")
    p.add_argument("prj")
    p.set_defaults(func=lambda a: _mostrar(render.medir(a.prj)))

    p = sub.add_parser("exportar", help="exporta os cards (PNG em exportados/)")
    p.add_argument("prj")
    p.add_argument("formato", choices=["png"])
    p.set_defaults(func=lambda a: print("\n".join(render.png(a.prj))))


def _fotos(a):
    if a.trazer:
        for origem in a.trazer:
            buscar.trazer(origem, a.prj)
    pasta = os.path.join(a.prj, "fotos")
    nomes = sorted(n for n in os.listdir(pasta) if foto.eh_foto(n)) if os.path.isdir(pasta) else []
    resultados = [(n, foto.analisar(a.prj, n, refazer=a.refazer)) for n in nomes]
    if a.json:
        _mostrar([dict({"arquivo": "fotos/" + n}, **r) for n, r in resultados])
    else:
        for n, r in resultados:
            print(foto.descrever(n, r))


def registrar_fotos(sub):
    p = sub.add_parser("fotos", help="traz e analisa as fotos do projeto (pessoa, rosto, área calma, luz)")
    p.add_argument("prj")
    p.add_argument("--trazer", nargs="+", metavar="origem", help="arquivo, pasta ou link do Google Drive")
    p.add_argument("--refazer", action="store_true", help="ignora a análise guardada")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=_fotos)


def _conferir(a):
    achados = conferir.rodar(a.prj)
    if a.json:
        _mostrar(achados)
    else:
        print(conferir.formatar(achados))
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
    p.set_defaults(func=lambda a: print(os.path.join(os.path.abspath(a.prj), previa.gerar(a.prj)["folha"])))


REGISTRADORES = [registrar_projeto, registrar_marca, registrar_render, registrar_fotos, registrar_conferir,
                 registrar_previa]


def main(argv=None):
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
    except (ErroProjeto, ErroMarca, ErroFonte, ErroRender, ErroFoto) as e:
        print(str(e), file=sys.stderr)
        return 2
    return getattr(args, "saida", 0)


if __name__ == "__main__":
    sys.exit(main())
