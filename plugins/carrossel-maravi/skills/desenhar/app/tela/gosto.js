/* carrossel maravi: gostei / não gostei do card aberto, no canto de cima do palco.
 *
 * Dois botões e uma linha de "por quê" (opcional). Clicar grava na gaveta do gosto (POST /api/gosto) e o botão fica
 * marcado; clicar de novo no marcado desmarca. A nota vai junto com o voto, e mudar a nota de um card já marcado
 * grava de novo. A miniatura do card marcado ganha o sinal (Tela.tira.gostos).
 *
 *   Tela.gosto.receber(mapa)   {id do card: {voto: "gostei"|"nao", nota}} do GET /api/projeto
 *   Tela.gosto.mostrar(id)     o card aberto mudou (ou sumiu, com null)
 */
(function () {
  "use strict";

  var mapa = {};
  var aberto = null;
  var notas = {}; // id -> nota escrita antes de votar (ainda não gravada)
  var fila = Promise.resolve(); // um pedido por vez, na ordem dos cliques

  function el(id) {
    return document.getElementById(id);
  }

  function P() {
    return window.Tela.principal;
  }

  function pintar() {
    var grupo = el("gosto");
    if (!grupo) return;
    grupo.hidden = !aberto;
    var m = (aberto && mapa[aberto]) || null;
    el("gostei").setAttribute("aria-pressed", m && m.voto === "gostei" ? "true" : "false");
    el("nao-gostei").setAttribute("aria-pressed", m && m.voto === "nao" ? "true" : "false");
    var nota = el("gosto-nota");
    if (document.activeElement !== nota) nota.value = m ? m.nota || "" : notas[aberto] || "";
    if (window.Tela.tira && window.Tela.tira.gostos) window.Tela.tira.gostos(mapa);
  }

  function receber(novo) {
    mapa = novo || {};
    pintar();
  }

  function mostrar(id) {
    aberto = id || null;
    pintar();
  }

  function enviar(card, voto, nota) {
    fila = fila.then(function () {
      return window.Tela.api
        .pedir("POST", "/api/gosto", { card: card, voto: voto, nota: nota })
        .then(function (r) {
          if (r.status === 200 && r.dados) {
            mapa = r.dados.gosto || {};
            delete notas[card];
            pintar();
            P().mostrarAviso(voto ? "guardado no seu gosto: o Claude leva em conta nos próximos" : "desmarcado", true);
            return;
          }
          pintar();
          P().mostrarAviso(
            r.status === 403 ? "reabra a tela pelo link que o cm servir mostrou" : (r.dados && r.dados.msg) || "não deu pra guardar",
            true
          );
        })
        .catch(function () {
          pintar();
          P().mostrarAviso("a tela perdeu a conexão: o comando cm servir ainda está rodando?", true);
        });
    });
    return fila;
  }

  function votar(voto) {
    if (!aberto) return;
    var atual = mapa[aberto];
    var novo = atual && atual.voto === voto ? null : voto; // clicar de novo no marcado desmarca
    enviar(aberto, novo, el("gosto-nota").value);
  }

  function notaMudou() {
    if (!aberto) return;
    var nota = el("gosto-nota").value;
    var atual = mapa[aberto];
    if (!atual) {
      notas[aberto] = nota; // vai junto quando ela votar
      return;
    }
    if ((atual.nota || "") !== nota.trim()) enviar(aberto, atual.voto, nota);
  }

  function iniciar() {
    if (!el("gosto")) return;
    el("gostei").addEventListener("click", function () {
      votar("gostei");
    });
    el("nao-gostei").addEventListener("click", function () {
      votar("nao");
    });
    var nota = el("gosto-nota");
    nota.addEventListener("change", notaMudou);
    nota.addEventListener("keydown", function (e) {
      if (e.key === "Enter") nota.blur();
    });
  }

  window.Tela = window.Tela || {};
  window.Tela.gosto = { receber: receber, mostrar: mostrar, esperar: function () {
    return fila;
  } };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
