/* carrossel maravi: separar a caixa e o texto de uma tarja (na tela).
 *
 * A tarja é uma caixa de cor que abraça um texto. Separar troca a tarja, no mesmo lugar da lista, por uma
 * `forma` `ret` (a caixa como estava desenhada: cor, raio, tamanho, rotação) logo abaixo e um `texto` (o mesmo
 * texto, no lugar onde aparecia) logo acima, que fica com o id da tarja. "Tirar o fundo" separa e já deixa só o
 * texto. Nada muda na imagem no instante da separação, e é uma operação só (o desfazer volta a tarja inteira).
 *
 *   Tela.tarja.separar(tarja, medida, idForma, comFundo) -> [peças]   pura; medida = {l, a} da tarja desenhada
 *                                     (px do card, sem a rotação: a caixa com a folga)
 *   Tela.tarja.opSeparar(card, tarjaId, comFundo) -> op | null   mede a tarja no palco e monta o lote
 *   Tela.tarja.aplicar(comFundo)       na tarja selecionada do card aberto
 */
(function () {
  "use strict";

  var DESLOCA = { centro: 0.5, dir: 1 };
  var PAD = { x: 24, y: 12 };

  function copia(v) {
    return JSON.parse(JSON.stringify(v));
  }

  function arred(v) {
    return Math.round(v * 100) / 100;
  }

  function separar(t, medida, idForma, comFundo) {
    var pad = t.pad || PAD;
    var W = medida.l;
    var H = medida.a;
    var esq = t.x - W * (DESLOCA[t.ancora] || 0);
    var pecas = [];
    if (comFundo) {
      var forma = { id: idForma, tipo: "forma", forma: "ret", x: arred(esq), y: arred(t.y), l: arred(W), a: arred(H),
                    cor: t.cor };
      if (t.raio) forma.raio = t.raio;
      if (t.rot) forma.rot = t.rot;
      pecas.push(forma);
    }
    // a coluna do texto é a de dentro da caixa; uma sobra mínima pra a linha não quebrar no arredondamento
    var coluna = W - 2 * pad.x;
    var texto = copia(t.texto);
    texto.id = t.id;
    texto.tipo = "texto";
    texto.x = arred(esq + pad.x);
    texto.y = arred(t.y + pad.y);
    texto.l = Math.ceil(coluna * 100) / 100 + 0.02;
    texto.a = arred(H - 2 * pad.y);
    if (t.rot) texto.rot = t.rot;
    pecas.push(texto);
    return pecas;
  }

  // a caixa da tarja desenhada no palco (escala 1 dentro do card, sem a rotação)
  function medir(tarjaId) {
    var div = document.querySelector('#palco-card .peca[data-id="' + CSS.escape(tarjaId) + '"]');
    if (!div) return null;
    var cs = getComputedStyle(div);
    return { l: parseFloat(cs.width), a: parseFloat(cs.height) };
  }

  function opSeparar(cardId, tarjaId, comFundo) {
    var E = window.Tela.estado;
    var S = window.Tela.principal.estado;
    var card = E.acharCard(S.atual, cardId);
    var t = E.acharPeca(S.atual, cardId, tarjaId);
    var medida = medir(tarjaId);
    if (!card || !t || t.tipo !== "tarja" || !medida) return null;
    var pos = card.pecas.indexOf(t);
    var idForma = E.novoId(card.pecas, "p");
    var ops = [{ op: "peca-", card: cardId, peca: tarjaId }];
    separar(t, medida, idForma, comFundo).forEach(function (p, i) {
      ops.push({ op: "peca+", card: cardId, peca: p, pos: pos + i });
    });
    return { op: "lote", ops: ops };
  }

  function aplicar(comFundo) {
    var palco = window.Tela.palco;
    var op = opSeparar(palco.card, palco.selecao, comFundo);
    if (!op) return false;
    window.Tela.principal.mudou(op);
    return true;
  }

  window.Tela = window.Tela || {};
  window.Tela.tarja = { separar: separar, opSeparar: opSeparar, aplicar: aplicar };
})();
