/* carrossel maravi: o painel conferir da tela (os avisos de design a cada mudança).
 *
 * O servidor roda o `cm conferir` sozinho a cada gravação e quando o projeto muda por fora; a vigia da página
 * (`tela:versao`, uma vez por segundo) diz de que versão é o último resultado, e só quando ele muda o painel
 * pede GET /api/conferir. Enquanto o resultado não é da versão que a tela mostra, o painel diz "conferindo…".
 *
 * Painel: achados agrupados por card ("card 2 (meio)"), na ordem dos cards e com os erros antes, cada um com a
 * frase do motor; clicar num achado abre o card e seleciona a peça. A frase de erro do conferir (uma fonte que
 * falta, por exemplo) aparece no alto. Na tira, cada card com erro ganha uma bolinha rosa-forte e o que só tem
 * aviso, uma caramelo. As análises das fotos vão pro palco (a guia do rosto).
 *
 * Tela.conferir.resultado() dá o último resultado (o painel exportar conta os erros antes de exportar).
 *
 * Pros testes: #painel-conferir ganha data-versao, a versão do resultado mostrado.
 */
(function () {
  "use strict";

  var resultado = null; // o último GET /api/conferir
  var visto = null; // "versao|rodando" do conferir que a vigia viu por último
  var buscando = false;
  var pintado = null; // o que está desenhado no painel (pra não refazer a lista à toa a cada segundo)

  function el(id) {
    return document.getElementById(id);
  }

  function S() {
    return window.Tela.principal.estado;
  }

  // ---------------------------------------------------------------- dados

  function buscar() {
    if (buscando) return;
    buscando = true;
    window.Tela.api.conferir().then(
      function (r) {
        buscando = false;
        if (r.status !== 200 || !r.dados) return;
        resultado = r.dados;
        publicar();
      },
      function () {
        buscando = false;
      }
    );
  }

  function aoVersao(e) {
    var c = (e.detail && e.detail.conferir) || {};
    var chave = c.versao + "|" + c.rodando;
    if (chave !== visto) {
      visto = chave;
      buscar();
    } else {
      pintar(); // a tela pode ter gravado: o resultado que está aí ficou velho ("conferindo…")
    }
  }

  function niveis(achados) {
    var mapa = {};
    achados.forEach(function (a) {
      if (!a.card) return;
      if (a.nivel === "erro") mapa[a.card] = "erro";
      else if (!mapa[a.card]) mapa[a.card] = "aviso";
    });
    return mapa;
  }

  function publicar() {
    window.Tela.tira.marcar(niveis(resultado.achados || []));
    window.Tela.palco.analises(resultado.analises || {});
    pintar();
  }

  // ---------------------------------------------------------------- painel

  function grupos(achados, cards) {
    var lugar = {};
    cards.forEach(function (c, i) {
      lugar[c.id] = i;
    });
    var porCard = {};
    var ordem = [];
    achados.forEach(function (a) {
      var k = a.card == null ? "" : a.card;
      if (!porCard[k]) {
        porCard[k] = [];
        ordem.push(k);
      }
      porCard[k].push(a);
    });
    function pos(k) {
      if (k === "") return -1; // o que é do carrossel inteiro vem primeiro
      return k in lugar ? lugar[k] : cards.length;
    }
    ordem.sort(function (a, b) {
      return pos(a) - pos(b);
    });
    return ordem.map(function (k) {
      var nome = k === "" ? "geral" : k in lugar ? "card " + (lugar[k] + 1) + " (" + (cards[lugar[k]].papel || "meio") + ")" : "card " + k;
      var lista = porCard[k].slice().sort(function (a, b) {
        return (a.nivel === "erro" ? 0 : 1) - (b.nivel === "erro" ? 0 : 1);
      });
      return { card: k || null, nome: nome, achados: lista };
    });
  }

  function paragrafo(classe, texto) {
    var p = document.createElement("p");
    p.className = classe;
    p.textContent = texto;
    return p;
  }

  function irPara(a) {
    if (!a.card) return;
    Promise.resolve(window.Tela.principal.abrir(a.card)).then(function () {
      if (a.peca) window.Tela.palco.selecionar(a.peca);
    });
  }

  function botaoDoAchado(a) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "conferir-achado conferir-" + (a.nivel === "erro" ? "erro" : "aviso");
    b.dataset.regra = a.regra || "";
    b.dataset.card = a.card || "";
    b.dataset.peca = a.peca || "";
    b.dataset.nivel = a.nivel || "";
    var nivel = document.createElement("span");
    nivel.className = "conferir-nivel";
    nivel.textContent = a.nivel === "erro" ? "erro" : "aviso";
    b.appendChild(nivel);
    b.appendChild(document.createTextNode(" " + (a.msg || "")));
    if (!a.card) b.disabled = true;
    else b.title = a.peca ? "abrir o card e selecionar a peça" : "abrir o card";
    b.addEventListener("click", function () {
      irPara(a);
    });
    return b;
  }

  function pintar() {
    var painel = el("painel-conferir");
    if (!painel || !S().atual) return;
    var cards = S().atual.cards || [];
    var conferindo = !resultado || resultado.versao !== S().versao;
    var chave = JSON.stringify([resultado, conferindo, cards.map(function (c) {
      return [c.id, c.papel];
    })]);
    if (chave === pintado) return;
    pintado = chave;
    painel.textContent = "";
    painel.dataset.versao = resultado ? resultado.versao || "" : "";
    if (conferindo) painel.appendChild(paragrafo("conferir-estado", "conferindo…"));
    if (!resultado) return;
    if (resultado.erro) painel.appendChild(paragrafo("conferir-falha", resultado.erro));
    var achados = resultado.achados || [];
    if (!achados.length && !resultado.erro && !conferindo) {
      painel.appendChild(paragrafo("conferir-tudo-certo", "tudo certo: nenhuma regra de design foi quebrada"));
    }
    grupos(achados, cards).forEach(function (g) {
      var bloco = document.createElement("div");
      bloco.className = "conferir-grupo";
      bloco.appendChild(paragrafo("conferir-card", g.nome));
      g.achados.forEach(function (a) {
        bloco.appendChild(botaoDoAchado(a));
      });
      painel.appendChild(bloco);
    });
  }

  function iniciar() {
    document.addEventListener("tela:versao", aoVersao);
    // os nomes dos cards ("card 2 (meio)") seguem a ordem que a tela mostra
    document.addEventListener("tela:desenhou", pintar);
    buscar();
  }

  window.Tela = window.Tela || {};
  window.Tela.conferir = {
    buscar: buscar,
    // o último resultado (o mesmo de GET /api/conferir), ou null antes do primeiro
    resultado: function () {
      return resultado;
    },
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
