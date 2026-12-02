/* carrossel maravi: os três caminhos na tela (seguro, ousado, fora da caixa).
 *
 * Quando o projeto tem caminhos salvos (`cm caminhos salvar`) e nenhum escolhido, a tela mostra os três por cima de
 * tudo: em cada coluna o rótulo, a ideia, o conceito, a capa e o card 2 (desenhados pelo mesmo card.js) e o botão
 * "quero esse". Clicar escolhe pela API (POST /api/caminho, com a versão que a tela mostrou: se o projeto mudou, o
 * servidor recusa e a tela relê), e a tela avisa "pronto: volte na conversa e diga 'segue'". Com um escolhido (pela
 * tela ou pelo `cm caminhos escolher`), a tela volta ao normal.
 *
 *   Tela.caminhos.receber(dados) -> Promise   dados de GET /api/projeto (projeto, rotulos_caminhos)
 *
 * Pros testes: document.documentElement.dataset.caminhos = "1" com os caminhos na tela, "0" sem.
 */
(function () {
  "use strict";

  var CARD_L = 1080;
  var CARD_A = 1350;
  var ORDEM = ["seguro", "ousado", "fora"];
  var ROTULOS = { seguro: "seguro", ousado: "ousado", fora: "fora da caixa" };
  var PRONTO = "pronto: volte na conversa e diga 'segue'";

  var raiz = document.documentElement;
  var chave = null; // o que está desenhado agora (pra não redesenhar à toa a cada releitura)
  var enviando = false;

  function P() {
    return window.Tela.principal;
  }

  function el(tag, classe, texto) {
    var n = document.createElement(tag);
    if (classe) n.className = classe;
    if (texto != null) n.textContent = texto;
    return n;
  }

  function caixa() {
    var c = document.getElementById("caminhos");
    if (!c) {
      c = el("section", "caminhos");
      c.id = "caminhos";
      c.setAttribute("aria-label", "três caminhos");
      c.hidden = true;
      document.body.appendChild(c);
    }
    return c;
  }

  function pendentes(projeto) {
    var salvos = (projeto && projeto.caminhos) || {};
    if (projeto && projeto.caminho) return [];
    return ORDEM.filter(function (n) {
      return salvos[n];
    });
  }

  function esconder() {
    caixa().hidden = true;
    caixa().textContent = "";
    chave = null;
    raiz.dataset.caminhos = "0";
  }

  function cartao(card, largura) {
    var moldura = el("div", "caminho-card");
    moldura.style.width = largura + "px";
    moldura.style.height = Math.round((largura * CARD_A) / CARD_L) + "px";
    var alvo = el("div", "alvo");
    alvo.style.transform = "scale(" + largura / CARD_L + ")";
    moldura.appendChild(alvo);
    return { no: moldura, alvo: alvo, card: card };
  }

  function escolher(nome, botoes) {
    if (enviando) return;
    enviando = true;
    botoes.forEach(function (b) {
      b.disabled = true;
    });
    var S = P().estado;
    window.Tela.api
      .pedir("POST", "/api/caminho", { nome: nome, base: S.versao })
      .then(function (r) {
        enviando = false;
        if (r.status === 200) {
          S.versao = r.dados.versao; // a vigia não relê de novo o que a tela mesma gravou
          return P().carregar().then(function () {
            P().mostrarAviso(PRONTO);
          });
        }
        if (r.status === 409) {
          return P().carregar().then(function () {
            P().mostrarAviso("o projeto mudou enquanto você escolhia: olhe de novo e escolha", true);
          });
        }
        botoes.forEach(function (b) {
          b.disabled = false;
        });
        P().mostrarAviso(
          r.status === 403 ? "reabra a tela pelo link que o cm servir mostrou" : (r.dados && r.dados.msg) || "não deu pra escolher",
          true
        );
      })
      .catch(function () {
        enviando = false;
        botoes.forEach(function (b) {
          b.disabled = false;
        });
        P().mostrarAviso("a tela perdeu a conexão: o comando cm servir ainda está rodando?", true);
      });
  }

  function receber(dados) {
    var projeto = dados && dados.projeto;
    var nomes = pendentes(projeto);
    if (!nomes.length) {
      esconder();
      return Promise.resolve();
    }
    var rotulos = (dados && dados.rotulos_caminhos) || ROTULOS;
    var nova = JSON.stringify([projeto.caminhos, projeto.marca, dados.css_fontes]);
    if (nova === chave && !caixa().hidden) return Promise.resolve();
    chave = nova;
    var c = caixa();
    c.textContent = "";
    var topo = el("header", "caminhos-topo");
    topo.appendChild(el("h1", "caminhos-titulo", "três caminhos pra este carrossel"));
    topo.appendChild(
      el("p", "caminhos-sub", "Escolha um: o Claude desenha o carrossel inteiro a partir dele. Quer misturar? Diga na conversa.")
    );
    c.appendChild(topo);
    var grade = el("div", "caminhos-grade");
    c.appendChild(grade);
    // as três colunas lado a lado e, em cada uma, a capa e o card 2 inteiros na altura da janela
    var pelaLargura = (window.innerWidth - 160) / 3 / 1.05;
    var pelaAltura = (((window.innerHeight - 64 - 300) / 2) * CARD_L) / CARD_A;
    var largura = Math.floor(Math.max(150, Math.min(230, pelaLargura, pelaAltura)));
    var botoes = [];
    var desenhos = [];
    nomes.forEach(function (nome) {
      var cam = projeto.caminhos[nome];
      var col = el("article", "caminho");
      col.dataset.caminho = nome;
      col.appendChild(el("h2", "caminho-rotulo", rotulos[nome] || nome));
      col.appendChild(el("p", "caminho-ideia", cam.ideia));
      col.appendChild(el("p", "caminho-conceito", cam.conceito));
      var cards = el("div", "caminho-cards");
      (cam.cards || []).forEach(function (card) {
        var k = cartao(card, largura);
        cards.appendChild(k.no);
        desenhos.push(k);
      });
      col.appendChild(cards);
      var b = el("button", "caminho-quero", "quero esse");
      b.type = "button";
      b.addEventListener("click", function () {
        escolher(nome, botoes);
      });
      botoes.push(b);
      col.appendChild(b);
      grade.appendChild(col);
    });
    c.hidden = false;
    raiz.dataset.caminhos = "1";
    return desenhos.reduce(function (antes, k) {
      return antes.then(function () {
        return P().desenharEm(k.card, k.alvo);
      });
    }, Promise.resolve());
  }

  window.Tela = window.Tela || {};
  window.Tela.caminhos = { receber: receber };
  raiz.dataset.caminhos = "0";
})();
