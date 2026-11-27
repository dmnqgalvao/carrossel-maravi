/* carrossel maravi: a conversa da tela com o servidor dela (o protocolo está no plano da etapa 2).
 *
 * O segredo da sessão chega no fragmento do endereço (#s=…), que não vai em pedido nenhum: aqui ele é
 * lido uma vez, guardado só em memória e apagado da barra. Toda escrita leva o segredo no cabeçalho.
 *
 *   Tela.api.ler()    -> Promise<{status, dados}>   GET /api/projeto
 *   Tela.api.versao() -> Promise<{status, dados}>   GET /api/versao
 *   Tela.api.gravar(cards, base) -> Promise<{status, dados}>   PUT /api/projeto (só os cards, e a versão
 *                                   em que eles se basearam)
 */
(function () {
  "use strict";

  var CABECALHO_SEGREDO = "X-Maravi-Segredo";

  function tirarSegredo() {
    var m = /(?:^#|&)s=([^&]*)/.exec(window.location.hash || "");
    if (window.location.hash) {
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
    }
    return m ? decodeURIComponent(m[1]) : "";
  }

  var segredo = tirarSegredo();

  function pedir(metodo, rota, corpo) {
    var opcoes = { method: metodo, headers: {}, cache: "no-store", credentials: "omit" };
    if (metodo !== "GET") {
      opcoes.headers[CABECALHO_SEGREDO] = segredo;
      if (corpo !== undefined) {
        opcoes.headers["Content-Type"] = "application/json";
        opcoes.body = JSON.stringify(corpo);
      }
    }
    return fetch(rota, opcoes).then(function (r) {
      return r
        .json()
        .catch(function () {
          return null;
        })
        .then(function (dados) {
          return { status: r.status, dados: dados };
        });
    });
  }

  window.Tela = window.Tela || {};
  window.Tela.api = {
    pedir: pedir,
    ler: function () {
      return pedir("GET", "/api/projeto");
    },
    versao: function () {
      return pedir("GET", "/api/versao");
    },
    gravar: function (cards, base) {
      return pedir("PUT", "/api/projeto", { cards: cards, base: base });
    },
  };
})();
