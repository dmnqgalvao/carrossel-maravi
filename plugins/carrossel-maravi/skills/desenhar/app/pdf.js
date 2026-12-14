/* carrossel maravi: as páginas do PDF que abre editável no Canva.
 *
 *   await CMPDF.montar(projeto, camadas, opcoes) -> {avisos: [{card, peca, regra}]}
 *     projeto  o projeto.json com a marca completa
 *     camadas  {"<card>": fundo, "<card>/<peca>": foto, recorte ou desenho, "<card>/<peca>/sombra": a mancha
 *              de sombra do texto}, cada uma {url, x, y, l, a} em px do card (imagens já tratadas pelo motor)
 *     opcoes   {base, cssFontes, altura, rotacoes, fontes: {"familia|peso|italico|tam": família estática}}
 *
 * Desenha com o CM.desenhar (o mesmo desenho da tela e do PNG) e muda só o DOM, card a card, pro que o
 * importador do Canva entende:
 *   - cada `section` vira uma página de `altura` px (1349,3: com 1350 o Canva cria 1351);
 *   - o primeiro filho é a imagem do fundo, cheia (sem ela o Canva funde as formas vizinhas numa só);
 *   - foto, recorte, desenho, vídeo (o quadro parado) e texto em curva viram a <img> da camada na caixa reta (a
 *     rotação já está na imagem);
 *   - a sombra do texto sai e entra a <img> dela logo antes do texto; o fundo da tarja vira um retângulo à
 *     parte; cada marca-texto vira um retângulo por linha atrás do texto; cada sublinhado, um traço por linha
 *     (todos medidos sem rotação e girados junto com a peça), e o trecho fica sem fundo, sem folga e sem
 *     sublinhado;
 *   - cada texto e tarja ganha uma rotação imperceptível, diferente da vizinha, somada à `rot` dele (o
 *     importador funde blocos vizinhos e come espaços entre palavras quando um texto grande fica perto de um
 *     pequeno; girar cada um um tiquinho diferente impede);
 *   - cada trecho passa pra família estática da fonte (o Chromium põe fonte variável no PDF como desenho, sem
 *     nome; a estática vai com o nome que o Canva reconhece);
 *   - forma, linha e contorno ficam como estão (vetor).
 * No fim nenhum elemento tem opacidade abaixo de 1, filtro, máscara ou degradê.
 */
(function () {
  "use strict";

  var CARD_L = 1080;
  var CURVA_MINIMA = 0.5; // graus: a mesma conta do card.js e do canva.py
  var EMOJI = '"Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji"';
  var TRANSPARENTE = /^(transparent|rgba\(\s*0,\s*0,\s*0,\s*0\s*\))$/;

  function erro(msg) {
    return new Error("CM: " + msg);
  }

  function seletor(v) {
    return '"' + String(v).replace(/\\/g, "\\\\").replace(/"/g, '\\"') + '"';
  }

  function imagem(c, esperas) {
    var img = document.createElement("img");
    img.className = "pdf-camada";
    img.alt = "";
    img.style.left = c.x + "px";
    img.style.top = c.y + "px";
    img.style.width = c.l + "px";
    img.style.height = c.a + "px";
    esperas.push(
      new Promise(function (ok, falha) {
        img.onload = ok;
        img.onerror = function () {
          falha(erro("não consegui abrir a camada " + c.url));
        };
      })
    );
    img.src = c.url;
    return img;
  }

  function retangulo(pai, x, y, l, a, cor, raio) {
    var d = document.createElement("div");
    d.style.left = x + "px";
    d.style.top = y + "px";
    d.style.width = l + "px";
    d.style.height = a + "px";
    d.style.backgroundColor = cor;
    if (raio) d.style.borderRadius = raio;
    pai.appendChild(d);
    return d;
  }

  // ---------------------------------------------------------------- fontes

  function chaveDaFonte(marca, t, tr) {
    var f = marca.fontes[tr.voz] || (tr.voz === "extra" ? marca.fontes.conversa : null);
    if (!f) return null;
    var peso = tr.peso == null ? f.peso : tr.peso;
    return [f.familia, peso, tr.italico ? 1 : 0, t.tam].join("|");
  }

  // troca a família de cada trecho pela estática (mesmas medidas) e devolve as fontes a esperar
  function fontesEstaticas(div, t, marca, mapa, cargas) {
    var trechos = div.querySelectorAll(".texto > .trecho");
    (t.trechos || []).forEach(function (tr, i) {
      var span = trechos[i];
      var alias = span && mapa[chaveDaFonte(marca, t, tr)];
      if (!alias) return;
      span.style.fontFamily = '"' + alias + '", ' + EMOJI + ", sans-serif";
      cargas.push(span.style.fontStyle + " " + span.style.fontWeight + " " + t.tam + 'px "' + alias + '"');
    });
  }

  // ---------------------------------------------------------------- texto

  // ascendente e descendente da fonte de um elemento, em px (a mesma conta da caixa de uma linha)
  function metricas(el) {
    var cs = getComputedStyle(el);
    var ctx = document.createElement("canvas").getContext("2d");
    ctx.font = cs.fontStyle + " " + cs.fontWeight + " " + cs.fontSize + " " + cs.fontFamily;
    var m = ctx.measureText("Hgçã");
    return { asc: m.fontBoundingBoxAscent, desc: m.fontBoundingBoxDescent };
  }

  function rotacao(div, graus) {
    div.style.transform = graus ? "rotate(" + graus + "deg)" : "none";
  }

  // texto ou tarja: sombra, fundo da tarja, marca-texto, sublinhado e rotação imperceptível
  function montarTexto(sec, div, p, card, camadas, giro, esperas) {
    var t = p.tipo === "tarja" ? p.texto : p;
    var bloco = div.querySelector(".texto");
    var sombra = bloco.querySelector(".sombra");
    if (sombra) bloco.removeChild(sombra);
    var cs = camadas[card.id + "/" + p.id + "/sombra"];
    if (cs) sec.insertBefore(imagem(cs, esperas), div);

    div.style.transform = "none"; // mede sem rotação; tudo de trás gira junto depois
    var origem = sec.getBoundingClientRect();
    var r = div.getBoundingClientRect();
    var atras = document.createElement("div");
    atras.className = "pdf-atras";
    atras.dataset.peca = p.id;
    atras.style.left = r.left - origem.left + "px";
    atras.style.top = r.top - origem.top + "px";
    atras.style.width = r.width + "px";
    atras.style.height = r.height + "px";

    if (p.tipo === "tarja") {
      var fundo = getComputedStyle(div).backgroundColor;
      if (!TRANSPARENTE.test(fundo)) {
        retangulo(atras, 0, 0, r.width, r.height, fundo, getComputedStyle(div).borderRadius);
      }
      div.style.backgroundColor = "transparent";
    }

    // alças de seleção: barrinha + bolinha no começo da primeira linha e no fim da última, como formas
    Array.prototype.forEach.call(bloco.querySelectorAll(".trecho.alcas"), function (tr) {
      var qs = Array.prototype.filter.call(tr.getClientRects(), function (q) { return q.width >= 0.5; });
      if (!qs.length) return;
      var cor = getComputedStyle(tr).color;
      var em = parseFloat(getComputedStyle(tr).fontSize);
      var barra = Math.max(2, em * 0.05), bola = em * 0.17, alto = em * 1.2;
      var ini = qs[0], fim = qs[qs.length - 1];
      var yi = ini.top + (ini.height - alto) / 2 - r.top, yf = fim.top + (fim.height - alto) / 2 - r.top;
      var xi = ini.left - r.left, xf = fim.right - r.left;
      retangulo(atras, xi - barra / 2, yi + bola / 2, barra, alto - bola / 2, cor);
      retangulo(atras, xi - bola / 2, yi, bola, bola, cor, "50%");
      retangulo(atras, xf - barra / 2, yf, barra, alto - bola / 2, cor);
      retangulo(atras, xf - bola / 2, yf + alto - bola, bola, bola, cor, "50%");
      tr.classList.remove("alcas");
    });

    Array.prototype.forEach.call(bloco.querySelectorAll(".trecho"), function (tr) {
      var cor = getComputedStyle(tr).backgroundColor;
      if (TRANSPARENTE.test(cor)) return;
      Array.prototype.forEach.call(tr.getClientRects(), function (q) {
        if (q.width < 0.5) return;
        retangulo(atras, q.left - r.left, q.top - r.top, q.width, q.height, cor);
      });
      tr.style.backgroundColor = "transparent";
      tr.style.padding = "0";
    });

    var esp = Math.max(2, Math.round(t.tam * 0.06));
    Array.prototype.forEach.call(bloco.querySelectorAll(".glifos"), function (g) {
      if ((g.style.textDecoration || "").indexOf("underline") < 0) return;
      var cor = getComputedStyle(g).color;
      var m = metricas(g);
      Array.prototype.forEach.call(g.getClientRects(), function (q) {
        if (q.width < 0.5) return;
        // a linha de base dentro da caixa da linha, e o traço logo abaixo dela
        var base = q.top + (q.height * m.asc) / (m.asc + m.desc || 1);
        retangulo(atras, q.left - r.left, Math.round(base - r.top + esp * 0.6), q.width, esp, cor);
      });
      g.style.textDecoration = "none";
    });

    var graus = (p.rot || 0) + giro;
    rotacao(div, graus);
    if (atras.childNodes.length) {
      rotacao(atras, graus);
      sec.insertBefore(atras, div);
    }
  }

  // [{card, peca, regra}] dos textos com alguma linha fora da página (o importador descarta)
  function foraDaPagina(sec, div, p, card, altura) {
    var origem = sec.getBoundingClientRect();
    var fora = Array.prototype.some.call(div.querySelectorAll(".glifos"), function (g) {
      return Array.prototype.some.call(g.getClientRects(), function (q) {
        var x0 = q.left - origem.left;
        var y0 = q.top - origem.top;
        return q.width > 0.5 && (x0 < 0 || y0 < 0 || x0 + q.width > CARD_L + 0.5 || y0 + q.height > altura + 0.5);
      });
    });
    return fora ? [{ card: card.id, peca: p.id, regra: "fora_da_pagina" }] : [];
  }

  // ---------------------------------------------------------------- card

  function montarCard(sec, card, projeto, camadas, opcoes, esperas, cargas) {
    var altura = opcoes.altura || 1350;
    sec.style.height = altura + "px";
    sec.style.backgroundColor = "transparent";
    var fundo = camadas[card.id];
    if (!fundo) throw erro("falta a imagem do fundo do card " + card.id);
    var velho = sec.querySelector(":scope > .peca.fundo");
    if (velho) sec.removeChild(velho);
    sec.insertBefore(imagem(fundo, esperas), sec.firstChild);

    var giros = opcoes.rotacoes || [0];
    var n = 0;
    var textos = [];
    (card.pecas || []).forEach(function (p) {
      var div = sec.querySelector(":scope > .peca[data-id=" + seletor(p.id) + "]");
      if (!div) return;
      // o texto em curva vai como imagem: o importador do Canva não leva texto num caminho (o canva.py avisa)
      var curva = p.tipo === "texto" && Math.abs(p.curva || 0) >= CURVA_MINIMA;
      if (p.tipo === "foto" || p.tipo === "recorte" || p.tipo === "desenho" || p.tipo === "video" || curva) {
        var c = camadas[card.id + "/" + p.id];
        if (!c) throw erro("falta a imagem da peça " + p.id + " do card " + card.id);
        sec.replaceChild(imagem(c, esperas), div);
      } else if (p.tipo === "texto" || p.tipo === "tarja") {
        fontesEstaticas(div, p.tipo === "tarja" ? p.texto : p, projeto.marca, opcoes.fontes || {}, cargas);
        textos.push({ div: div, p: p, giro: giros[n++ % giros.length] });
      }
    });
    Array.prototype.forEach.call(sec.querySelectorAll(".cm-filtros"), function (f) {
      f.parentNode.removeChild(f);
    });
    return textos;
  }

  function montar(projeto, camadas, opcoes) {
    opcoes = opcoes || {};
    var alvo = document.getElementById("cards");
    var css = (opcoes.cssFontes || "");
    return window.CM.desenhar(projeto, { base: opcoes.base, cssFontes: css, alvo: alvo }).then(function () {
      var esperas = [];
      var cargas = [];
      var porCard = (projeto.cards || []).map(function (card) {
        var sec = alvo.querySelector("section.card[data-id=" + seletor(card.id) + "]");
        if (!sec) throw erro("o card " + card.id + " não foi desenhado");
        return { sec: sec, card: card, textos: montarCard(sec, card, projeto, camadas, opcoes, esperas, cargas) };
      });
      var unicas = cargas.filter(function (f, i) {
        return cargas.indexOf(f) === i;
      });
      return Promise.all(
        esperas.concat(
          unicas.map(function (f) {
            return document.fonts.load(f);
          })
        )
      )
        .then(function () {
          return document.fonts.ready;
        })
        .then(function () {
          // com as fontes estáticas no lugar: mede e separa o que fica atrás de cada texto
          var avisos = [];
          porCard.forEach(function (c) {
            c.textos.forEach(function (x) {
              montarTexto(c.sec, x.div, x.p, c.card, camadas, x.giro, esperas);
              avisos = avisos.concat(foraDaPagina(c.sec, x.div, x.p, c.card, opcoes.altura || 1350));
            });
          });
          return Promise.all(esperas).then(function () {
            return { avisos: avisos };
          });
        });
    });
  }

  window.CMPDF = { montar: montar };
})();
