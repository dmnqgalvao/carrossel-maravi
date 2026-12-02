/* carrossel maravi: a tira de cards da tela (miniaturas em cima).
 *
 * Cada card é desenhado pelo card.js no seu próprio alvo, escalado; só a miniatura cujo card mudou (ou a
 * marca, ou as fontes) é desenhada de novo, e reordenar só move as miniaturas. Na tira a pessoa:
 *   - arrasta uma miniatura pra outro lugar (mais de 4 px: senão é um clique, que abre o card) → "ordem"
 *   - duplica um card (a cópia vem logo depois, com id novo e as mesmas peças) → "card+"
 *   - apaga um card (com "card apagado · desfazer" por 6 s; o último card não se apaga) → "card-"
 *   - no [+] do fim, acrescenta um card vazio depois do aberto, ou duplica o aberto
 *
 *   Tela.tira.desenhar(S) -> Promise   (S é o estado da tela: atual, aberto, cssFontes)
 *   Tela.tira.marcar({card_id: "erro" | "aviso"})   a bolinha do conferir em cada miniatura (rosa-forte com
 *                                       erro, caramelo só com aviso; sem bolinha no card que não está no mapa)
 */
(function () {
  "use strict";

  var CARD_L = 1080;
  var MINIATURA_L = 96;
  var LIMIAR_PX = 4;
  var RECADO_MS = 6000;

  var nos = {}; // id do card -> {no, alvo, etiqueta, apagar, chave, bolinha}
  var niveis = {}; // id do card -> "erro" | "aviso" (o que o conferir achou)
  var votos = {}; // id do card -> {voto: "gostei" | "nao", nota} (o gosto dela)
  var S = null;
  var arraste = null;
  var acabouDeArrastar = false;
  var recadoTimer = null;

  function el(id) {
    return document.getElementById(id);
  }

  function P() {
    return window.Tela.principal;
  }

  function E() {
    return window.Tela.estado;
  }

  function copia(v) {
    return JSON.parse(JSON.stringify(v));
  }

  function idsAtuais() {
    return S.atual.cards.map(function (c) {
      return c.id;
    });
  }

  function botao(classe, texto, titulo) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = classe;
    b.textContent = texto;
    if (titulo) {
      b.title = titulo;
      b.setAttribute("aria-label", titulo);
    }
    return b;
  }

  // ---------------------------------------------------------------- ações

  function abrirNovo(op) {
    S.aberto = op.card.id;
    P().mudou(op);
  }

  function duplicar(id) {
    var i = idsAtuais().indexOf(id);
    if (i < 0) return;
    var card = copia(S.atual.cards[i]);
    card.id = E().novoId(S.atual.cards, "c");
    abrirNovo({ op: "card+", card: card, pos: i + 1 });
  }

  function cardVazio() {
    var i = idsAtuais().indexOf(S.aberto);
    var card = {
      id: E().novoId(S.atual.cards, "c"),
      papel: "meio",
      tipo: "",
      fundo: { tipo: "cor", cor: "fundo_claro" },
      pecas: [],
    };
    abrirNovo({ op: "card+", card: card, pos: i < 0 ? S.atual.cards.length : i + 1 });
  }

  function apagar(id) {
    var ids = idsAtuais();
    var i = ids.indexOf(id);
    if (i < 0 || ids.length < 2) return;
    if (S.aberto === id) S.aberto = ids[i + 1] || ids[i - 1];
    P().mudou({ op: "card-", card: id });
    mostrarRecado();
  }

  function mostrarRecado() {
    var r = el("recado");
    r.hidden = false;
    clearTimeout(recadoTimer);
    recadoTimer = setTimeout(esconderRecado, RECADO_MS);
  }

  function esconderRecado() {
    clearTimeout(recadoTimer);
    el("recado").hidden = true;
  }

  // ---------------------------------------------------------------- menu do [+]

  function fecharMenu() {
    el("tira-menu").hidden = true;
  }

  function abrirMenu(ancora) {
    var menu = el("tira-menu");
    var r = ancora.getBoundingClientRect();
    menu.style.left = r.left + "px";
    menu.style.top = r.bottom + 6 + "px";
    menu.hidden = false;
  }

  // ---------------------------------------------------------------- arrastar

  function outras() {
    return Array.prototype.filter.call(el("tira").querySelectorAll(".miniatura"), function (n) {
      return n !== arraste.no;
    });
  }

  // onde a miniatura cai: quantas das outras têm o meio antes do ponteiro
  function lugarDe(x) {
    var lista = outras();
    var i = 0;
    lista.forEach(function (n) {
      var r = n.getBoundingClientRect();
      if (r.left + r.width / 2 < x) i++;
    });
    return { i: i, lista: lista };
  }

  function marcarLugar(x) {
    var tira = el("tira");
    var marca = el("tira-marca");
    var l = lugarDe(x);
    var caixa = tira.getBoundingClientRect();
    var borda;
    if (l.i < l.lista.length) borda = l.lista[l.i].getBoundingClientRect().left - 6;
    else borda = l.lista[l.lista.length - 1].getBoundingClientRect().right + 6;
    marca.style.left = borda - caixa.left + tira.scrollLeft - 2 + "px";
    marca.hidden = false;
    return l.i;
  }

  function aoApertar(e, id, no) {
    if (e.button !== 0 || S.atual.cards.length < 2) return;
    arraste = { id: id, no: no, x0: e.clientX, y0: e.clientY, ativo: false, ponteiro: e.pointerId };
  }

  function aoMover(e) {
    if (!arraste || e.pointerId !== arraste.ponteiro) return;
    var dx = e.clientX - arraste.x0;
    var dy = e.clientY - arraste.y0;
    if (!arraste.ativo) {
      if (Math.abs(dx) <= LIMIAR_PX && Math.abs(dy) <= LIMIAR_PX) return;
      arraste.ativo = true;
      arraste.no.classList.add("arrastando");
    }
    e.preventDefault();
    arraste.no.style.transform = "translateX(" + dx + "px)";
    arraste.lugar = marcarLugar(e.clientX);
  }

  function aoSoltar(e) {
    if (!arraste || e.pointerId !== arraste.ponteiro) return;
    var a = arraste;
    arraste = null;
    if (!a.ativo) return; // foi um clique: o click abre o card
    acabouDeArrastar = true;
    setTimeout(function () {
      acabouDeArrastar = false;
    }, 0);
    a.no.classList.remove("arrastando");
    a.no.style.transform = "";
    el("tira-marca").hidden = true;
    var ids = idsAtuais().filter(function (x) {
      return x !== a.id;
    });
    ids.splice(a.lugar, 0, a.id);
    if (!E().igual(ids, idsAtuais())) {
      P().mudou({ op: "ordem", ids: ids });
      P().gravarAgora();
    }
  }

  function aoCancelar() {
    if (!arraste) return;
    arraste.no.classList.remove("arrastando");
    arraste.no.style.transform = "";
    el("tira-marca").hidden = true;
    arraste = null;
  }

  // ---------------------------------------------------------------- miniaturas

  function criarMiniatura(id) {
    var no = document.createElement("div");
    no.className = "miniatura";
    no.dataset.id = id;
    var abre = botao("miniatura-abrir", "");
    var moldura = document.createElement("div");
    moldura.className = "miniatura-card";
    var alvo = document.createElement("div");
    alvo.className = "alvo";
    alvo.style.transform = "scale(" + MINIATURA_L / CARD_L + ")";
    moldura.appendChild(alvo);
    var etiqueta = document.createElement("span");
    etiqueta.className = "etiqueta";
    abre.appendChild(moldura);
    abre.appendChild(etiqueta);
    var acoes = document.createElement("div");
    acoes.className = "miniatura-acoes";
    var dup = botao("miniatura-acao duplicar", "⧉", "duplicar o card");
    var apaga = botao("miniatura-acao apagar", "×", "apagar o card");
    acoes.appendChild(dup);
    acoes.appendChild(apaga);
    no.appendChild(abre);
    no.appendChild(acoes);

    abre.addEventListener("click", function () {
      if (!acabouDeArrastar) P().abrir(id);
    });
    abre.addEventListener("pointerdown", function (e) {
      aoApertar(e, id, no);
    });
    dup.addEventListener("click", function () {
      duplicar(id);
    });
    apaga.addEventListener("click", function () {
      apagar(id);
    });
    var bolinha = document.createElement("span");
    bolinha.className = "bolinha";
    bolinha.hidden = true;
    no.appendChild(bolinha);
    var voto = document.createElement("span");
    voto.className = "voto";
    voto.hidden = true;
    no.appendChild(voto);
    return { no: no, alvo: alvo, etiqueta: etiqueta, apagar: apaga, chave: null, bolinha: bolinha, voto: voto };
  }

  function pintarVoto(id) {
    var v = nos[id].voto;
    var m = votos[id];
    v.hidden = !m;
    v.className = m ? "voto voto-" + m.voto : "voto";
    v.textContent = m ? (m.voto === "gostei" ? "♥" : "✕") : "";
    v.title = m ? (m.voto === "gostei" ? "você gostou" : "você não gostou") + (m.nota ? ": " + m.nota : "") : "";
  }

  function gostos(mapa) {
    votos = mapa || {};
    Object.keys(nos).forEach(pintarVoto);
  }

  function pintarBolinha(id) {
    var b = nos[id].bolinha;
    var nivel = niveis[id];
    b.hidden = !nivel;
    b.className = nivel ? "bolinha bolinha-" + nivel : "bolinha";
    b.title = nivel === "erro" ? "o conferir achou erro neste card" : nivel ? "o conferir tem aviso neste card" : "";
  }

  function marcar(mapa) {
    niveis = mapa || {};
    Object.keys(nos).forEach(pintarBolinha);
  }

  function desenhar(estado) {
    S = estado;
    var tira = el("tira");
    var cards = S.atual.cards;
    var comum = JSON.stringify(S.atual.marca || {}) + "\n" + (S.cssFontes || "");
    var vivos = {};
    var trabalhos = [];
    cards.forEach(function (card, i) {
      vivos[card.id] = true;
      var m = nos[card.id] || (nos[card.id] = criarMiniatura(card.id));
      m.etiqueta.textContent = i + 1 + " · " + (card.papel || "");
      m.apagar.hidden = cards.length < 2;
      pintarBolinha(card.id);
      pintarVoto(card.id);
      tira.insertBefore(m.no, el("tira-fim")); // na ordem dos cards; mover não redesenha
      var chave = JSON.stringify(card) + "\n" + comum;
      if (m.chave !== chave) {
        m.chave = chave;
        trabalhos.push(P().desenharEm(card, m.alvo));
      }
    });
    Object.keys(nos).forEach(function (id) {
      if (!vivos[id]) {
        nos[id].no.remove();
        delete nos[id];
      }
    });
    return Promise.all(trabalhos);
  }

  function iniciar() {
    document.addEventListener("pointermove", aoMover);
    document.addEventListener("pointerup", aoSoltar);
    document.addEventListener("pointercancel", aoCancelar);
    el("tira-mais").addEventListener("click", function (e) {
      e.stopPropagation();
      if (el("tira-menu").hidden) abrirMenu(e.currentTarget);
      else fecharMenu();
    });
    el("menu-vazio").addEventListener("click", function () {
      fecharMenu();
      cardVazio();
    });
    el("menu-duplicar").addEventListener("click", function () {
      fecharMenu();
      if (S && S.aberto) duplicar(S.aberto);
    });
    document.addEventListener("click", function (e) {
      if (!el("tira-menu").contains(e.target)) fecharMenu();
    });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") fecharMenu();
    });
    el("recado-desfazer").addEventListener("click", function () {
      esconderRecado();
      P().desfazer();
    });
    document.addEventListener("tela:gesto", esconderRecado);
  }

  window.Tela = window.Tela || {};
  window.Tela.tira = { desenhar: desenhar, marcar: marcar, gostos: gostos };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
