/* carrossel maravi: o desenhador de card.
 *
 * Um desenhador só pra tela, prévia, PNG e PDF. Não sabe nada de quem o chama.
 *
 *   await CM.desenhar(projeto, {base, cssFontes, semTexto, alvo, aoVivo})
 *     projeto   o projeto.json com `marca` já completa (todas as chaves da marca)
 *     base      URL da pasta do projeto, terminada em "/"; `arquivo` relativo sai dela
 *     cssFontes blocos @font-face das fontes da marca
 *     semTexto  só as letras ficam transparentes (tarja, sombra, película e degradê continuam)
 *     alvo      elemento onde os cards entram (padrão: #cards, ou o body)
 *     aoVivo    o vídeo toca (mudo, em loop no corte) por cima do quadro parado: só a tela
 *   CM.medidas(alvo?) -> [{card, peca, x, y, l, a, linhas, estoura, largura, altura}] de texto e tarja
 *     x, y, l, a      caixa medida no card (alinhada aos eixos, mesmo com rotação)
 *     largura, altura tamanho da peça sem rotação (o que se grava de volta no projeto)
 *   CM.caixas(alvo?) -> [{card, peca, tipo, x, y, l, a, rot, caixa: {x, y, l, a}}] de todas as peças (sem o fundo)
 *     x, y, l, a      a peça sem rotação (texto: altura medida; tarja: borda esquerda real, largura e altura medidas)
 *     caixa           a caixa reta que contém a peça girada
 *
 * Cada alvo guarda o projeto que foi desenhado nele; sem `alvo`, medidas e caixas são do último desenho.
 * Tudo em px do card, mesmo com o card escalado por CSS (a tela): divide-se pela escala da `section`.
 *
 * Tarja: `ancora` diz qual ponto dela fica em `x` (esq, centro ou dir); `y` é sempre o topo.
 *
 * Unidades: px do card (1080 x 1350); `rot` em graus, horário, em volta do centro da peça;
 * `espaco_letras` em em (0.1 num texto de 100 px = 10 px por letra); `trat.desfoque` em px.
 *
 * Foto: primeiro os ajustes de cor (brilho, contraste, realces/sombras, saturação), depois o
 * desfoque, e por cima a película de `escurecer` e o `degrade`. No padrão nenhum filtro entra.
 * A película e o degradê saem na cor `trat.cor` (hex ou nome da paleta; padrão preto), e o degradê
 * parte da borda `trat.degrade_de` da caixa da foto (baixo, cima, esq ou dir; padrão baixo).
 * Um recorte se desenha igual à sua foto de origem (a primeira peça foto do card com o mesmo
 * arquivo, ou o fundo de foto com ele): a mesma foto com o mesmo tratamento inteiro, recortada
 * na silhueta da pessoa; o degradê fica no lugar em que está na foto de origem.
 *
 * Vídeo (peça ou fundo): desenha-se como foto, com a imagem do quadro parado (`quadro`, ou o `inicio`) que o
 * motor tira em fotos/.analise/<arquivo>.quadro-<ms>.jpg; com `aoVivo`, um <video> no mesmo enquadramento e com o
 * mesmo filtro toca por cima, do `inicio` ao `fim`, e volta.
 */
(function () {
  "use strict";

  var CARD_L = 1080;
  var CARD_A = 1350;
  var EMOJI = '"Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji"';
  var SOMBRA_RAIO = 60;
  var SOMBRA_OPACIDADE = 0.45;
  var DEGRADE_ALCANCE = 55; // % da caixa da foto que o degradê cobre, a partir da borda de onde parte
  var DEGRADE_RUMO = { baixo: "to top", cima: "to bottom", esq: "to right", dir: "to left" };
  var CURVA_TRECHOS = 64; // a curva de tons é uma tabela com 65 pontos
  var CURVA_FORCA = 0.15; // realces ou sombras em ±1 sobem/descem o meio da sua metade em 15% (até 1/2π a curva só sobe)
  var SVG_NS = "http://www.w3.org/2000/svg";
  var CURVA_MINIMA = 0.5; // graus: abaixo disso o texto é reto (a mesma conta do canva.py)

  var estado = { alvo: null, filtros: 0, mascaras: 0, desenhos: 0, curvas: 0 };
  var porAlvo = new WeakMap(); // alvo -> {projeto} do último desenho nele (alvo que sai da página é esquecido)

  function erro(msg) {
    return new Error("CM: " + msg);
  }

  // ---------------------------------------------------------------- contas (iguais às de geometria.py)

  function prender(v, menor, maior) {
    return Math.min(Math.max(v, menor), maior);
  }

  // Retângulo da imagem (px da imagem) que aparece numa caixa caixaL x caixaA.
  function janela(largImg, altImg, caixaL, caixaA, enq) {
    enq = enq || {};
    var zoom = Math.max(enq.zoom == null ? 1 : enq.zoom, 1);
    var escala = Math.max(caixaL / largImg, caixaA / altImg) * zoom;
    var sl = caixaL / escala;
    var sa = caixaA / escala;
    var sx = prender((enq.x == null ? 0.5 : enq.x) * largImg - sl / 2, 0, largImg - sl);
    var sy = prender((enq.y == null ? 0.5 : enq.y) * altImg - sa / 2, 0, altImg - sa);
    return { sx: sx, sy: sy, sl: sl, sa: sa };
  }

  function caixaGirada(x, y, l, a, cx, cy, rot) {
    var r = (rot * Math.PI) / 180;
    var c = Math.cos(r);
    var s = Math.sin(r);
    var xs = [];
    var ys = [];
    [[x, y], [x + l, y], [x, y + a], [x + l, y + a]].forEach(function (q) {
      var dx = q[0] - cx;
      var dy = q[1] - cy;
      xs.push(cx + dx * c - dy * s);
      ys.push(cy + dx * s + dy * c);
    });
    var x0 = Math.min.apply(null, xs);
    var y0 = Math.min.apply(null, ys);
    return { x: x0, y: y0, l: Math.max.apply(null, xs) - x0, a: Math.max.apply(null, ys) - y0 };
  }

  // ---------------------------------------------------------------- arquivos

  function codificar(caminho) {
    return caminho.split("/").map(encodeURIComponent).join("/");
  }

  // `arquivo` relativo à pasta do projeto, ou caminho absoluto.
  function url(arquivo, base) {
    var c = String(arquivo).replace(/\\/g, "/");
    if (/^[A-Za-z]:\//.test(c)) return "file:///" + c.slice(0, 2) + codificar(c.slice(2));
    if (c.charAt(0) === "/") return "file://" + codificar(c);
    return new URL(codificar(c), base || document.baseURI).href;
  }

  // fotos/x.mp4, 1.5 -> fotos/.analise/x.mp4.quadro-1500.jpg (a mesma conta de video.py)
  function arquivoDoQuadro(arquivo, segundos) {
    var c = String(arquivo).replace(/\\/g, "/");
    var i = c.lastIndexOf("/");
    return (i >= 0 ? c.slice(0, i + 1) : "") + ".analise/" + c.slice(i + 1) + ".quadro-" +
      Math.floor(Number(segundos) * 1000 + 0.5) + ".jpg";
  }

  function segundoDoQuadro(v) {
    return v.quadro != null ? v.quadro : v.inicio || 0;
  }

  // fotos/x.jpg -> fotos/.analise/x.jpg.recorte.png
  function arquivoDoRecorte(arquivo) {
    var c = String(arquivo).replace(/\\/g, "/");
    var i = c.lastIndexOf("/");
    return (i >= 0 ? c.slice(0, i + 1) : "") + ".analise/" + c.slice(i + 1) + ".recorte.png";
  }

  function carregarImagem(endereco, arquivo) {
    return new Promise(function (ok, falha) {
      var img = new Image();
      img.onload = function () {
        ok({ url: endereco, l: img.naturalWidth, a: img.naturalHeight });
      };
      img.onerror = function () {
        falha(erro("não consegui abrir a imagem " + arquivo));
      };
      img.src = endereco;
    });
  }

  // ---------------------------------------------------------------- cores e fontes

  function cor(marca, valor) {
    if (valor == null) return null;
    if (/^#[0-9a-fA-F]{6}$/.test(valor)) return valor;
    var c = marca.cores && marca.cores[valor];
    if (!c) throw erro("a marca não tem a cor " + valor);
    return c;
  }

  function fonteDaVoz(marca, voz) {
    var f = marca.fontes[voz] || (voz === "extra" ? marca.fontes.conversa : null);
    if (!f) throw erro("a marca não tem a fonte " + voz);
    return f;
  }

  // "r,g,b" de uma cor da marca ou hex, pra montar um rgba() com a opacidade da película
  function canais(marca, valor) {
    var hex = cor(marca, valor);
    return [1, 3, 5]
      .map(function (i) {
        return parseInt(hex.slice(i, i + 2), 16);
      })
      .join(",");
  }

  function familiaCss(familia) {
    return '"' + String(familia).replace(/"/g, "") + '", ' + EMOJI + ", sans-serif";
  }

  // ---------------------------------------------------------------- peças

  function caixa(div, p) {
    div.style.left = p.x + "px";
    div.style.top = p.y + "px";
    if (p.l) div.style.width = p.l + "px";
    if (p.a) div.style.height = p.a + "px";
  }

  function girar(div, rot) {
    if (rot) div.style.transform = "rotate(" + rot + "deg)";
  }

  function novaPeca(p) {
    var div = document.createElement("div");
    div.className = "peca peca-" + p.tipo;
    div.dataset.id = p.id || "";
    div.dataset.tipo = p.tipo;
    return div;
  }

  // Bloco de texto (sem posição): usado pela peça texto e dentro da tarja.
  function blocoDeTexto(t, ctx) {
    var marca = ctx.marca;
    var bloco = document.createElement("div");
    bloco.className = "texto";
    bloco.style.fontSize = t.tam + "px";
    bloco.style.lineHeight = String(t.entrelinha == null ? 1.2 : t.entrelinha);
    bloco.style.textAlign = { esq: "left", centro: "center", dir: "right" }[t.alinhamento || "esq"];
    bloco.style.letterSpacing = (t.espaco_letras || 0) + "em";
    var transforma = "none";
    if (t.caixa === "alta") transforma = "uppercase";
    else if (t.papel === "titulo" && marca.titulo_caixa === "alta") transforma = "uppercase";
    else if (t.papel === "titulo" && marca.titulo_caixa === "minusculas") transforma = "lowercase";
    bloco.style.textTransform = transforma;
    if (t.apoio === "sombra") {
      var sombra = document.createElement("div");
      sombra.className = "sombra";
      sombra.style.opacity = String(SOMBRA_OPACIDADE);
      sombra.style.filter = "blur(" + SOMBRA_RAIO + "px)";
      bloco.appendChild(sombra);
    }
    (t.trechos || []).forEach(function (tr) {
      var f = fonteDaVoz(marca, tr.voz);
      var peso = tr.peso == null ? f.peso : tr.peso;
      var fora = document.createElement("span");
      fora.className = "trecho";
      fora.style.fontFamily = familiaCss(f.familia);
      fora.style.fontWeight = String(peso);
      fora.style.fontStyle = tr.italico ? "italic" : "normal";
      var fundo = cor(marca, tr.marca_texto);
      if (fundo) fora.style.backgroundColor = fundo;
      if (tr.alcas) {
        // alças de seleção (barrinha com bolinha em cima no começo, embaixo no fim), na cor do texto
        fora.classList.add("alcas");
        fora.style.color = cor(marca, tr.cor || "texto_escuro");
      }
      var glifos = document.createElement("span");
      glifos.className = "glifos";
      glifos.style.color = cor(marca, tr.cor || "texto_escuro");
      if (tr.sublinhado) glifos.style.textDecoration = "underline";
      glifos.textContent = tr.t;
      fora.appendChild(glifos);
      bloco.appendChild(fora);
      ctx.fontes.push(
        (tr.italico ? "italic " : "") + peso + " " + t.tam + "px " + familiaCss(f.familia)
      );
      ctx.familias.push(String(f.familia).replace(/"/g, ""));
    });
    return bloco;
  }

  function pecaTexto(p, ctx) {
    var div = novaPeca(p);
    div.style.left = p.x + "px";
    div.style.top = p.y + "px";
    div.style.width = p.l + "px";
    div.appendChild(blocoDeTexto(p, ctx));
    if (emCurva(p)) desenharCurva(div, p, ctx);
    girar(div, p.rot);
    return div;
  }

  // ---------------------------------------------------------------- texto em curva

  // Texto com `curva` (graus, -180 a 180): cada linha corre num arco de círculo. O arco da 1ª linha tem o
  // comprimento da coluna (`l`) e abre `curva` graus; positivo sorri (o centro do círculo fica em cima), negativo
  // franze (o centro fica embaixo). As outras linhas são arcos concêntricos, uma entrelinha abaixo. As letras
  // ficam centradas no arco (dominant-baseline central), e a faixa de cada linha tem a altura da entrelinha,
  // como na linha reta. A peça tem a largura da coluna e a altura da faixa toda (o que o `cm medir` grava);
  // a caixa medida é a da tinta das letras. O `.texto` reto continua lá, invisível: é ele que se edita na tela.
  function emCurva(p) {
    return p.tipo === "texto" && Math.abs(p.curva || 0) >= CURVA_MINIMA;
  }

  function transformar(texto, t, marca) {
    if (t.caixa === "alta" || (t.papel === "titulo" && marca.titulo_caixa === "alta")) return texto.toLocaleUpperCase("pt-BR");
    if (t.papel === "titulo" && marca.titulo_caixa === "minusculas") return texto.toLocaleLowerCase("pt-BR");
    return texto;
  }

  // [[{tr, t}]]: as linhas do texto (quebradas no \n), cada uma com os pedaços de cada trecho
  function linhasDosTrechos(t, marca) {
    var linhas = [[]];
    (t.trechos || []).forEach(function (tr) {
      transformar(tr.t || "", t, marca).split("\n").forEach(function (pedaco, i) {
        if (i > 0) linhas.push([]);
        if (pedaco) linhas[linhas.length - 1].push({ tr: tr, t: pedaco });
      });
    });
    return linhas;
  }

  // a geometria dos arcos: raio de cada linha, o centro do círculo e a caixa da faixa toda (sem rotação)
  function arcos(p, n) {
    var theta = (Math.abs(p.curva) * Math.PI) / 180;
    var sinal = p.curva > 0 ? 1 : -1; // 1: o centro em cima (sorri); -1: o centro embaixo (franze)
    var lh = p.tam * (p.entrelinha == null ? 1.2 : p.entrelinha);
    var r0 = p.l / theta;
    var raios = [];
    for (var i = 0; i < n; i++) raios.push(Math.max(lh / 2 + 1, r0 + sinal * i * lh)); // as linhas descem
    var xs = [];
    var ys = [];
    raios.forEach(function (r) {
      [r - lh / 2, r + lh / 2].forEach(function (rr) {
        [-theta / 2, 0, theta / 2].forEach(function (f) {
          xs.push(rr * Math.sin(f));
          ys.push(sinal * rr * Math.cos(f));
        });
      });
    });
    var x0 = Math.min.apply(null, xs);
    var x1 = Math.max.apply(null, xs);
    var y0 = Math.min.apply(null, ys);
    var y1 = Math.max.apply(null, ys);
    return { theta: theta, sinal: sinal, raios: raios, cx: -x0, cy: -y0, l: x1 - x0, a: y1 - y0 };
  }

  function caminhoDoArco(g, r) {
    var dx = r * Math.sin(g.theta / 2);
    var dy = g.sinal * r * Math.cos(g.theta / 2);
    // da ponta esquerda pra direita: por cima (franze) no sentido horário, por baixo (sorri) no anti-horário
    return "M " + arred(g.cx - dx) + " " + arred(g.cy + dy) + " A " + arred(r) + " " + arred(r) + " 0 0 " +
      (g.sinal > 0 ? 0 : 1) + " " + arred(g.cx + dx) + " " + arred(g.cy + dy);
  }

  function svgEl(nome, attrs) {
    var e = document.createElementNS(SVG_NS, nome);
    Object.keys(attrs || {}).forEach(function (k) {
      e.setAttribute(k, attrs[k]);
    });
    return e;
  }

  function desenharCurva(div, p, ctx) {
    var marca = ctx.marca;
    div.classList.add("peca-curva");
    var linhas = linhasDosTrechos(p, marca);
    var g = arcos(p, linhas.length);
    // a caixa da peça abraça a faixa do arco inteira (que pode passar da coluna): é em volta do centro dela que
    // a peça gira, e é ela que a tela seleciona
    var largura = Math.max(p.l, g.l);
    div.style.left = arred(p.x - (largura - p.l) / 2) + "px";
    div.style.width = arred(largura) + "px";
    div.style.height = arred(g.a) + "px";
    var svg = svgEl("svg", { class: "curva", width: arred(g.l), height: arred(g.a),
                             viewBox: "0 0 " + arred(g.l) + " " + arred(g.a) });
    svg.style.left = arred((largura - g.l) / 2) + "px";
    var sombra = null;
    if (p.apoio === "sombra") {
      // a sombra das letras (como a do texto reto, sem o bloco): as mesmas linhas em preto, borradas, atrás
      var fid = "cm-sombra-curva-" + ++estado.curvas;
      var filtro = svgEl("filter", { id: fid, x: "-50%", y: "-50%", width: "200%", height: "200%" });
      filtro.appendChild(svgEl("feGaussianBlur", { stdDeviation: arred(Math.max(4, p.tam * 0.18)) }));
      svg.appendChild(filtro);
      sombra = svgEl("g", { class: "sombra-curva", filter: "url(#" + fid + ")", opacity: SOMBRA_OPACIDADE * 1.6 });
      svg.appendChild(sombra);
    }
    var ancora = { esq: ["0%", "start"], centro: ["50%", "middle"], dir: ["100%", "end"] }[p.alinhamento || "esq"];
    linhas.forEach(function (linha, i) {
      if (!linha.length) return;
      var id = "cm-curva-" + ++estado.curvas;
      svg.appendChild(svgEl("path", { id: id, d: caminhoDoArco(g, g.raios[i]), fill: "none" }));
      var texto = svgEl("text", { class: "glifos", "font-size": p.tam, "dominant-baseline": "central" });
      texto.style.letterSpacing = (p.espaco_letras || 0) + "em";
      var caminho = svgEl("textPath", { href: "#" + id, startOffset: ancora[0], "text-anchor": ancora[1] });
      linha.forEach(function (pedaco) {
        var tr = pedaco.tr;
        var f = fonteDaVoz(marca, tr.voz);
        var span = svgEl("tspan", { fill: cor(marca, tr.cor || "texto_escuro") });
        span.style.fontFamily = familiaCss(f.familia);
        span.style.fontWeight = String(tr.peso == null ? f.peso : tr.peso);
        span.style.fontStyle = tr.italico ? "italic" : "normal";
        if (tr.sublinhado) span.setAttribute("text-decoration", "underline");
        span.textContent = pedaco.t;
        caminho.appendChild(span);
      });
      texto.appendChild(caminho);
      if (sombra) {
        var copia = texto.cloneNode(true);
        copia.setAttribute("class", "sombra-letras");
        Array.prototype.forEach.call(copia.querySelectorAll("tspan"), function (t) {
          t.setAttribute("fill", "#000000");
        });
        sombra.appendChild(copia);
      }
      svg.appendChild(texto);
    });
    div.appendChild(svg);
  }

  // Depois das fontes carregadas: a linha em curva que é mais comprida que o arco dela encolhe até caber (o
  // textPath cortaria as letras que sobram). O tamanho que ficou vai em data-tam (o `medir` devolve como `tam`).
  function encaixarCurvas(alvo) {
    Array.prototype.forEach.call(alvo.querySelectorAll(".peca-curva svg.curva"), function (svg) {
      var textos = svg.querySelectorAll("text.glifos");
      var sombras = svg.querySelectorAll("text.sombra-letras");
      Array.prototype.forEach.call(textos, function (tx, i) {
        var arco = svg.querySelector("#" + CSS.escape(tx.firstChild.getAttribute("href").slice(1)));
        var tam = Number(tx.getAttribute("font-size"));
        for (var volta = 0; volta < 6; volta++) {
          var comprimento = tx.getComputedTextLength();
          var cabe = arco.getTotalLength() - 1;
          if (comprimento <= cabe || !(comprimento > 0)) break;
          tam = Math.floor(tam * (cabe / comprimento) * 100) / 100 - 0.01;
          tx.setAttribute("font-size", tam);
          if (sombras[i]) sombras[i].setAttribute("font-size", tam);
        }
        tx.dataset.tam = String(tam);
      });
    });
  }

  function pecaTarja(p, ctx) {
    var div = novaPeca(p);
    var pad = p.pad || { x: 24, y: 12 };
    div.style.left = p.x + "px";
    div.style.top = p.y + "px";
    // l > 0: a tarja tem essa largura e o texto quebra dentro dela; l = 0: ela abraça o texto
    div.style.width = p.l ? p.l + "px" : "max-content";
    div.style.padding = pad.y + "px " + pad.x + "px";
    div.style.backgroundColor = cor(ctx.marca, p.cor);
    div.style.borderRadius = (p.raio || 0) + "px";
    // ancora: qual ponto da tarja fica em x (esq, padrão: a borda esquerda; centro; dir: a borda direita).
    // `translate` à parte do `transform`: a rotação continua em volta do centro da tarja já no lugar.
    var desloca = { centro: "-50%", dir: "-100%" }[p.ancora];
    if (desloca) div.style.translate = desloca + " 0";
    div.appendChild(blocoDeTexto(p.texto, ctx));
    girar(div, p.rot);
    return div;
  }

  // ---------------------------------------------------------------- ajustes de cor

  function ajuste(trat, campo, padrao) {
    return trat && trat[campo] != null ? trat[campo] : padrao;
  }

  // Curva de tons em sRGB: y = x + força · q · |sen 2πx|, com q = sombras na metade escura e
  // q = realces na clara. Preto, cinza do meio e branco nunca saem do lugar.
  function tabelaDeTons(sombras, realces) {
    var pontos = [];
    for (var i = 0; i <= CURVA_TRECHOS; i++) {
      var x = i / CURVA_TRECHOS;
      var q = x < 0.5 ? sombras : realces;
      pontos.push(prender(x + CURVA_FORCA * q * Math.abs(Math.sin(2 * Math.PI * x)), 0, 1).toFixed(5));
    }
    return pontos.join(" ");
  }

  // Filtro SVG da curva, guardado dentro da peça (`onde`); devolve o id, único na página.
  function filtroDeTons(sombras, realces, onde) {
    estado.filtros += 1;
    var id = "cm-tons-" + estado.filtros;
    var svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("class", "cm-filtros");
    svg.setAttribute("aria-hidden", "true");
    var filtro = document.createElementNS(SVG_NS, "filter");
    filtro.setAttribute("id", id);
    filtro.setAttribute("color-interpolation-filters", "sRGB");
    var transf = document.createElementNS(SVG_NS, "feComponentTransfer");
    var tabela = tabelaDeTons(sombras, realces);
    ["feFuncR", "feFuncG", "feFuncB"].forEach(function (nome) {
      var fn = document.createElementNS(SVG_NS, nome);
      fn.setAttribute("type", "table");
      fn.setAttribute("tableValues", tabela);
      transf.appendChild(fn);
    });
    filtro.appendChild(transf);
    svg.appendChild(filtro);
    onde.appendChild(svg);
    return id;
  }

  // O `filter` CSS dos ajustes de cor de `trat` ("" no padrão).
  function filtroDeCor(trat, onde) {
    var partes = [];
    var brilho = ajuste(trat, "brilho", 1);
    var contraste = ajuste(trat, "contraste", 1);
    var realces = ajuste(trat, "realces", 0);
    var sombras = ajuste(trat, "sombras", 0);
    var saturacao = ajuste(trat, "saturacao", 1);
    if (brilho !== 1) partes.push("brightness(" + brilho + ")");
    if (contraste !== 1) partes.push("contrast(" + contraste + ")");
    if (realces || sombras) partes.push("url(#" + filtroDeTons(sombras, realces, onde) + ")");
    if (saturacao !== 1) partes.push("saturate(" + saturacao + ")");
    return partes.join(" ");
  }

  function imagemEnquadrada(div, p, img) {
    var j = janela(img.l, img.a, p.l, p.a, p.enq);
    var k = p.l / j.sl;
    var el = document.createElement("img");
    el.src = img.url;
    el.alt = "";
    el.style.left = -j.sx * k + "px";
    el.style.top = -j.sy * k + "px";
    el.style.width = img.l * k + "px";
    el.style.height = img.a * k + "px";
    div.appendChild(el);
    return el;
  }

  // A foto `img` enquadrada pela caixa de `p`, com o tratamento `trat` inteiro.
  // `degradeEm` ({x, y, l, a} relativo à caixa de `p`): onde o degradê fica; sem ele, a caixa toda.
  // `video` ({url, inicio, fim}): o vídeo que toca por cima do quadro parado `img`, no mesmo lugar e filtro
  function pintarFoto(div, p, img, trat, degradeEm, marca, video) {
    var rgb = trat.escurecer || trat.degrade ? canais(marca, trat.cor || "#000000") : "";
    var cores = filtroDeCor(trat, div);
    var turvo = (cores ? cores + " " : "") + "blur(" + trat.desfoque + "px)";
    if (trat.desfoque) {
      // o desfoque deixa a borda meio transparente; uma cópia nítida por baixo fecha a caixa
      imagemEnquadrada(div, p, img).style.filter = cores;
      imagemEnquadrada(div, p, img).style.filter = turvo;
    } else {
      imagemEnquadrada(div, p, img).style.filter = cores;
    }
    if (video) videoEnquadrado(div, p, img, video).style.filter = trat.desfoque ? turvo : cores;
    if (trat.escurecer) {
      var pel = document.createElement("div");
      pel.className = "pelicula";
      pel.style.background = "rgba(" + rgb + "," + trat.escurecer + ")";
      div.appendChild(pel);
    }
    if (trat.degrade) {
      var deg = document.createElement("div");
      deg.className = "pelicula";
      if (degradeEm) {
        deg.style.left = degradeEm.x + "px";
        deg.style.top = degradeEm.y + "px";
        deg.style.width = degradeEm.l + "px";
        deg.style.height = degradeEm.a + "px";
        deg.style.right = "auto";
        deg.style.bottom = "auto";
      }
      deg.style.background =
        "linear-gradient(" + (DEGRADE_RUMO[trat.degrade_de] || DEGRADE_RUMO.baixo) + ", rgba(" + rgb + "," +
        trat.degrade + ") 0%, rgba(" + rgb + ",0) " + DEGRADE_ALCANCE + "%)";
      div.appendChild(deg);
    }
  }

  function pecaFoto(p, ctx) {
    var div = novaPeca(p);
    caixa(div, p);
    div.style.borderRadius = (p.raio || 0) + "px";
    pintarFoto(div, p, ctx.imagens[url(p.arquivo, ctx.base)], p.trat || {}, null, ctx.marca);
    girar(div, p.rot);
    return div;
  }

  // o <video> enquadrado como a imagem do quadro (mesmo tamanho natural), mudo, tocando o corte em volta
  function videoEnquadrado(div, p, img, video) {
    var j = janela(img.l, img.a, p.l, p.a, p.enq);
    var k = p.l / j.sl;
    var el = document.createElement("video");
    el.className = "cm-video";
    el.muted = true;
    el.defaultMuted = true;
    el.playsInline = true;
    el.autoplay = true;
    el.preload = "auto";
    el.setAttribute("muted", "");
    el.dataset.inicio = String(video.inicio);
    if (video.fim != null) el.dataset.fim = String(video.fim);
    el.style.left = -j.sx * k + "px";
    el.style.top = -j.sy * k + "px";
    el.style.width = img.l * k + "px";
    el.style.height = img.a * k + "px";
    function voltar() {
      el.currentTime = video.inicio;
      var tocar = el.play();
      if (tocar && tocar.catch) tocar.catch(function () {});
    }
    el.addEventListener("loadedmetadata", function () {
      if (video.inicio) el.currentTime = video.inicio;
    });
    el.addEventListener("timeupdate", function () {
      if (video.fim != null && el.currentTime >= video.fim) voltar();
    });
    el.addEventListener("ended", voltar);
    el.src = video.url;
    div.appendChild(el);
    return el;
  }

  function pecaVideo(p, ctx) {
    var div = novaPeca(p);
    caixa(div, p);
    div.style.borderRadius = (p.raio || 0) + "px";
    var quadro = ctx.imagens[url(arquivoDoQuadro(p.arquivo, segundoDoQuadro(p)), ctx.base)];
    var video = ctx.aoVivo ? { url: url(p.arquivo, ctx.base), inicio: p.inicio || 0, fim: p.fim } : null;
    pintarFoto(div, p, quadro, p.trat || {}, null, ctx.marca, video);
    girar(div, p.rot);
    return div;
  }

  // Máscara SVG com o alfa do recorte, enquadrado como a imagem dele na caixa da peça.
  // (SVG inline: uma `mask-image` de arquivo local não carrega numa página file://.)
  function mascarar(div, p, recorte, ctx) {
    var j = janela(recorte.l, recorte.a, p.l, p.a, p.enq);
    var k = p.l / j.sl;
    estado.mascaras += 1;
    var id = "cm-recorte-" + estado.mascaras;
    var svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("class", "cm-filtros");
    svg.setAttribute("aria-hidden", "true");
    var mascara = document.createElementNS(SVG_NS, "mask");
    mascara.setAttribute("id", id);
    mascara.setAttribute("maskUnits", "userSpaceOnUse");
    // a região precisa ser a caixa da peça: o padrão (-10%, 120%) seria do <svg> de tamanho zero
    mascara.setAttribute("x", "0");
    mascara.setAttribute("y", "0");
    mascara.setAttribute("width", String(p.l));
    mascara.setAttribute("height", String(p.a));
    mascara.style.maskType = "alpha";
    var img = document.createElementNS(SVG_NS, "image");
    img.setAttribute("x", String(-j.sx * k));
    img.setAttribute("y", String(-j.sy * k));
    img.setAttribute("width", String(recorte.l * k));
    img.setAttribute("height", String(recorte.a * k));
    img.setAttribute("preserveAspectRatio", "none");
    ctx.esperas.push(
      new Promise(function (ok) {
        img.addEventListener("load", ok);
        img.addEventListener("error", ok);
      })
    );
    img.setAttribute("href", recorte.url);
    mascara.appendChild(img);
    svg.appendChild(mascara);
    ctx.defs.appendChild(svg);
    div.style.mask = "url(#" + id + ")";
  }

  function pecaRecorte(p, ctx) {
    var div = novaPeca(p);
    caixa(div, p);
    var recorte = ctx.imagens[url(arquivoDoRecorte(p.arquivo), ctx.base)];
    var origem = Object.prototype.hasOwnProperty.call(ctx.origensDoCard, p.arquivo) ? ctx.origensDoCard[p.arquivo] : null;
    var trat = (origem && origem.trat) || {};
    if (origem && (trat.escurecer || trat.degrade || trat.desfoque)) {
      // a foto de origem com o tratamento dela, na silhueta da pessoa (o recorte tem o tamanho da foto)
      mascarar(div, p, recorte, ctx);
      pintarFoto(div, p, ctx.imagens[url(origem.arquivo, ctx.base)], trat,
                 { x: origem.x - p.x, y: origem.y - p.y, l: origem.l, a: origem.a }, ctx.marca);
    } else {
      imagemEnquadrada(div, p, recorte).style.filter = filtroDeCor(trat, div);
    }
    girar(div, p.rot);
    return div;
  }

  function pecaForma(p, ctx) {
    var div = novaPeca(p);
    caixa(div, p);
    var preenchimento = cor(ctx.marca, p.cor);
    var ct = p.contorno;
    if (p.forma === "linha") {
      var esp = ct && ct.esp != null ? ct.esp : 2;
      div.style.height = "0px";
      div.style.borderTop = esp + "px solid " + cor(ctx.marca, (ct && ct.cor) || p.cor || "texto_escuro");
      div.style.transformOrigin = p.l / 2 + "px " + (p.a || 0) / 2 + "px"; // centro da caixa da peça
    } else {
      if (preenchimento) div.style.backgroundColor = preenchimento;
      if (ct) div.style.border = ct.esp + "px solid " + cor(ctx.marca, ct.cor);
      div.style.borderRadius = p.forma === "elipse" ? "50%" : (p.raio || 0) + "px";
    }
    girar(div, p.rot);
    return div;
  }

  // ---------------------------------------------------------------- svg do desenho, só o que desenha

  // Só estes elementos (do espaço de nomes SVG) entram, mais as primitivas de filtro (fe*).
  var SVG_PERMITIDOS = {};
  ("svg g defs symbol use path rect circle ellipse line polyline polygon text tspan textpath title desc " +
    "lineargradient radialgradient stop clippath mask pattern marker image filter")
    .split(" ")
    .forEach(function (n) {
      SVG_PERMITIDOS[n] = true;
    });
  var DATA_IMAGEM = /^data:image\/(png|jpeg|webp|gif)[;,]/i;
  var URL_LOCAL = /^url\(\s*(['"]?)#([^'"()\s]+)\1\s*\)(.*)$/i;

  function elementoPermitido(el) {
    if (el.namespaceURI !== SVG_NS) return false;
    var n = el.localName.toLowerCase();
    return SVG_PERMITIDOS[n] === true || n.indexOf("fe") === 0;
  }

  // sem espaços nem caracteres de controle (o leitor de URL também os ignora)
  function semBrancos(v) {
    return String(v).replace(/[\u0000- \u007f]/g, "");
  }

  // caminho relativo dentro do projeto: sem esquema, sem começar em / ou \, sem ".."
  function caminhoDoProjeto(v, base) {
    if (!v || v.charAt(0) === "/" || v.charAt(0) === "\\") return null;
    var partes = v.split(/[\/\\]/);
    if (partes[0].indexOf(":") >= 0) return null;
    for (var i = 0; i < partes.length; i++) {
      var parte;
      try {
        parte = decodeURIComponent(partes[i]);
      } catch (e) {
        return null;
      }
      if (parte === ".." || parte === ".") return null;
    }
    var final = new URL(v, base).href;
    return final.indexOf(base) === 0 ? final : null;
  }

  // O valor limpo de href/src, ou null pra tirar. Só image/feImage carregam arquivo; o resto só aponta
  // pra um id do próprio desenho.
  function linkLimpo(valor, carrega, prefixo, base) {
    var v = semBrancos(valor);
    if (v.charAt(0) === "#") return v.length > 1 ? "#" + prefixo + v.slice(1) : null;
    if (!carrega) return null;
    if (DATA_IMAGEM.test(v)) return v;
    return caminhoDoProjeto(v, base);
  }

  // Valor com url(...): só url(#id) do próprio desenho fica, renomeado; null pra tirar.
  function urlLimpa(valor, prefixo) {
    var m = String(valor).trim().match(URL_LOCAL);
    if (!m || /url\(|\\/i.test(m[3])) return null;
    return "url(#" + prefixo + m[2] + ")" + m[3];
  }

  function limparAtributos(el, prefixo, base) {
    var nomeEl = el.localName.toLowerCase();
    Array.prototype.slice.call(el.attributes).forEach(function (at) {
      var nome = at.localName.toLowerCase();
      var limpo = at.value;
      if (at.name.toLowerCase().indexOf("on") === 0 || nome.indexOf("on") === 0) {
        limpo = null;
      } else if (nome === "href" || nome === "src") {
        limpo = linkLimpo(at.value, nomeEl === "image" || nomeEl === "feimage", prefixo, base);
      } else if (nome === "id") {
        limpo = prefixo + at.value;
      } else if (nome === "style") {
        limpo = null; // cor e traço vêm por atributo (fill, stroke…): CSS em linha poderia carregar arquivo
      } else if (/url\(|\\/i.test(semBrancos(at.value))) {
        limpo = urlLimpa(at.value, prefixo);
      }
      if (limpo === null) el.removeAttributeNode(at);
      else if (limpo !== at.value) el.setAttributeNS(at.namespaceURI, at.name, limpo);
    });
  }

  function limparFilhos(el, prefixo, base) {
    Array.prototype.slice.call(el.childNodes).forEach(function (no) {
      if (no.nodeType === 1 && elementoPermitido(no)) {
        limparAtributos(no, prefixo, base);
        limparFilhos(no, prefixo, base);
      } else if (no.nodeType !== 3 && no.nodeType !== 4) {
        el.removeChild(no); // elemento fora da lista, comentário, instrução
      }
    });
  }

  function lerSvg(texto) {
    var doc = new DOMParser().parseFromString(texto, "image/svg+xml");
    var raiz = doc.documentElement;
    if (doc.getElementsByTagName("parsererror").length || !raiz || raiz.localName !== "svg") return null;
    return raiz;
  }

  // O svg do desenho como elemento desta página, só com o que desenha: nada que rode, nada que
  // carregue de fora do projeto, e os ids com um prefixo próprio do desenho (não colidem com os
  // do desenhador nem com os de outro desenho). null (com aviso no console) se não for svg.
  function svgLimpo(texto, base) {
    var raiz = lerSvg(texto);
    if (raiz && raiz.namespaceURI !== SVG_NS) {
      // como no HTML, um <svg> sem xmlns vale como svg
      var comNs = String(texto).replace(/<svg\b/, '<svg xmlns="' + SVG_NS + '"');
      if (/xlink:/.test(comNs) && !/xmlns:xlink/.test(comNs)) {
        comNs = comNs.replace(/<svg\b/, '<svg xmlns:xlink="http://www.w3.org/1999/xlink"');
      }
      raiz = lerSvg(comNs);
    }
    if (!raiz || !elementoPermitido(raiz)) {
      console.warn("CM: o svg de um desenho não é svg válido e ficou de fora");
      return null;
    }
    estado.desenhos += 1;
    var prefixo = "cm-d" + estado.desenhos + "-";
    limparAtributos(raiz, prefixo, base);
    limparFilhos(raiz, prefixo, base);
    return document.importNode(raiz, true);
  }

  function pecaDesenho(p, ctx) {
    var div = novaPeca(p);
    caixa(div, p);
    if (p.svg) {
      var svg = svgLimpo(p.svg, ctx.base);
      if (svg) {
        div.appendChild(svg);
        if (!svg.getAttribute("viewBox") && svg.getAttribute("width") && svg.getAttribute("height")) {
          svg.setAttribute(
            "viewBox",
            "0 0 " + parseFloat(svg.getAttribute("width")) + " " + parseFloat(svg.getAttribute("height"))
          );
        }
        svg.setAttribute("width", "100%");
        svg.setAttribute("height", "100%");
      }
    } else {
      var img = document.createElement("img");
      img.src = ctx.imagens[url(p.arquivo, ctx.base)].url;
      img.alt = "";
      div.appendChild(img);
    }
    girar(div, p.rot);
    return div;
  }

  var DESENHA = {
    texto: pecaTexto,
    tarja: pecaTarja,
    foto: pecaFoto,
    recorte: pecaRecorte,
    forma: pecaForma,
    desenho: pecaDesenho,
    video: pecaVideo,
  };

  // ---------------------------------------------------------------- card

  function fundoComoPeca(f) {
    var p = { tipo: f.tipo, id: "", x: 0, y: 0, l: CARD_L, a: CARD_A, arquivo: f.arquivo, enq: f.enq, trat: f.trat };
    if (f.tipo === "video") {
      p.inicio = f.inicio;
      p.fim = f.fim;
      p.quadro = f.quadro;
    }
    return p;
  }

  // arquivo -> a foto de origem de um recorte: a primeira peça foto do card com esse arquivo
  // (o fundo de foto só se nenhuma peça tiver)
  function origensPorArquivo(card) {
    var mapa = {};
    function guardar(foto) {
      if (!Object.prototype.hasOwnProperty.call(mapa, foto.arquivo)) mapa[foto.arquivo] = foto;
    }
    (card.pecas || []).forEach(function (p) {
      if (p.tipo === "foto") guardar(p);
    });
    if (card.fundo && card.fundo.tipo === "foto") guardar(fundoComoPeca(card.fundo));
    return mapa;
  }

  function desenharCard(card, ctx) {
    ctx.origensDoCard = origensPorArquivo(card);
    var sec = document.createElement("section");
    ctx.defs = document.createElement("div");
    ctx.defs.className = "cm-filtros";
    sec.appendChild(ctx.defs);
    sec.className = "card";
    sec.dataset.id = card.id;
    sec.style.width = CARD_L + "px";
    sec.style.height = CARD_A + "px";
    var f = card.fundo || { tipo: "cor", cor: "fundo_claro" };
    if (f.tipo === "foto" || f.tipo === "video") {
      var fundo = (f.tipo === "video" ? pecaVideo : pecaFoto)(fundoComoPeca(f), ctx);
      fundo.className += " fundo";
      sec.appendChild(fundo);
    } else {
      sec.style.backgroundColor = cor(ctx.marca, f.cor);
    }
    (card.pecas || []).forEach(function (p) {
      var desenha = DESENHA[p.tipo];
      if (!desenha) throw erro("tipo de peça desconhecido: " + p.tipo);
      sec.appendChild(desenha(p, ctx));
    });
    return sec;
  }

  function imagensDoProjeto(projeto, base) {
    var lista = {};
    function por(arquivo) {
      lista[url(arquivo, base)] = arquivo;
    }
    (projeto.cards || []).forEach(function (card) {
      if (card.fundo && card.fundo.tipo === "foto") por(card.fundo.arquivo);
      if (card.fundo && card.fundo.tipo === "video") por(arquivoDoQuadro(card.fundo.arquivo, segundoDoQuadro(card.fundo)));
      (card.pecas || []).forEach(function (p) {
        if (p.tipo === "foto") por(p.arquivo);
        else if (p.tipo === "video") por(arquivoDoQuadro(p.arquivo, segundoDoQuadro(p)));
        else if (p.tipo === "recorte") por(arquivoDoRecorte(p.arquivo));
        else if (p.tipo === "desenho" && !p.svg && p.arquivo) por(p.arquivo);
      });
    });
    return lista;
  }

  function estiloDasFontes(css) {
    var el = document.getElementById("cm-fontes");
    if (!el) {
      el = document.createElement("style");
      el.id = "cm-fontes";
      document.head.appendChild(el);
    }
    if (el.textContent !== css) el.textContent = css;
  }

  function desenhar(projeto, opcoes) {
    opcoes = opcoes || {};
    var base = opcoes.base || document.baseURI;
    var alvo = opcoes.alvo || document.getElementById("cards") || document.body;
    estiloDasFontes(opcoes.cssFontes || "");
    var lista = imagensDoProjeto(projeto, base);
    return Promise.all(
      Object.keys(lista).map(function (u) {
        return carregarImagem(u, lista[u]);
      })
    ).then(function (carregadas) {
      var ctx = { marca: projeto.marca, base: base, imagens: {}, fontes: [], familias: [], esperas: [],
                  aoVivo: !!opcoes.aoVivo };
      carregadas.forEach(function (img) {
        ctx.imagens[img.url] = img;
      });
      var cards = (projeto.cards || []).map(function (card) {
        return desenharCard(card, ctx);
      });
      alvo.textContent = "";
      alvo.classList.toggle("sem-texto", !!opcoes.semTexto);
      cards.forEach(function (sec) {
        alvo.appendChild(sec);
      });
      estado.alvo = alvo;
      porAlvo.set(alvo, { projeto: projeto });
      var unicas = ctx.fontes.filter(function (f, i) {
        return ctx.fontes.indexOf(f) === i;
      });
      return Promise.all(
        ctx.esperas.concat(unicas).map(function (f) {
          if (typeof f !== "string") return f;
          return document.fonts.load(f).catch(function () {
            return [];
          });
        })
      )
        .then(function () {
          return document.fonts.ready;
        })
        .then(function () {
          encaixarCurvas(alvo);
          // só as famílias que os cards usam: a página em volta (a tela) tem as fontes dela, que podem
          // faltar no computador (a de título da tela só existe se estiver instalada) sem estragar o card
          var falhas = [];
          document.fonts.forEach(function (ff) {
            var familia = ff.family.replace(/"/g, "");
            if (ff.status === "error" && ctx.familias.indexOf(familia) >= 0 && falhas.indexOf(familia) < 0) {
              falhas.push(familia);
            }
          });
          if (falhas.length) throw erro("não consegui carregar a fonte " + falhas.join(", "));
        });
    });
  }

  // ---------------------------------------------------------------- medidas

  function retangulosDoTexto(bloco) {
    var rets = [];
    var andar = document.createTreeWalker(bloco, NodeFilter.SHOW_TEXT);
    var range = document.createRange();
    var no;
    while ((no = andar.nextNode())) {
      range.selectNodeContents(no);
      var lista = range.getClientRects();
      for (var i = 0; i < lista.length; i++) {
        if (lista[i].width > 0.5 && lista[i].height > 0) rets.push(lista[i]);
      }
    }
    return rets;
  }

  function contarLinhas(rets, alturaLinha) {
    var centros = rets
      .map(function (r) {
        return (r.top + r.bottom) / 2;
      })
      .sort(function (a, b) {
        return a - b;
      });
    var n = 0;
    var ultimo = -Infinity;
    centros.forEach(function (c) {
      if (c - ultimo > alturaLinha / 2) {
        n += 1;
        ultimo = c;
      }
    });
    return n;
  }

  function arred(v) {
    return Math.round(v * 100) / 100;
  }

  // px de tela por px do card: 1 na prévia e no PNG, menos que 1 com o card escalado por CSS
  function escalaDe(sec, card) {
    var k = sec.getBoundingClientRect().width / CARD_L;
    if (!(k > 0)) throw erro("o card " + card.id + " não está à vista: não dá pra medir");
    return k;
  }

  // Mede sem rotação (em px de tela) e devolve em px do card: a caixa do texto, a da peça inteira
  // (ox, oy, largura, altura) e a caixa reta da peça girada.
  function medirPeca(sec, div, p, k) {
    var antes = div.style.transform;
    div.style.transform = "none"; // mede sem rotação e gira a conta depois
    var origem = sec.getBoundingClientRect();
    var fora = div.getBoundingClientRect();
    var bloco = div.querySelector(".texto");
    var dentro = bloco.getBoundingClientRect();
    var t = p.tipo === "tarja" ? p.texto : p;
    var curvas = emCurva(p) ? div.querySelectorAll("svg.curva text") : null;
    var rets, estoura, linhas, tamCurva = null;
    if (curvas) {
      // a tinta de cada linha do arco; estoura quando a linha é mais comprida que o arco dela (o resto some)
      rets = Array.prototype.map.call(curvas, function (tx) {
        return tx.getBoundingClientRect();
      }).filter(function (r) {
        return r.width > 0.5 && r.height > 0;
      });
      estoura = Array.prototype.some.call(curvas, function (tx) {
        var arco = document.getElementById(tx.firstChild.getAttribute("href").slice(1));
        return tx.getComputedTextLength() > arco.getTotalLength() + 1;
      });
      tamCurva = Math.min.apply(null, Array.prototype.map.call(curvas, function (tx) {
        return Number(tx.dataset.tam || tx.getAttribute("font-size"));
      }));
      linhas = curvas.length;
    } else {
      rets = retangulosDoTexto(bloco);
      estoura = rets.some(function (r) {
        return r.right > dentro.right + k || r.left < dentro.left - k;
      });
      linhas = contarLinhas(rets, t.tam * (t.entrelinha == null ? 1.2 : t.entrelinha) * k);
    }
    var ox = (fora.left - origem.left) / k;
    var oy = (fora.top - origem.top) / k;
    var largura = fora.width / k;
    var altura = fora.height / k;
    var m;
    if (p.tipo === "tarja") {
      m = { x: ox, y: oy, l: largura, a: altura };
    } else if (curvas) {
      if (!rets.length) rets = [fora];
      var cx0 = Math.min.apply(null, rets.map(function (r) { return r.left; }));
      var cx1 = Math.max.apply(null, rets.map(function (r) { return r.right; }));
      var cy0 = Math.min.apply(null, rets.map(function (r) { return r.top; }));
      var cy1 = Math.max.apply(null, rets.map(function (r) { return r.bottom; }));
      m = { x: (cx0 - origem.left) / k, y: (cy0 - origem.top) / k, l: (cx1 - cx0) / k, a: (cy1 - cy0) / k };
    } else {
      var x0 = rets.length ? Math.min.apply(null, rets.map(function (r) { return r.left; })) : dentro.left;
      var x1 = rets.length ? Math.max.apply(null, rets.map(function (r) { return r.right; })) : dentro.left;
      m = { x: (x0 - origem.left) / k, y: (dentro.top - origem.top) / k, l: (x1 - x0) / k, a: dentro.height / k };
    }
    var tinta = curvas ? { x: m.x, y: m.y, l: m.l, a: m.a } : null; // sem rotação
    div.style.transform = antes;
    if (p.rot) m = caixaGirada(m.x, m.y, m.l, m.a, ox + largura / 2, oy + altura / 2, p.rot);
    return {
      x: arred(m.x),
      y: arred(m.y),
      l: arred(m.l),
      a: arred(m.a),
      linhas: linhas,
      estoura: estoura,
      largura: arred(largura),
      altura: arred(altura),
      ox: ox,
      oy: oy,
      tinta: tinta,
      tam: tamCurva,
    };
  }

  // o alvo pedido (ou o do último desenho) e o projeto desenhado nele
  function desenhoDe(alvo) {
    alvo = alvo || estado.alvo;
    var guardado = alvo && porAlvo.get(alvo);
    if (!guardado) throw erro(alvo ? "nada desenhado nesse alvo: chame CM.desenhar antes" : "nada desenhado ainda: chame CM.desenhar antes");
    return { alvo: alvo, projeto: guardado.projeto };
  }

  // chama fazer(card, sec, div, p, escala) pra cada peça desenhada no alvo, na ordem do projeto; escala()
  // dá a escala do card e só é medida quando alguém pede (um card sem texto nem tarja não precisa estar à vista)
  function cadaPeca(alvo, fazer) {
    var d = desenhoDe(alvo);
    (d.projeto.cards || []).forEach(function (card) {
      var pecas = card.pecas || [];
      if (!pecas.length) return;
      var sec = d.alvo.querySelector('section.card[data-id="' + CSS.escape(card.id) + '"]');
      if (!sec) throw erro("o card " + card.id + " não está desenhado aqui: não dá pra medir");
      var k = null;
      function escala() {
        if (k === null) k = escalaDe(sec, card);
        return k;
      }
      pecas.forEach(function (p) {
        fazer(card, sec, sec.querySelector('.peca[data-id="' + CSS.escape(p.id) + '"]'), p, escala);
      });
    });
  }

  function medidas(alvo) {
    var saida = [];
    cadaPeca(alvo, function (card, sec, div, p, escala) {
      if (p.tipo !== "texto" && p.tipo !== "tarja") return;
      var m = medirPeca(sec, div, p, escala());
      var item = {
        card: card.id, peca: p.id, x: m.x, y: m.y, l: m.l, a: m.a,
        linhas: m.linhas, estoura: m.estoura, largura: m.largura, altura: m.altura,
      };
      if (m.tam != null) item.tam = m.tam; // texto em curva: o tamanho que ficou depois de encaixar no arco
      saida.push(item);
    });
    return saida;
  }

  function caixas(alvo) {
    var saida = [];
    cadaPeca(alvo, function (card, sec, div, p, escala) {
      var c;
      if (p.tipo === "texto" && emCurva(p)) {
        // a caixa da peça (a faixa do arco): o centro dela é o centro do giro
        var mc = medirPeca(sec, div, p, escala());
        c = { x: arred(mc.ox), y: arred(mc.oy), l: mc.largura, a: mc.altura };
      } else if (p.tipo === "texto") {
        c = { x: p.x, y: p.y, l: p.l, a: medirPeca(sec, div, p, escala()).altura };
      } else if (p.tipo === "tarja") {
        var m = medirPeca(sec, div, p, escala());
        c = { x: arred(m.ox), y: arred(m.oy), l: m.largura, a: m.altura };
      } else {
        c = { x: p.x, y: p.y, l: p.l || 0, a: p.a || 0 };
      }
      var rot = p.rot || 0;
      var g = caixaGirada(c.x, c.y, c.l, c.a, c.x + c.l / 2, c.y + c.a / 2, rot);
      saida.push({
        card: card.id, peca: p.id, tipo: p.tipo, x: c.x, y: c.y, l: c.l, a: c.a, rot: rot,
        caixa: { x: arred(g.x), y: arred(g.y), l: arred(g.l), a: arred(g.a) },
      });
    });
    return saida;
  }

  window.CM = { desenhar: desenhar, medidas: medidas, caixas: caixas, janela: janela, arquivoDoQuadro: arquivoDoQuadro };
})();
