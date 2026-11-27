/* carrossel maravi: o estado da tela, em funções puras (sem DOM, sem servidor).
 *
 * A fonte da verdade é o projeto.json em disco. A tela guarda S.base (o projeto como estava na versão
 * S.versao), S.pendentes (operações que o servidor ainda não confirmou) e S.atual = base + pendentes, que é
 * o que ela desenha. Cada gesto vira uma operação com o valor INTEIRO de cada campo de primeiro nível que
 * mudou (o `trat` inteiro, os `trechos` inteiros):
 *
 *   {op:"peca", card, peca, campos}   {op:"card", card, campos}   {op:"ordem", ids}
 *   {op:"card+", card, pos}   {op:"card-", card}   {op:"peca+", card, peca, pos}   {op:"peca-", card, peca}
 *   {op:"camadas", card, ids}   a ordem nova das peças do card (a primeira fica mais ao fundo)
 *   {op:"lote", ops}
 *
 * Em `campos`, um valor `undefined` apaga o campo (é o que a inversa usa pra um campo que não existia).
 *
 *   Tela.estado.criar(projeto, versao) -> S
 *   Tela.estado.aplicar(projeto, op) -> projeto novo (o original não muda)
 *   Tela.estado.inversa(projeto, op) -> op que desfaz `op` aplicada a `projeto`
 *   Tela.estado.fazer(S, op, chave)   aplica, põe na fila e no histórico (mesma chave a menos de 1,5 s junta)
 *   Tela.estado.desfazer(S) / refazer(S) -> bool (a operação vai pra fila como uma nova)
 *   Tela.estado.rebase(base, deles, pendentes) -> {pendentes, descartados: [{op, motivo}]}
 *   Tela.estado.novoId(lista, prefixo) -> o primeiro livre: c1, c2… (lista de ids ou de objetos com id)
 *   Tela.estado.igual(a, b)   igualdade funda, sem ligar pra ordem das chaves
 */
(function () {
  "use strict";

  var JUNTAR_MS = 1500;
  var MAX_PASSOS = 200;

  function copia(v) {
    return v === undefined ? undefined : JSON.parse(JSON.stringify(v));
  }

  function igual(a, b) {
    if (a === b) return true;
    if (a === null || b === null || typeof a !== "object" || typeof b !== "object") return false;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    if (Array.isArray(a)) {
      if (a.length !== b.length) return false;
      for (var i = 0; i < a.length; i++) if (!igual(a[i], b[i])) return false;
      return true;
    }
    var ka = Object.keys(a).filter(function (k) {
      return a[k] !== undefined;
    });
    var kb = Object.keys(b).filter(function (k) {
      return b[k] !== undefined;
    });
    if (ka.length !== kb.length) return false;
    for (var j = 0; j < ka.length; j++) {
      if (!Object.prototype.hasOwnProperty.call(b, ka[j]) || !igual(a[ka[j]], b[ka[j]])) return false;
    }
    return true;
  }

  function novoId(lista, prefixo) {
    var usados = {};
    (lista || []).forEach(function (x) {
      usados[x && typeof x === "object" ? x.id : x] = true;
    });
    var n = 1;
    while (usados[prefixo + n]) n++;
    return prefixo + n;
  }

  // ---------------------------------------------------------------- achar

  function indiceCard(projeto, id) {
    var cards = projeto.cards || [];
    for (var i = 0; i < cards.length; i++) if (cards[i].id === id) return i;
    return -1;
  }

  function acharCard(projeto, id) {
    var i = indiceCard(projeto, id);
    return i < 0 ? null : projeto.cards[i];
  }

  function indicePeca(card, id) {
    var pecas = (card && card.pecas) || [];
    for (var i = 0; i < pecas.length; i++) if (pecas[i].id === id) return i;
    return -1;
  }

  function acharPeca(projeto, cardId, pecaId) {
    var c = acharCard(projeto, cardId);
    var j = indicePeca(c, pecaId);
    return j < 0 ? null : c.pecas[j];
  }

  function entre(pos, max) {
    if (typeof pos !== "number" || pos > max) return max;
    return pos < 0 ? 0 : pos;
  }

  function porCampos(obj, campos) {
    Object.keys(campos).forEach(function (k) {
      if (campos[k] === undefined) delete obj[k];
      else obj[k] = copia(campos[k]);
    });
  }

  function antigos(obj, campos) {
    var r = {};
    Object.keys(campos).forEach(function (k) {
      r[k] = copia(obj[k]);
    });
    return r;
  }

  // ---------------------------------------------------------------- aplicar e inversa

  // a lista de objetos com id na ordem de `ids`; o que não está em `ids` vai pro fim, na ordem de antes
  function reordenar(lista, ids) {
    var lugar = {};
    ids.forEach(function (id, k) {
      lugar[id] = k;
    });
    var fora = ids.length;
    return lista
      .map(function (x, k) {
        return { x: x, k: x.id in lugar ? lugar[x.id] : fora + k };
      })
      .sort(function (a, b) {
        return a.k - b.k;
      })
      .map(function (y) {
        return y.x;
      });
  }

  function idsDasPecas(card) {
    return ((card && card.pecas) || []).map(function (p) {
      return p.id;
    });
  }

  // muda `p` (já uma cópia) no lugar; operação cujo alvo sumiu não faz nada
  function aplicarEm(p, op) {
    var c, i, j;
    switch (op.op) {
      case "peca":
        var peca = acharPeca(p, op.card, op.peca);
        if (peca) porCampos(peca, op.campos || {});
        break;
      case "card":
        c = acharCard(p, op.card);
        if (c) porCampos(c, op.campos || {});
        break;
      case "ordem":
        p.cards = reordenar(p.cards, op.ids);
        break;
      case "camadas":
        c = acharCard(p, op.card);
        if (c) c.pecas = reordenar(c.pecas || [], op.ids);
        break;
      case "card+":
        p.cards.splice(entre(op.pos, p.cards.length), 0, copia(op.card));
        break;
      case "card-":
        i = indiceCard(p, op.card);
        if (i >= 0) p.cards.splice(i, 1);
        break;
      case "peca+":
        c = acharCard(p, op.card);
        if (c) {
          c.pecas = c.pecas || [];
          c.pecas.splice(entre(op.pos, c.pecas.length), 0, copia(op.peca));
        }
        break;
      case "peca-":
        c = acharCard(p, op.card);
        j = indicePeca(c, op.peca);
        if (j >= 0) c.pecas.splice(j, 1);
        break;
      case "lote":
        op.ops.forEach(function (sub) {
          aplicarEm(p, sub);
        });
        break;
      default:
        throw new Error("operação desconhecida: " + op.op);
    }
  }

  function aplicar(projeto, op) {
    var p = copia(projeto);
    p.cards = p.cards || [];
    aplicarEm(p, op);
    return p;
  }

  var NADA = { op: "lote", ops: [] };

  function inversa(projeto, op) {
    var c, i, j;
    switch (op.op) {
      case "peca":
        var peca = acharPeca(projeto, op.card, op.peca);
        return peca ? { op: "peca", card: op.card, peca: op.peca, campos: antigos(peca, op.campos || {}) } : NADA;
      case "card":
        c = acharCard(projeto, op.card);
        return c ? { op: "card", card: op.card, campos: antigos(c, op.campos || {}) } : NADA;
      case "ordem":
        return {
          op: "ordem",
          ids: (projeto.cards || []).map(function (x) {
            return x.id;
          }),
        };
      case "camadas":
        c = acharCard(projeto, op.card);
        return c ? { op: "camadas", card: op.card, ids: idsDasPecas(c) } : NADA;
      case "card+":
        return { op: "card-", card: op.card.id };
      case "card-":
        i = indiceCard(projeto, op.card);
        return i < 0 ? NADA : { op: "card+", card: copia(projeto.cards[i]), pos: i };
      case "peca+":
        return acharCard(projeto, op.card) ? { op: "peca-", card: op.card, peca: op.peca.id } : NADA;
      case "peca-":
        c = acharCard(projeto, op.card);
        j = indicePeca(c, op.peca);
        return j < 0 ? NADA : { op: "peca+", card: op.card, peca: copia(c.pecas[j]), pos: j };
      case "lote":
        var atual = projeto;
        var invs = [];
        op.ops.forEach(function (sub) {
          invs.unshift(inversa(atual, sub));
          atual = aplicar(atual, sub);
        });
        return { op: "lote", ops: invs };
      default:
        throw new Error("operação desconhecida: " + op.op);
    }
  }

  // ---------------------------------------------------------------- fila e histórico

  function criar(projeto, versao) {
    return {
      base: copia(projeto),
      versao: versao,
      pendentes: [],
      atual: copia(projeto),
      passos: [], // [{op, inv, chave, quando}], o último é o próximo a desfazer
      refeitos: [], // o que o desfazer tirou, pro refazer
      agora: function () {
        return Date.now();
      },
    };
  }

  // card+ e peca+ sem id ganham um aqui, pra que a inversa saiba o que tirar
  function comIds(S, op) {
    if (op.op === "card+" && !op.card.id) {
      op = copia(op);
      op.card.id = novoId(S.atual.cards, "c");
    } else if (op.op === "peca+" && !op.peca.id) {
      op = copia(op);
      op.peca.id = novoId((acharCard(S.atual, op.card) || {}).pecas, "p");
    }
    return op;
  }

  function executar(S, op) {
    S.atual = aplicar(S.atual, op);
    S.pendentes.push(op);
  }

  function fazer(S, op, chave) {
    op = comIds(S, op);
    var inv = inversa(S.atual, op);
    executar(S, op);
    S.refeitos = [];
    var agora = S.agora();
    var ultimo = S.passos[S.passos.length - 1];
    if (chave && ultimo && ultimo.chave === chave && agora - ultimo.quando < JUNTAR_MS) {
      ultimo.op = { op: "lote", ops: [ultimo.op, op] };
      ultimo.inv = { op: "lote", ops: [inv, ultimo.inv] };
      ultimo.quando = agora;
      return;
    }
    S.passos.push({ op: op, inv: inv, chave: chave || null, quando: agora });
    if (S.passos.length > MAX_PASSOS) S.passos.shift();
  }

  function desfazer(S) {
    var passo = S.passos.pop();
    if (!passo) return false;
    executar(S, passo.inv);
    S.refeitos.push(passo);
    return true;
  }

  function refazer(S) {
    var passo = S.refeitos.pop();
    if (!passo) return false;
    executar(S, passo.op);
    passo.chave = null; // não junta com o próximo gesto
    S.passos.push(passo);
    return true;
  }

  // ---------------------------------------------------------------- rebase (o servidor disse 409)

  function idsDe(projeto) {
    return (projeto.cards || []).map(function (c) {
      return c.id;
    });
  }

  // os campos que o Claude mudou entre `antes` e `depois` (objetos que podem faltar: aí ninguém mudou)
  function mudouLa(antes, depois, k) {
    return !!antes && !!depois && !igual(antes[k], depois[k]);
  }

  /* Reaplica as pendentes da tela por cima do projeto que o Claude gravou (`deles`), contra o `base`
   * em que elas se basearam. Campo que o Claude não mudou fica com o da tela; campo que ele mudou fica o
   * dele (e entra nos descartados); peça ou card que sumiu descarta a operação; a ordem só volta se a
   * dele é a do base (e as camadas de um card, se as peças dele estão na ordem do base); apagar um card (ou peça) que ele mudou é descartado; card ou peça nova com id que
   * já existe ganha id novo (e as operações seguintes acompanham). */
  function rebase(base, deles, pendentes) {
    var atual = copia(deles);
    atual.cards = atual.cards || [];
    var saida = [];
    var descartados = [];
    var novosCards = {}; // id velho -> id novo
    var novasPecas = {}; // card + " " + peça velha -> peça nova
    var ordemIgual = igual(idsDe(base), idsDe(deles));

    function descartar(op, motivo) {
      descartados.push({ op: op, motivo: motivo });
      return null;
    }

    function renomear(op) {
      op = copia(op);
      if (op.op === "lote") {
        op.ops = op.ops.map(renomear);
        return op;
      }
      if (typeof op.card === "string" && novosCards[op.card]) op.card = novosCards[op.card];
      if (typeof op.peca === "string") {
        var chave = op.card + " " + op.peca;
        if (novasPecas[chave]) op.peca = novasPecas[chave];
      }
      if (op.op === "camadas") {
        op.ids = op.ids.map(function (id) {
          return novasPecas[op.card + " " + id] || id;
        });
      }
      return op;
    }

    function umaSo(op) {
      var c, campos, perdidos, achou;
      switch (op.op) {
        case "peca":
        case "card":
          var ehPeca = op.op === "peca";
          achou = ehPeca ? acharPeca(atual, op.card, op.peca) : acharCard(atual, op.card);
          if (!achou) return descartar(op, ehPeca ? "a peça sumiu" : "o card sumiu");
          var antes = ehPeca ? acharPeca(base, op.card, op.peca) : acharCard(base, op.card);
          var depois = ehPeca ? acharPeca(deles, op.card, op.peca) : acharCard(deles, op.card);
          campos = {};
          perdidos = {};
          var sobrou = false;
          var perdeu = false;
          Object.keys(op.campos || {}).forEach(function (k) {
            if (mudouLa(antes, depois, k)) {
              perdidos[k] = op.campos[k];
              perdeu = true;
            } else {
              campos[k] = op.campos[k];
              sobrou = true;
            }
          });
          if (perdeu) {
            var ida = copia(op);
            ida.campos = perdidos;
            descartar(ida, "o Claude mudou o mesmo campo");
          }
          if (!sobrou) return null;
          var r = copia(op);
          r.campos = campos;
          return r;
        case "ordem":
          if (!ordemIgual) return descartar(op, "o Claude mudou a ordem dos cards");
          return op;
        case "camadas":
          if (!acharCard(atual, op.card)) return descartar(op, "o card sumiu");
          if (!igual(idsDasPecas(acharCard(base, op.card)), idsDasPecas(acharCard(deles, op.card)))) {
            return descartar(op, "o Claude mudou as camadas do card");
          }
          return op;
        case "card+":
          if (acharCard(atual, op.card.id)) {
            var novo = novoId(atual.cards, "c");
            novosCards[op.card.id] = novo;
            op = copia(op);
            op.card.id = novo;
          }
          return op;
        case "card-":
          if (!acharCard(atual, op.card)) return descartar(op, "o card sumiu");
          var cb = acharCard(base, op.card);
          var cd = acharCard(deles, op.card);
          if (cb && cd && !igual(cb, cd)) return descartar(op, "o Claude mudou o card");
          return op;
        case "peca+":
          c = acharCard(atual, op.card);
          if (!c) return descartar(op, "o card sumiu");
          if (indicePeca(c, op.peca.id) >= 0) {
            var nova = novoId(c.pecas, "p");
            novasPecas[op.card + " " + op.peca.id] = nova;
            op = copia(op);
            op.peca.id = nova;
          }
          return op;
        case "peca-":
          if (!acharPeca(atual, op.card, op.peca)) return descartar(op, "a peça sumiu");
          var pb = acharPeca(base, op.card, op.peca);
          var pd = acharPeca(deles, op.card, op.peca);
          if (pb && pd && !igual(pb, pd)) return descartar(op, "o Claude mudou a peça");
          return op;
        case "lote":
          var subs = [];
          op.ops.forEach(function (sub) {
            var s = reaplicar(sub);
            if (s) subs.push(s);
          });
          return subs.length ? { op: "lote", ops: subs } : null;
        default:
          return descartar(op, "operação desconhecida");
      }
    }

    // a operação ajustada já aplicada em `atual` (um lote é aplicado uma de dentro por vez), ou null
    function reaplicar(op) {
      var r = umaSo(renomear(op));
      if (r && r.op !== "lote") aplicarEm(atual, r);
      return r;
    }

    pendentes.forEach(function (op) {
      var r = reaplicar(op);
      if (r) saida.push(r);
    });
    return { pendentes: saida, descartados: descartados };
  }

  window.Tela = window.Tela || {};
  window.Tela.estado = {
    criar: criar,
    aplicar: aplicar,
    inversa: inversa,
    fazer: fazer,
    desfazer: desfazer,
    refazer: refazer,
    rebase: rebase,
    novoId: novoId,
    igual: igual,
    acharCard: acharCard,
    acharPeca: acharPeca,
  };
})();
