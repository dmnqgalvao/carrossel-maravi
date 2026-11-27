/* carrossel maravi: a tela de ajuste (o que liga tudo).
 *
 * Lê o projeto do servidor, desenha a tira de miniaturas e o card aberto com o mesmo card.js da prévia e do
 * PNG, e vigia o arquivo: se o projeto.json mudou por fora (o Claude rodou um `cm`), relê e redesenha.
 *
 *   Tela.principal.iniciar()   chamado sozinho ao carregar a página
 *
 * Pros testes: document.documentElement.dataset ganha pronto="1" depois do primeiro desenho, versao (a
 * última lida) e salvo="1".
 */
(function () {
  "use strict";

  var CARD_L = 1080;
  var CARD_A = 1350;
  var VIGIA_MS = 1000;
  var MINIATURA_L = 96;
  var AVISO_MS = 6000;

  var S = { projeto: null, versao: null, cssFontes: "", aberto: null, faltaFonte: [] };
  var raiz = document.documentElement;
  var fila = Promise.resolve(); // um desenho por vez, na ordem em que foram pedidos
  var avisoFixo = "";
  var avisoTimer = null;

  function el(id) {
    return document.getElementById(id);
  }

  function base() {
    return window.location.origin + "/p/";
  }

  // ---------------------------------------------------------------- avisos

  function mostrarAviso(texto, passageiro) {
    var caixa = el("aviso");
    clearTimeout(avisoTimer);
    caixa.textContent = texto || avisoFixo;
    caixa.hidden = !caixa.textContent;
    if (passageiro && avisoFixo !== texto) {
      avisoTimer = setTimeout(function () {
        mostrarAviso(avisoFixo);
      }, AVISO_MS);
    }
  }

  function avisoDasFontes(faltam) {
    avisoFixo = faltam.length
      ? "falta o arquivo da fonte: " + faltam.join(", ") + " (a tela mostra outra no lugar; peça o arquivo no chat)"
      : "";
  }

  // ---------------------------------------------------------------- desenho

  function soOCard(card) {
    return { marca: S.projeto.marca, cards: [card] };
  }

  function desenharEm(card, alvo) {
    return window.CM.desenhar(soOCard(card), { base: base(), cssFontes: S.cssFontes, alvo: alvo });
  }

  function rotulo(i, card) {
    return i + 1 + " · " + (card.papel || "");
  }

  function desenharTira() {
    var tira = el("tira");
    tira.textContent = "";
    var escala = MINIATURA_L / CARD_L;
    return Promise.all(
      S.projeto.cards.map(function (card, i) {
        var botao = document.createElement("button");
        botao.type = "button";
        botao.className = "miniatura";
        botao.dataset.id = card.id;
        var moldura = document.createElement("div");
        moldura.className = "miniatura-card";
        var alvo = document.createElement("div");
        alvo.className = "alvo";
        alvo.style.transform = "scale(" + escala + ")";
        moldura.appendChild(alvo);
        var nome = document.createElement("span");
        nome.className = "etiqueta";
        nome.textContent = rotulo(i, card);
        botao.appendChild(moldura);
        botao.appendChild(nome);
        botao.addEventListener("click", function () {
          abrir(card.id);
        });
        tira.appendChild(botao);
        return desenharEm(card, alvo);
      })
    );
  }

  function cardAberto() {
    var cards = S.projeto.cards;
    for (var i = 0; i < cards.length; i++) if (cards[i].id === S.aberto) return cards[i];
    return null;
  }

  function marcarAberto() {
    Array.prototype.forEach.call(el("tira").querySelectorAll(".miniatura"), function (b) {
      b.classList.toggle("aberta", b.dataset.id === S.aberto);
    });
  }

  function ajustarPalco() {
    var palco = el("palco");
    var escala = Math.min(palco.clientHeight / CARD_A, palco.clientWidth / CARD_L);
    if (!(escala > 0)) escala = 0.4;
    var moldura = el("palco-moldura");
    moldura.style.width = CARD_L * escala + "px";
    moldura.style.height = CARD_A * escala + "px";
    el("palco-card").style.transform = "scale(" + escala + ")";
  }

  function desenharAberto() {
    var alvo = el("palco-card");
    var card = cardAberto();
    marcarAberto();
    if (!card) {
      alvo.textContent = "";
      return Promise.resolve();
    }
    ajustarPalco();
    return desenharEm(card, alvo);
  }

  function emFila(trabalho) {
    fila = fila.then(trabalho).catch(function (e) {
      mostrarAviso(String((e && e.message) || e).replace(/^CM: /, ""));
    });
    return fila;
  }

  function abrir(id) {
    S.aberto = id;
    return emFila(desenharAberto);
  }

  // ---------------------------------------------------------------- projeto

  function receber(dados) {
    S.projeto = dados.projeto;
    S.versao = dados.versao;
    S.cssFontes = dados.css_fontes || "";
    S.faltaFonte = dados.falta_fonte || [];
    if (!cardAberto()) S.aberto = S.projeto.cards.length ? S.projeto.cards[0].id : null;
    el("nome-projeto").textContent = S.projeto.nome || "";
    document.title = "carrossel maravi · " + (S.projeto.nome || "");
    raiz.dataset.versao = S.versao;
    raiz.dataset.salvo = "1";
    avisoDasFontes(S.faltaFonte);
  }

  // lê o projeto e redesenha tudo; devolve false se o servidor não conseguiu ler o arquivo
  function carregar() {
    return window.Tela.api.ler().then(function (r) {
      if (r.status !== 200 || !r.dados || !r.dados.projeto) {
        mostrarAviso((r.dados && r.dados.msg) || "não consegui ler o projeto");
        return false;
      }
      receber(r.dados);
      return emFila(function () {
        return Promise.all([desenharTira(), desenharAberto()]).then(function () {
          mostrarAviso(avisoFixo);
        });
      }).then(function () {
        raiz.dataset.pronto = "1";
        return true;
      });
    });
  }

  // ---------------------------------------------------------------- vigia do arquivo

  function vigiar() {
    window.Tela.api
      .versao()
      .then(function (r) {
        var v = r.dados && r.dados.versao;
        if (!v || v === S.versao) return null;
        var tinha = S.projeto !== null;
        S.versao = v; // não relê de novo a mesma versão se ela estiver quebrada
        return carregar().then(function (ok) {
          if (ok && tinha) mostrarAviso("o Claude mexeu no projeto: já estou mostrando", true);
        });
      })
      .catch(function () {
        mostrarAviso("a tela perdeu a conexão: o comando cm servir ainda está rodando?");
      })
      .then(function () {
        setTimeout(vigiar, VIGIA_MS);
      });
  }

  function iniciar() {
    if (window.ResizeObserver) new ResizeObserver(ajustarPalco).observe(el("palco"));
    else window.addEventListener("resize", ajustarPalco);
    carregar()
      .catch(function () {
        mostrarAviso("a tela perdeu a conexão: o comando cm servir ainda está rodando?");
      })
      .then(function () {
        setTimeout(vigiar, VIGIA_MS);
      });
  }

  window.Tela = window.Tela || {};
  window.Tela.principal = { iniciar: iniciar, abrir: abrir, estado: S };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
