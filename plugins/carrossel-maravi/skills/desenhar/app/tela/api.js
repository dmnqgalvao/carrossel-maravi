/* carrossel maravi: a conversa da tela com o servidor dela (o protocolo está no plano da etapa 2).
 *
 * O segredo da sessão chega no fragmento do endereço (#s=…), que não vai em pedido nenhum: aqui ele é
 * lido uma vez, apagado da barra e guardado em memória e no sessionStorage (só desta aba e deste endereço),
 * pra que recarregar a página (F5) não perca o segredo. Toda escrita leva o segredo no cabeçalho.
 *
 *   Tela.api.ler()    -> Promise<{status, dados}>   GET /api/projeto
 *   Tela.api.versao() -> Promise<{status, dados}>   GET /api/versao
 *   Tela.api.conferir() -> Promise<{status, dados}>   GET /api/conferir
 *   Tela.api.gravar(cards, base) -> Promise<{status, dados}>   PUT /api/projeto (só os cards, e a versão
 *                                   em que eles se basearam)
 *   Tela.api.enviarFoto(arquivo, nome) -> Promise<{status, dados}>   POST /api/fotos (os bytes da foto)
 *   Tela.api.recortar(arquivo) -> Promise<{status, dados}>   POST /api/recorte
 */
(function () {
  "use strict";

  var CABECALHO_SEGREDO = "X-Maravi-Segredo";
  var GUARDADO = "carrossel-maravi:segredo";

  function tirarSegredo() {
    var m = /(?:^#|&)s=([^&]*)/.exec(window.location.hash || "");
    if (window.location.hash) {
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
    }
    if (m) {
      var s = decodeURIComponent(m[1]);
      try {
        window.sessionStorage.setItem(GUARDADO, s);
      } catch (e) {
        // sem sessionStorage (bloqueado): recarregar vai pedir o link de novo
      }
      return s;
    }
    try {
      return window.sessionStorage.getItem(GUARDADO) || "";
    } catch (e) {
      return "";
    }
  }

  var segredo = tirarSegredo();

  function respostaDe(r) {
    return r
      .json()
      .catch(function () {
        return null;
      })
      .then(function (dados) {
        return { status: r.status, dados: dados };
      });
  }

  // os bytes de uma foto (File ou Blob); o nome é só sugestão, quem escolhe o nome final é o servidor
  function enviarFoto(arquivo, nome) {
    var cabecalhos = { "Content-Type": "application/octet-stream" };
    cabecalhos[CABECALHO_SEGREDO] = segredo;
    return fetch("/api/fotos?nome=" + encodeURIComponent(nome || ""), {
      method: "POST",
      headers: cabecalhos,
      body: arquivo,
      cache: "no-store",
      credentials: "omit",
    }).then(respostaDe);
  }

  function pedir(metodo, rota, corpo) {
    var opcoes = { method: metodo, headers: {}, cache: "no-store", credentials: "omit" };
    if (metodo !== "GET") {
      opcoes.headers[CABECALHO_SEGREDO] = segredo;
      if (corpo !== undefined) {
        opcoes.headers["Content-Type"] = "application/json";
        opcoes.body = JSON.stringify(corpo);
      }
    }
    return fetch(rota, opcoes).then(respostaDe);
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
    conferir: function () {
      return pedir("GET", "/api/conferir");
    },
    gravar: function (cards, base) {
      return pedir("PUT", "/api/projeto", { cards: cards, base: base });
    },
    enviarFoto: enviarFoto,
    recortar: function (arquivo) {
      return pedir("POST", "/api/recorte", { arquivo: arquivo });
    },
  };
})();
