/* carrossel maravi: o card aberto da tela (selecionar, arrastar, redimensionar, setas) e as guias.
 *
 * O card é desenhado pelo card.js em #palco-card, escalado por CSS. Seleção, alças e guias ficam em camadas
 * próprias por cima (#palco-guias, #palco-rosto, #palco-camada), nunca dentro da `section` do card.
 *
 *   Tela.palco.abrir(card_id)          abre o card no palco (a seleção some se o card é outro)
 *   Tela.palco.escala                  px de tela por px do card
 *   Tela.palco.card                    o card que o palco mostra
 *   Tela.palco.selecionar(id | "fundo" | null)
 *   Tela.palco.selecao                 o id selecionado ("fundo", ou null)
 *   Tela.palco.desenhou()              o principal chama depois de desenhar o card aberto (ou mudar a escala)
 *   Tela.palco.redimensionar(caixa, alca, dx, dy, opcoes) -> {x, y, l, a}   a conta das alças, pura
 *   Tela.palco.encaixar(caixa, margens, livre, girada) -> {caixa, linhas}   o encaixe no centro e na margem
 *   Tela.palco.limiteDaFoto(peca, {l, a}, caixa) -> caixa   a caixa que recorta a foto, presa dentro da foto
 *   Tela.palco.enqRecortado(peca, {l, a}, caixa) -> enq    o enquadramento que deixa a imagem parada no recorte
 *   Tela.palco.pecaNoPonto(x, y) -> id | null   a peça de cima no ponto da tela (o recorte não conta)
 *   Tela.palco.rostoNoCard(analise, peca) -> {x, y, l, a} | null   a zona do rosto de uma foto (ou fundo de foto)
 *                                      em px do card: a conta de geometria.img_para_card, sem a rotação e com a
 *                                      folga de 6% de cada lado, como o E1 do conferir
 *   Tela.palco.analises(mapa)          as análises das fotos ({arquivo: {l, a, rosto…}}) que a guia do rosto usa
 *
 * A cada troca de seleção sai o evento `tela:selecao` no document, com {detail: {card, selecao}}; depois de cada
 * desenho do card aberto, `tela:desenhou`.
 *
 * Clique: a peça de cima no ponto (document.elementsFromPoint, que já respeita a rotação); o recorte não recebe
 * clique (tela.css), então o texto atrás da pessoa continua clicável; o desenho só pega o clique onde tem tinta (a
 * moldura com furo deixa passar pro que está embaixo); fora de peça, o fundo. Arrastar mais de
 * 3 px move a peça ao vivo e, ao soltar, grava {"op":"peca","campos":{x,y}} com inteiros; a foto leva junto o
 * recorte dela (mesmo arquivo, mesma caixa), num lote. Arrastando, a peça encaixa no centro do card e na margem
 * (a menos de 6 px do card) e a linha aparece em #palco-encaixe; Cmd/Ctrl segurado não encaixa. Setas movem 1 px (Shift: 10), juntando no desfazer.
 * Alças: texto e tarja de largura fixa só as laterais (o `a` vem medido); tarja automática nenhuma; foto,
 * vídeo, forma e desenho os quatro cantos e as quatro laterais (Shift mantém a proporção). Como no Canva, na foto e
 * no vídeo (e no desenho de arquivo) o canto escala por igual, sem Shift: o pedaço visível da foto é o mesmo, só maior ou menor;
 * o lado da foto recorta: a imagem fica parada e do mesmo tamanho (o `enq` é refeito), e a caixa não passa da
 * borda da foto. Durante o gesto das alças a foto é redesenhada a cada quadro. A borda oposta fica
 * parada; peça girada redimensiona em volta do centro. Mínimo 20 px. O fundo não move nem redimensiona.
 * Girar: toda peça tem a alça redonda acima da caixa; arrastar gira em volta do centro (Shift: de 15 em 15 graus)
 * e, ao soltar, grava {"op":"peca","campos":{rot}} (a foto leva o recorte dela junto, num lote).
 */
(function () {
  "use strict";

  var CARD_L = 1080;
  var CARD_A = 1350;
  var LIMIAR_PX = 3;
  var MINIMO = 20;
  var TODAS = ["nw", "n", "ne", "e", "se", "s", "sw", "w"];
  var LATERAIS = ["w", "e"];
  var POSICAO = { nw: [0, 0], n: [50, 0], ne: [100, 0], e: [100, 50], se: [100, 100], s: [50, 100], sw: [0, 100], w: [0, 50] };
  var ANCORA = { centro: 0.5, dir: 1 };
  var SETAS = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
  var FOLGA_ROSTO = 0.06; // a mesma do E1 do conferir
  var ENCAIXE = 6; // px do card: a peça arrastada encaixa no centro (ou na margem) a menos disto

  var palco = { card: null, selecao: null, margem: true, rosto: false, analises: {} };
  var gesto = null;

  function el(id) {
    return document.getElementById(id);
  }

  function P() {
    return window.Tela.principal;
  }

  function S() {
    return P().estado;
  }

  function E() {
    return window.Tela.estado;
  }

  function copia(v) {
    return JSON.parse(JSON.stringify(v));
  }

  function escala() {
    var r = el("palco-card").getBoundingClientRect();
    return r.width / CARD_L || 0;
  }

  // ---------------------------------------------------------------- a conta das alças (pura)

  /* A caixa {x, y, l, a, rot} (px do card, sem rotação) puxada pela alça `alca` (n, ne, e… ) em (dx, dy) px do
   * card. opcoes: {proporcao, minimo}. Reta: a borda oposta fica parada. Girada: o centro fica parado e o
   * movimento conta nos eixos da peça. */
  function redimensionar(c, alca, dx, dy, opcoes) {
    var o = opcoes || {};
    var minimo = o.minimo == null ? MINIMO : o.minimo;
    var rot = c.rot || 0;
    var r = (rot * Math.PI) / 180;
    var du = dx * Math.cos(r) + dy * Math.sin(r);
    var dv = -dx * Math.sin(r) + dy * Math.cos(r);
    var sx = alca.indexOf("e") >= 0 ? 1 : alca.indexOf("w") >= 0 ? -1 : 0;
    var sy = alca.indexOf("s") >= 0 ? 1 : alca.indexOf("n") >= 0 ? -1 : 0;
    var vezes = rot ? 2 : 1;
    var l = c.l + sx * du * vezes;
    var a = c.a + sy * dv * vezes;
    if (o.proporcao && c.l > 0 && c.a > 0) {
      var fl = l / c.l;
      var fa = a / c.a;
      var f = sx && sy ? (Math.abs(fl - 1) >= Math.abs(fa - 1) ? fl : fa) : sx ? fl : fa;
      f = Math.max(f, minimo / c.l, minimo / c.a);
      l = c.l * f;
      a = c.a * f;
    } else {
      if (sx) l = Math.max(l, minimo);
      if (sy) a = Math.max(a, minimo);
    }
    if (rot) return { x: c.x + c.l / 2 - l / 2, y: c.y + c.a / 2 - a / 2, l: l, a: a };
    return { x: sx < 0 ? c.x + c.l - l : c.x, y: sy < 0 ? c.y + c.a - a : c.y, l: l, a: a };
  }

  // ---------------------------------------------------------------- a zona do rosto (pura)

  function rostoNoCard(analise, p) {
    if (!analise || !analise.rosto || !analise.l || !analise.a) return null;
    var r = analise.rosto;
    var temCaixa = p.x != null;
    var px = temCaixa ? p.x : 0;
    var py = temCaixa ? p.y : 0;
    var pl = temCaixa ? p.l : CARD_L;
    var pa = temCaixa ? p.a : CARD_A;
    var j = window.CM.janela(analise.l, analise.a, pl, pa, p.enq || {});
    var k = pl / j.sl;
    var x0 = Math.max(r.x * analise.l, j.sx);
    var y0 = Math.max(r.y * analise.a, j.sy);
    var x1 = Math.min((r.x + r.l) * analise.l, j.sx + j.sl);
    var y1 = Math.min((r.y + r.a) * analise.a, j.sy + j.sa);
    if (x1 < x0 || y1 < y0) return null;
    var l = (x1 - x0) * k;
    var a = (y1 - y0) * k;
    return {
      x: px + (x0 - j.sx) * k - l * FOLGA_ROSTO,
      y: py + (y0 - j.sy) * k - a * FOLGA_ROSTO,
      l: l * (1 + 2 * FOLGA_ROSTO),
      a: a * (1 + 2 * FOLGA_ROSTO),
    };
  }

  // ---------------------------------------------------------------- o que está no palco

  function alvo() {
    return el("palco-card");
  }

  function pecaDe(id) {
    return S().atual ? E().acharPeca(S().atual, palco.card, id) : null;
  }

  function divDe(id) {
    return alvo().querySelector('.peca[data-id="' + CSS.escape(id) + '"]');
  }

  function caixaDe(id) {
    var lista;
    try {
      lista = window.CM.caixas(alvo());
    } catch (e) {
      return null;
    }
    for (var i = 0; i < lista.length; i++) if (lista[i].card === palco.card && lista[i].peca === id) return lista[i];
    return null;
  }

  function alcasDe(p) {
    if (!p) return [];
    if (p.tipo === "texto") return LATERAIS;
    if (p.tipo === "tarja") return p.l ? LATERAIS : [];
    if (p.tipo === "foto" || p.tipo === "video" || p.tipo === "forma" || p.tipo === "desenho") return TODAS;
    return [];
  }

  // os recortes que andam com a foto: o mesmo arquivo e a mesma caixa
  function recortesDa(p) {
    return window.Tela.camadas.recortesDa(E().acharCard(S().atual, palco.card).pecas, p);
  }

  function pecaNoPonto(cx, cy) {
    var raiz = alvo();
    var lista = document.elementsFromPoint(cx, cy);
    for (var i = 0; i < lista.length; i++) {
      if (!raiz.contains(lista[i])) continue;
      var p = lista[i].closest(".peca");
      if (!p || !raiz.contains(p) || !p.dataset.id || p.classList.contains("fundo")) continue;
      if (p.dataset.tipo === "desenho" && !tintaNoPonto(p, lista, cx, cy)) continue;
      return p.dataset.id;
    }
    return null;
  }

  /* Desenho (moldura com furo, textura): como no Canva, ele só pega o clique onde tem tinta. SVG: o ponto cai
   * numa forma desenhada (não só na caixa do <svg>). Imagem: o alfa do pixel no ponto (conta o giro e o
   * `object-fit: contain`). */
  var ALFA_MINIMO = 16;
  var alfas = {}; // url -> {l, a, dados}, ou null se a imagem não deu pra ler

  function tintaNoPonto(div, lista, cx, cy) {
    var svg = div.querySelector("svg");
    if (svg) {
      for (var i = 0; i < lista.length; i++) {
        if (lista[i] !== svg && svg.contains(lista[i])) return true;
      }
      return false;
    }
    var img = div.querySelector("img");
    if (!img || !img.naturalWidth) return true;
    var m = alfaDe(img);
    if (!m) return true;
    // o ponto no eixo da peça, sem o giro (em volta do centro), em px da caixa sem escala
    var r = div.getBoundingClientRect();
    var k = escala() || 1;
    var w = div.offsetWidth;
    var h = div.offsetHeight;
    var rot = (parseFloat((div.style.transform.match(/rotate\(([-\d.e]+)deg\)/) || [])[1]) || 0) * Math.PI / 180;
    var dx = (cx - (r.left + r.width / 2)) / k;
    var dy = (cy - (r.top + r.height / 2)) / k;
    var u = dx * Math.cos(rot) + dy * Math.sin(rot) + w / 2;
    var v = -dx * Math.sin(rot) + dy * Math.cos(rot) + h / 2;
    var s = Math.min(w / m.l, h / m.a);
    var px = Math.floor((u - (w - m.l * s) / 2) / s);
    var py = Math.floor((v - (h - m.a * s) / 2) / s);
    if (px < 0 || py < 0 || px >= m.l || py >= m.a) return false;
    return m.dados[(py * m.l + px) * 4 + 3] >= ALFA_MINIMO;
  }

  function alfaDe(img) {
    var u = img.currentSrc || img.src;
    if (Object.prototype.hasOwnProperty.call(alfas, u)) return alfas[u];
    var m = null;
    try {
      var l = img.naturalWidth;
      var a = img.naturalHeight;
      var tela = document.createElement("canvas");
      tela.width = l;
      tela.height = a;
      var c = tela.getContext("2d", { willReadFrequently: true });
      c.drawImage(img, 0, 0);
      m = { l: l, a: a, dados: c.getImageData(0, 0, l, a).data };
    } catch (e) {
      m = null; // imagem que não dá pra ler: o desenho pega o clique inteiro, como antes
    }
    alfas[u] = m;
    return m;
  }

  // ---------------------------------------------------------------- camadas de cima

  function pintarGuias() {
    var camada = el("palco-guias");
    camada.textContent = "";
    var g = (S().guias || {})[palco.card];
    camada.hidden = !palco.margem || !g;
    if (camada.hidden) return;
    var k = escala();
    var m = g.margens;
    function linha(nome, vertical, pos, rotulo) {
      var d = document.createElement("div");
      d.className = "guia " + (vertical ? "guia-v" : "guia-h");
      d.dataset.guia = nome;
      if (vertical) d.style.left = pos * k + "px";
      else d.style.top = pos * k + "px";
      if (rotulo) {
        var r = document.createElement("span");
        r.className = "guia-rotulo";
        r.textContent = rotulo;
        d.appendChild(r);
      }
      camada.appendChild(d);
    }
    linha("esq", true, m[0]);
    linha("dir", true, CARD_L - m[2]);
    linha("cima", false, m[1]);
    linha("baixo", false, CARD_A - m[3]);
    if (g.assinatura != null) linha("assinatura", false, g.assinatura, "64 px da assinatura");
  }

  // uma área tracejada sobre o rosto de cada foto (e do fundo de foto) do card aberto
  function pintarRosto() {
    var camada = el("palco-rosto");
    camada.textContent = "";
    var card = S().atual ? E().acharCard(S().atual, palco.card) : null;
    camada.hidden = !palco.rosto || !card;
    if (camada.hidden) return;
    var k = escala();
    var fotos = (card.fundo && (card.fundo.tipo === "foto" || card.fundo.tipo === "video") ? [card.fundo] : []).concat((card.pecas || []).filter(function (p) {
      return p.tipo === "foto" || p.tipo === "video";
    }));
    fotos.forEach(function (f) {
      var z = rostoNoCard(palco.analises[f.arquivo], f);
      if (!z) return;
      var d = document.createElement("div");
      d.className = "zona-rosto";
      d.dataset.arquivo = f.arquivo;
      porNaCaixa(d, z, k);
      camada.appendChild(d);
    });
  }

  function analises(mapa) {
    palco.analises = mapa || {};
    pintarRosto();
  }

  function porNaCaixa(d, c, k) {
    d.style.left = c.x * k + "px";
    d.style.top = c.y * k + "px";
    d.style.width = c.l * k + "px";
    d.style.height = c.a * k + "px";
  }

  function pintarSelecao() {
    var camada = el("palco-camada");
    camada.textContent = "";
    if (!palco.selecao) return null;
    var k = escala();
    var d = document.createElement("div");
    d.className = "selecao";
    if (palco.selecao === "fundo") {
      d.classList.add("selecao-fundo");
      porNaCaixa(d, { x: 0, y: 0, l: CARD_L, a: CARD_A }, k);
      camada.appendChild(d);
      return d;
    }
    var c = caixaDe(palco.selecao);
    if (!c) return null;
    porNaCaixa(d, c, k);
    if (c.rot) d.style.transform = "rotate(" + c.rot + "deg)";
    alcasDe(pecaDe(palco.selecao)).forEach(function (nome) {
      var a = document.createElement("div");
      a.className = "alca alca-" + nome;
      a.dataset.alca = nome;
      a.style.left = POSICAO[nome][0] + "%";
      a.style.top = POSICAO[nome][1] + "%";
      d.appendChild(a);
    });
    // a alça de girar, acima do meio da caixa (toda peça gira, como no Canva)
    var g = document.createElement("div");
    // peça colada no topo do card: a alça vai pra baixo dela, senão fica fora do palco
    g.className = "alca alca-girar" + (c.y * k < 36 ? " alca-girar-baixo" : "");
    g.dataset.alca = "girar";
    g.title = "girar (Shift: de 15 em 15 graus)";
    d.appendChild(g);
    camada.appendChild(d);
    return d;
  }

  function pintar() {
    if (!S().atual) return;
    pintarGuias();
    pintarRosto();
    pintarSelecao();
  }

  function avisar() {
    document.dispatchEvent(new CustomEvent("tela:selecao", { detail: { card: palco.card, selecao: palco.selecao } }));
  }

  function selecionar(id) {
    if (id && id !== "fundo" && !pecaDe(id)) id = null;
    var mudou = id !== palco.selecao;
    palco.selecao = id || null;
    pintarSelecao();
    if (mudou) avisar();
  }

  function desenhou() {
    var aberto = S().aberto;
    if (aberto !== palco.card) {
      palco.card = aberto;
      palco.selecao = null;
      avisar();
    } else if (palco.selecao && palco.selecao !== "fundo" && !pecaDe(palco.selecao)) {
      palco.selecao = null;
      avisar();
    }
    pintar();
    document.dispatchEvent(new CustomEvent("tela:desenhou", { detail: { card: palco.card } }));
  }

  function abrir(id) {
    return P().abrir(id);
  }

  // ---------------------------------------------------------------- gestos

  function editando(no) {
    return !!(no && no.closest && no.closest('[contenteditable="plaintext-only"], [contenteditable="true"]'));
  }

  function aoApertar(e) {
    if (e.button !== 0 || !S().atual || editando(e.target)) return;
    var alca = e.target.closest && e.target.closest(".alca");
    if (alca) {
      var c = caixaDe(palco.selecao);
      var p = pecaDe(palco.selecao);
      if (!c || !p) return;
      e.preventDefault();
      if (alca.dataset.alca === "girar") {
        // o centro do giro é o centro da peça desenhada (girar em volta do centro não tira o centro do lugar)
        var dv = divDe(p.id);
        var rr = dv ? dv.getBoundingClientRect() : null;
        var r0 = el("palco-card").getBoundingClientRect();
        var k0 = escala();
        var cx = rr ? rr.left + rr.width / 2 : r0.left + (c.x + c.l / 2) * k0;
        var cy = rr ? rr.top + rr.height / 2 : r0.top + (c.y + c.a / 2) * k0;
        gesto = { tipo: "girar", id: p.id, peca: copia(p), caixa: c, recortes: recortesDa(p), cx: cx, cy: cy,
                  a0: Math.atan2(e.clientY - cy, e.clientX - cx), rot0: p.rot || 0, x0: e.clientX, y0: e.clientY,
                  andou: false };
        return;
      }
      gesto = { tipo: "alca", alca: alca.dataset.alca, id: p.id, peca: copia(p), caixa: c, recortes: recortesDa(p),
                img: tamanhoDaImagem(p), x0: e.clientX, y0: e.clientY, k: escala(), andou: false };
      return;
    }
    var id = pecaNoPonto(e.clientX, e.clientY);
    selecionar(id || "fundo");
    if (!id) return;
    e.preventDefault();
    var q = pecaDe(id);
    gesto = { tipo: "mover", id: id, peca: copia(q), caixa: caixaDe(id), recortes: recortesDa(q),
              x0: e.clientX, y0: e.clientY, k: escala(), andou: false };
  }

  // o tamanho natural da imagem da foto (ou do desenho de arquivo) já desenhada no palco, ou null
  function tamanhoDaImagem(p) {
    if (!p || !(p.tipo === "foto" || p.tipo === "video" || (p.tipo === "desenho" && !p.svg && p.arquivo))) return null;
    var div = divDe(p.id);
    var img = div && div.querySelector("img");
    return img && img.naturalWidth ? { l: img.naturalWidth, a: img.naturalHeight } : null;
  }

  // foto e vídeo: o lado recorta (o vídeo se mede pela imagem do quadro parado, do mesmo tamanho)
  function emFoto(p) {
    return p.tipo === "foto" || p.tipo === "video";
  }

  function canto(alca) {
    return alca.length === 2;
  }

  // a nova caixa da peça (px do card) no meio de um gesto. Foto e desenho de arquivo: o canto escala por igual
  // (o pedaço visível da foto é o mesmo); o lado da foto recorta, sem passar da borda da foto
  function caixaNova(g, dx, dy, proporcao) {
    if (g.tipo === "mover") return { x: g.caixa.x + dx, y: g.caixa.y + dy, l: g.caixa.l, a: g.caixa.a };
    var c = { x: g.caixa.x, y: g.caixa.y, l: g.caixa.l, a: g.caixa.a, rot: g.caixa.rot };
    var todas = alcasDe(g.peca) === TODAS;
    var escala = todas && (proporcao || (g.img && canto(g.alca)));
    var n = redimensionar(c, g.alca, dx, dy, { proporcao: escala });
    if (g.img && emFoto(g.peca) && !canto(g.alca)) n = limiteDaFoto(g.peca, g.img, n);
    return n;
  }

  /* Onde a foto inteira cai, em px do card (no eixo da peça): {esq, cima, dir, baixo, sx, sy, k}, com
   * k = px do card por px da imagem e (sx, sy) o canto da janela na imagem. */
  function fotoNaCaixa(p, img) {
    var j = window.CM.janela(img.l, img.a, p.l, p.a, p.enq || {});
    var k = p.l / j.sl;
    return { esq: p.x - j.sx * k, cima: p.y - j.sy * k, dir: p.x + (img.l - j.sx) * k, baixo: p.y + (img.a - j.sy) * k,
             sx: j.sx, sy: j.sy, k: k };
  }

  // a caixa `n` (recortando a foto `p`) presa dentro da foto: não aparece vazio nem a foto estica
  function limiteDaFoto(p, img, n) {
    var b = fotoNaCaixa(p, img);
    if (p.rot) {
      // girada: o centro fica parado e a caixa cresce dos dois lados
      var cx = n.x + n.l / 2;
      var cy = n.y + n.a / 2;
      var l = Math.min(n.l, 2 * Math.min(cx - b.esq, b.dir - cx));
      var a = Math.min(n.a, 2 * Math.min(cy - b.cima, b.baixo - cy));
      return { x: cx - l / 2, y: cy - a / 2, l: l, a: a };
    }
    var x0 = Math.max(n.x, b.esq);
    var y0 = Math.max(n.y, b.cima);
    var x1 = Math.min(n.x + n.l, b.dir);
    var y1 = Math.min(n.y + n.a, b.baixo);
    return { x: x0, y: y0, l: x1 - x0, a: y1 - y0 };
  }

  function arred(v, casas) {
    var k = Math.pow(10, casas);
    return Math.round(v * k) / k;
  }

  /* O `enq` da foto `p` recortada na caixa `q` ({x, y, l, a}, px do card): a imagem fica no mesmo lugar e no
   * mesmo tamanho; só a borda da caixa mostra mais ou menos dela. */
  function enqRecortado(p, img, q) {
    var b = fotoNaCaixa(p, img);
    var sl = q.l / b.k;
    var sa = q.a / b.k;
    var sx = b.sx + (q.x - p.x) / b.k;
    var sy = b.sy + (q.y - p.y) / b.k;
    return {
      x: arred((sx + sl / 2) / img.l, 4),
      y: arred((sy + sa / 2) / img.a, 4),
      zoom: arred(Math.max(1, b.k / Math.max(q.l / img.l, q.a / img.a)), 4),
    };
  }

  // os campos novos de uma peça, a partir de quanto a caixa andou (a peça guarda x da âncora e l sem a folga)
  function camposNovos(g, p, n) {
    var c = g.caixa;
    var dl = n.l - c.l;
    var campos = { x: Math.round(p.x + (n.x - c.x) + dl * (p.tipo === "tarja" ? ANCORA[p.ancora] || 0 : 0)) };
    if (g.tipo === "mover" || (p.tipo !== "texto" && p.tipo !== "tarja")) campos.y = Math.round(p.y + (n.y - c.y));
    if (g.tipo === "alca") {
      campos.l = Math.round(p.l + dl);
      if (p.tipo !== "texto" && p.tipo !== "tarja") campos.a = Math.round(p.a + (n.a - c.a));
      // o lado da foto (e do recorte dela) recorta: o enquadramento acompanha pra imagem não andar
      if (g.img && emFoto(g.peca) && !canto(g.alca) && (emFoto(p) || p.tipo === "recorte")) {
        campos.enq = enqRecortado(p, g.img, campos);
      }
    }
    return campos;
  }

  // a foto redesenhada a cada quadro durante o gesto das alças (a imagem acompanha a caixa, como vai ficar)
  var previa = { op: null, quadro: false, desenhando: false };

  function desenharPrevia() {
    previa.quadro = false;
    if (previa.desenhando || !previa.op) return;
    var op = previa.op;
    previa.op = null;
    previa.desenhando = true;
    P().previa(op).then(function () {
      previa.desenhando = false;
      if (previa.op && !previa.quadro) pedirQuadro();
    });
  }

  function pedirQuadro() {
    previa.quadro = true;
    window.requestAnimationFrame(desenharPrevia);
  }

  function opDoGesto(g, n) {
    var ops = [g.peca].concat(g.recortes).map(function (p) {
      return { op: "peca", card: palco.card, peca: p.id, campos: camposNovos(g, p, n) };
    });
    return ops.length > 1 ? { op: "lote", ops: ops } : ops[0];
  }

  /* Encaixe ao arrastar (como no Canva): o centro da peça cruzando o centro do card (540, 675) encaixa e mostra
   * a linha de centro; a borda encostando na margem da marca também (só peça sem giro). Pura:
   * encaixar(caixa, margens | null, livre) -> {caixa, linhas: [{nome, vertical, pos}]}; `livre` (Cmd/Ctrl
   * segurado) não encaixa, só mostra a linha quando o centro cai exatamente nela. */
  function encaixar(n, margens, livre, girada) {
    var c = { x: n.x, y: n.y, l: n.l, a: n.a };
    var linhas = [];
    function eixo(vertical) {
      var pos = vertical ? "x" : "y";
      var tam = vertical ? "l" : "a";
      var meio = (vertical ? CARD_L : CARD_A) / 2;
      var alvos = [{ nome: vertical ? "centro-v" : "centro-h", linha: meio, ponto: c[pos] + c[tam] / 2, desloca: 0.5 }];
      if (margens && !girada) {
        var lado = vertical ? CARD_L : CARD_A;
        var ini = vertical ? margens[0] : margens[1];
        var fim = lado - (vertical ? margens[2] : margens[3]);
        alvos.push({ nome: vertical ? "esq" : "cima", linha: ini, ponto: c[pos], desloca: 0 });
        alvos.push({ nome: vertical ? "dir" : "baixo", linha: fim, ponto: c[pos] + c[tam], desloca: 1 });
      }
      for (var i = 0; i < alvos.length; i++) {
        var a = alvos[i];
        var falta = a.linha - a.ponto;
        if (Math.abs(falta) < 1e-6 || (!livre && Math.abs(falta) < ENCAIXE)) {
          c[pos] = a.linha - c[tam] * a.desloca;
          linhas.push({ nome: a.nome, vertical: vertical, pos: a.linha });
          return;
        }
      }
    }
    eixo(true);
    eixo(false);
    return { caixa: c, linhas: linhas };
  }

  function pintarEncaixe(linhas) {
    var camada = el("palco-encaixe");
    if (!camada) return;
    camada.textContent = "";
    var k = escala();
    (linhas || []).forEach(function (l) {
      var d = document.createElement("div");
      d.className = "encaixe " + (l.vertical ? "encaixe-v" : "encaixe-h");
      d.dataset.encaixe = l.nome;
      if (l.vertical) d.style.left = l.pos * k + "px";
      else d.style.top = l.pos * k + "px";
      camada.appendChild(d);
    });
  }

  function aoMover(e) {
    var g = gesto;
    if (!g) return;
    var dxt = e.clientX - g.x0;
    var dyt = e.clientY - g.y0;
    if (!g.andou && Math.sqrt(dxt * dxt + dyt * dyt) < LIMIAR_PX) return;
    if (!g.andou) {
      g.andou = true;
      S().gesto = true;
    }
    if (g.tipo === "girar") {
      girarAoVivo(g, e);
      return;
    }
    var n = caixaNova(g, dxt / g.k, dyt / g.k, e.shiftKey);
    var guias = (S().guias || {})[palco.card];
    if (g.tipo === "mover") {
      var enc = encaixar(n, guias ? guias.margens : null, e.metaKey || e.ctrlKey, !!(g.caixa && g.caixa.rot));
      n = enc.caixa;
      pintarEncaixe(enc.linhas);
    } else {
      // redimensionando: só mostra a linha quando o centro cai no centro do card (sem encaixar)
      pintarEncaixe(encaixar(n, null, true, true).linhas);
    }
    g.ultima = n;
    if (g.tipo === "alca" && g.img) {
      previa.op = opDoGesto(g, n);
      if (!previa.quadro) pedirQuadro();
    }
    if (!(g.tipo === "alca" && g.img)) [g.peca].concat(g.recortes).forEach(function (p) {
      var div = divDe(p.id);
      if (!div) return;
      var campos = camposNovos(g, p, n);
      div.style.left = (campos.x != null ? campos.x : p.x) + "px";
      if (campos.y != null) div.style.top = campos.y + "px";
      if (campos.l != null) div.style.width = campos.l + "px";
      if (campos.a != null) div.style.height = campos.a + "px";
    });
    var sel = el("palco-camada").querySelector(".selecao");
    if (sel && g.caixa) porNaCaixa(sel, n, g.k);
  }

  // o giro: o ângulo do ponteiro em volta do centro da peça, somado ao `rot` que ela tinha (Shift: de 15 em 15)
  function girarAoVivo(g, e) {
    var delta = ((Math.atan2(e.clientY - g.cy, e.clientX - g.cx) - g.a0) * 180) / Math.PI;
    var rot = normalGraus(g.rot0 + delta);
    rot = e.shiftKey ? Math.round(rot / 15) * 15 : Math.round(rot * 10) / 10;
    g.rot = rot;
    [g.peca].concat(g.recortes).forEach(function (p) {
      var div = divDe(p.id);
      if (div) div.style.transform = rot ? "rotate(" + rot + "deg)" : "none";
    });
    var sel = el("palco-camada").querySelector(".selecao");
    if (sel) sel.style.transform = rot ? "rotate(" + rot + "deg)" : "none";
  }

  function normalGraus(v) {
    v = v % 360;
    if (v > 180) v -= 360;
    if (v <= -180) v += 360;
    return v;
  }

  function aoSoltar() {
    var g = gesto;
    gesto = null;
    pintarEncaixe(null);
    if (!g) return;
    if (g.tipo === "girar") {
      if (!g.andou || g.rot == null) return;
      S().gesto = false;
      var ops = [g.peca].concat(g.recortes).map(function (p) {
        return { op: "peca", card: palco.card, peca: p.id, campos: { rot: g.rot } };
      });
      P().mudou(ops.length > 1 ? { op: "lote", ops: ops } : ops[0]);
      P().gravarAgora();
      return;
    }
    if (!g.andou || !g.ultima) return;
    S().gesto = false;
    previa.op = null;
    var op = opDoGesto(g, g.ultima);
    if (g.tipo === "alca" && (g.peca.tipo === "texto" || g.peca.tipo === "tarja")) {
      P().mudouMedindo(op).then(P().gravarAgora);
      return;
    }
    P().mudou(op);
    P().gravarAgora();
  }

  function aoCancelar() {
    pintarEncaixe(null);
    previa.op = null;
    if (gesto && gesto.andou) S().gesto = false;
    gesto = null;
    P().redesenharAberto();
  }

  function escrevendo(no) {
    return no && (no.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(no.tagName));
  }

  function teclas(e) {
    if (escrevendo(e.target) || !S().atual) return;
    if (e.key === "Escape") {
      if (palco.selecao) selecionar(null);
      return;
    }
    var seta = SETAS[e.key];
    if (!seta || e.metaKey || e.ctrlKey || e.altKey || !palco.selecao || palco.selecao === "fundo") return;
    var p = pecaDe(palco.selecao);
    if (!p) return;
    e.preventDefault();
    var passo = e.shiftKey ? 10 : 1;
    var ops = [p].concat(recortesDa(p)).map(function (q) {
      return { op: "peca", card: palco.card, peca: q.id, campos: { x: q.x + seta[0] * passo, y: q.y + seta[1] * passo } };
    });
    P().mudou(ops.length > 1 ? { op: "lote", ops: ops } : ops[0], palco.card + "/" + p.id + "/setas");
  }

  function iniciar() {
    el("palco-moldura").addEventListener("pointerdown", aoApertar);
    document.addEventListener("pointermove", aoMover);
    document.addEventListener("pointerup", aoSoltar);
    document.addEventListener("pointercancel", aoCancelar);
    document.addEventListener("keydown", teclas);
    // clicar no palco fora do card tira a seleção
    el("palco").addEventListener("pointerdown", function (e) {
      if (!el("palco-moldura").contains(e.target)) selecionar(null);
    });
    el("guia-margem").addEventListener("click", function () {
      palco.margem = !palco.margem;
      el("guia-margem").setAttribute("aria-pressed", palco.margem ? "true" : "false");
      pintarGuias();
    });
    el("guia-rosto").addEventListener("click", function () {
      palco.rosto = !palco.rosto;
      el("guia-rosto").setAttribute("aria-pressed", palco.rosto ? "true" : "false");
      pintarRosto();
    });
  }

  window.Tela = window.Tela || {};
  window.Tela.palco = {
    abrir: abrir,
    selecionar: selecionar,
    desenhou: desenhou,
    redimensionar: redimensionar,
    limiteDaFoto: limiteDaFoto,
    encaixar: encaixar,
    enqRecortado: enqRecortado,
    pecaNoPonto: pecaNoPonto,
    rostoNoCard: rostoNoCard,
    analises: analises,
  };
  Object.defineProperty(window.Tela.palco, "escala", { get: escala });
  Object.defineProperty(window.Tela.palco, "selecao", {
    get: function () {
      return palco.selecao;
    },
  });
  Object.defineProperty(window.Tela.palco, "card", {
    get: function () {
      return palco.card;
    },
  });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
