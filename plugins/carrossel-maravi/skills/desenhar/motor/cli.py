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

from motor import projeto  # noqa: E402
from motor.projeto import ErroProjeto  # noqa: E402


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


REGISTRADORES = [registrar_projeto]


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cm", description="carrossel maravi")
    sub = parser.add_subparsers(dest="comando", required=True, metavar="comando")
    for registrar in REGISTRADORES:
        registrar(sub)
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except ErroProjeto as e:
        print(str(e), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
