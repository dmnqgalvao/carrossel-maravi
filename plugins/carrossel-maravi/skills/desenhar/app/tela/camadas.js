/* carrossel maravi: a ordem das camadas da peça selecionada (como no Canva).
 *
 * A ordem da lista `pecas` do card é a camada: a primeira fica mais ao fundo. Quatro comandos:
 *   avancar (uma camada pra frente, Cmd+]), recuar (uma pra trás, Cmd+[),
 *   frente (por cima de tudo, Cmd+Option+]), tras (atrás de tudo, Cmd+Option+[). No Windows, Ctrl e Alt.
 * Cada um vira a operação {op:"camadas", card, ids} (desfaz, refaz e passa pelo conflito como as outras).
 *
 * A foto leva junto o recorte dela (mesmo arquivo, mesma caixa): o recorte colado logo acima da foto anda com
 * ela, como um bloco; o recorte de "texto atrás da pessoa" (foto, texto, recorte) fica onde está enquanto
 * continuar acima da foto, e se ficaria abaixo dela vai pra logo acima dela. O recorte da própria foto não
 * conta como degrau: a foto que só tem o recorte dela por cima já está no topo.
 *
 *   Tela.camadas.ordemNova(pecas, id, comando) -> [ids] | null   pura; null quando não dá (já está na ponta)
 *   Tela.camadas.pode(pecas, id) -> {avancar, recuar, frente, tras}
 *   Tela.camadas.recortesDa(pecas, peca) -> [recortes que andam com a foto]
 *   Tela.camadas.mudar(comando)          na peça selecionada do card aberto
 */
(function () {
  "use strict";

  var COMANDOS = ["avancar", "recuar", "frente", "tras"];

  function el(id) {
    return document.getElementById(id);
  }

  function recortesDa(pecas, p) {
    if (!p || p.tipo !== "foto") return [];
    return (pecas || []).filter(function (q) {
      return q.tipo === "recorte" && q.arquivo === p.arquivo && q.x === p.x && q.y === p.y && q.l === p.l && q.a === p.a;
    });
  }

  function ordemNova(pecas, id, comando) {
    pecas = pecas || [];
    var i = -1;
    for (var n = 0; n < pecas.length; n++) if (pecas[n].id === id) i = n;
    if (i < 0) return null;
    var proprios = {};
    recortesDa(pecas, pecas[i]).forEach(function (r) {
      proprios[r.id] = true;
    });
    // o bloco: a peça e os recortes dela colados logo acima
    var fim = i + 1;
    while (fim < pecas.length && proprios[pecas[fim].id]) fim++;
    var bloco = pecas.slice(i, fim);
    var resto = pecas.slice(0, i).concat(pecas.slice(fim));
    var k = i; // o bloco fica antes de resto[k]
    function degrau(j) {
      return !proprios[resto[j].id];
    }
    var j, onde = null;
    if (comando === "avancar" || comando === "frente") {
      for (j = k; j < resto.length; j++) if (degrau(j)) break;
      if (j >= resto.length) return null;
      onde = comando === "frente" ? resto.length : j + 1;
    } else if (comando === "recuar" || comando === "tras") {
      for (j = k - 1; j >= 0; j--) if (degrau(j)) break;
      if (j < 0) return null;
      onde = comando === "tras" ? 0 : j;
    } else {
      return null;
    }
    var lista = resto.slice(0, onde).concat(bloco, resto.slice(onde));
    // recorte da foto que ficou abaixo dela sobe pra logo acima do bloco
    var posFoto = lista.indexOf(bloco[0]);
    var abaixo = lista.slice(0, posFoto).filter(function (q) {
      return proprios[q.id];
    });
    if (abaixo.length) {
      lista = lista.filter(function (q) {
        return abaixo.indexOf(q) < 0;
      });
      var depois = lista.indexOf(bloco[bloco.length - 1]) + 1;
      lista = lista.slice(0, depois).concat(abaixo, lista.slice(depois));
    }
    return lista.map(function (q) {
      return q.id;
    });
  }

  function pode(pecas, id) {
    var r = {};
    COMANDOS.forEach(function (c) {
      r[c] = ordemNova(pecas, id, c) !== null;
    });
    return r;
  }

  // ---------------------------------------------------------------- na tela

  function S() {
    return window.Tela.principal.estado;
  }

  function cardAberto() {
    var palco = window.Tela.palco;
    return S().atual && palco.card ? window.Tela.estado.acharCard(S().atual, palco.card) : null;
  }

  function selecionada() {
    var sel = window.Tela.palco.selecao;
    return sel && sel !== "fundo" ? sel : null;
  }

  function mudar(comando) {
    var card = cardAberto();
    var id = selecionada();
    if (!card || !id) return false;
    var ids = ordemNova(card.pecas, id, comando);
    if (!ids) return false;
    window.Tela.principal.mudou({ op: "camadas", card: card.id, ids: ids });
    return true;
  }

  function pintar() {
    var barra = el("camadas");
    if (!barra) return;
    var card = cardAberto();
    var id = selecionada();
    barra.hidden = !card || !id;
    if (barra.hidden) return;
    var p = pode(card.pecas, id);
    COMANDOS.forEach(function (c) {
      barra.querySelector('[data-camada="' + c + '"]').disabled = !p[c];
    });
  }

  function escrevendo(no) {
    return no && (no.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(no.tagName));
  }

  // ] e [ pela letra; se a tecla Option trocou a letra (Mac), pela posição da tecla
  function colchete(e) {
    if (e.key === "]" || e.key === "[") return e.key;
    if (e.code === "BracketRight") return "]";
    if (e.code === "BracketLeft") return "[";
    return null;
  }

  function teclas(e) {
    if (!(e.metaKey || e.ctrlKey) || e.shiftKey || escrevendo(e.target)) return;
    var c = colchete(e);
    if (!c || !selecionada()) return;
    e.preventDefault(); // Cmd+[ e Cmd+] também são voltar e avançar do navegador
    mudar(c === "]" ? (e.altKey ? "frente" : "avancar") : e.altKey ? "tras" : "recuar");
  }

  function iniciar() {
    var barra = el("camadas");
    if (barra) {
      barra.addEventListener("click", function (e) {
        var b = e.target.closest("button[data-camada]");
        if (b && !b.disabled) mudar(b.dataset.camada);
      });
    }
    document.addEventListener("keydown", teclas);
    document.addEventListener("tela:selecao", pintar);
    document.addEventListener("tela:desenhou", pintar);
  }

  window.Tela = window.Tela || {};
  window.Tela.camadas = { ordemNova: ordemNova, pode: pode, recortesDa: recortesDa, mudar: mudar };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
