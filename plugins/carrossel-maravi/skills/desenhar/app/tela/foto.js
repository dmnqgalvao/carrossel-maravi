/* carrossel maravi: foto na tela (ajustes, enquadrar e trocar arrastando o arquivo).
 *
 * Funções puras:
 *   Tela.foto.enqArrastado(largImg, altImg, caixa, enq, dx, dy) -> enq
 *     arrastar dx, dy px do card leva a foto junto (a janela anda pro outro lado); x e y ficam presos onde a
 *     janela não sai da foto, e o eixo em que a foto não tem sobra não muda
 *   Tela.foto.semAjustes(trat) -> trat
 *     os cinco ajustes de cor, o escurecer e o degradê (com o lado) no padrão; cor da película e desfoque ficam
 *
 * Painel foto (quando a seleção é uma peça foto ou o fundo de foto): deslizantes de saturação, contraste,
 * brilho, realces, sombras, escurecer e degradê (com o lado), cada um com o número ao lado. Enquanto o
 * deslizante anda, o card se redesenha a cada quadro sem gravar; ao soltar (change) vira um passo, e passos
 * seguidos na mesma foto juntam no desfazer (chave "<card>/<peca>/trat"). "Voltar ao original" tira os ajustes
 * (o enquadramento fica). Enquadrar: com o botão ligado, arrastar dentro da foto muda o `enq` em vez de mover
 * a peça; zoom de 1 a 3; "centralizar" volta o `enq` ao padrão. O recorte da mesma foto (mesmo arquivo, mesma
 * caixa) anda junto no `enq`.
 * Trocar: soltar um arquivo de imagem em cima de uma foto do card (ou do fundo de foto), na área do painel, ou
 * "escolher arquivo". Sobe pela rota /api/fotos e grava num lote: o arquivo novo na foto e, se o card tem
 * recorte da foto antiga, o recorte da nova (o servidor recorta); sem pessoa na nova, o recorte sai.
 * Vídeo vale como foto aqui (ajustes, enquadrar, trocar; os controles dele vêm do video.js): soltar um vídeo numa
 * foto a transforma em vídeo, e uma foto num vídeo o transforma em foto (o recorte não acompanha vídeo).
 */
(function () {
  "use strict";

  var CARD_L = 1080;
  var CARD_A = 1350;
  var AJUSTES = [
    ["saturacao", "saturação", 0, 2, 1],
    ["contraste", "contraste", 0, 2, 1],
    ["brilho", "brilho", 0, 2, 1],
    ["realces", "realces", -1, 1, 0],
    ["sombras", "sombras", -1, 1, 0],
    ["escurecer", "escurecer", 0, 1, 0],
    ["degrade", "degradê", 0, 1, 0],
  ];
  var LADOS = [["baixo", "de baixo"], ["cima", "de cima"], ["esq", "da esquerda"], ["dir", "da direita"]];
  var ZOOM_MAX = 3;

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

  function prender(v, menor, maior) {
    return Math.min(Math.max(v, menor), maior);
  }

  function arred(v, casas) {
    var k = Math.pow(10, casas);
    return Math.round(v * k) / k;
  }

  // ---------------------------------------------------------------- funções puras

  function enqCompleto(enq) {
    enq = enq || {};
    return { x: enq.x == null ? 0.5 : enq.x, y: enq.y == null ? 0.5 : enq.y, zoom: enq.zoom == null ? 1 : enq.zoom };
  }

  function enqArrastado(largImg, altImg, caixa, enq, dx, dy) {
    var e = enqCompleto(enq);
    var j = window.CM.janela(largImg, altImg, caixa.l, caixa.a, e);
    var k = caixa.l / j.sl; // px do card por px da imagem
    var r = { x: e.x, y: e.y, zoom: e.zoom };
    // só muda o eixo em que a janela andou de verdade (sem sobra, ou já no limite, o valor guardado fica)
    var sx = prender(j.sx - dx / k, 0, Math.max(largImg - j.sl, 0));
    var sy = prender(j.sy - dy / k, 0, Math.max(altImg - j.sa, 0));
    if (Math.abs(sx - j.sx) > 1e-6) r.x = arred((sx + j.sl / 2) / largImg, 4);
    if (Math.abs(sy - j.sy) > 1e-6) r.y = arred((sy + j.sa / 2) / altImg, 4);
    return r;
  }

  function semAjustes(trat) {
    var t = copia(trat || {});
    AJUSTES.forEach(function (a) {
      t[a[0]] = a[4];
    });
    t.degrade_de = "baixo";
    return t;
  }

  // ---------------------------------------------------------------- a foto selecionada

  // {card, id, fundo, obj (a peça ou o fundo), caixa} da seleção, se ela é uma foto
  function alvoDe(cardId, id) {
    if (!S().atual || !cardId || !id) return null;
    var card = E().acharCard(S().atual, cardId);
    if (!card) return null;
    if (id === "fundo") {
      var f = card.fundo;
      if (!f || (f.tipo !== "foto" && f.tipo !== "video")) return null;
      return { card: card, id: "fundo", fundo: true, obj: f, caixa: { x: 0, y: 0, l: CARD_L, a: CARD_A } };
    }
    var p = E().acharPeca(S().atual, cardId, id);
    if (!p || (p.tipo !== "foto" && p.tipo !== "video")) return null;
    return { card: card, id: id, fundo: false, obj: p, caixa: { x: p.x, y: p.y, l: p.l, a: p.a } };
  }

  function alvoSel() {
    return alvoDe(window.Tela.palco.card, window.Tela.palco.selecao);
  }

  // a operação que troca campos da foto (no fundo, o `fundo` inteiro)
  function opDe(alvo, campos) {
    if (alvo.fundo) return { op: "card", card: alvo.card.id, campos: { fundo: Object.assign(copia(alvo.obj), campos) } };
    return { op: "peca", card: alvo.card.id, peca: alvo.id, campos: campos };
  }

  // os recortes que acompanham a foto no enquadramento: o mesmo arquivo e a mesma caixa
  function recortesJuntos(alvo) {
    var c = alvo.caixa;
    return (alvo.card.pecas || []).filter(function (q) {
      return q.tipo === "recorte" && q.arquivo === alvo.obj.arquivo && q.x === c.x && q.y === c.y && q.l === c.l && q.a === c.a;
    });
  }

  function opEnq(alvo, enq) {
    var ops = [opDe(alvo, { enq: enq })].concat(recortesJuntos(alvo).map(function (q) {
      return { op: "peca", card: alvo.card.id, peca: q.id, campos: { enq: copia(enq) } };
    }));
    return ops.length > 1 ? { op: "lote", ops: ops } : ops[0];
  }

  function chaveDe(alvo, campo) {
    return alvo.card.id + "/" + alvo.id + "/" + campo;
  }

  function divDaFoto(alvo) {
    var raiz = el("palco-card");
    if (alvo.fundo) return raiz.querySelector(".peca.fundo");
    return raiz.querySelector('.peca[data-id="' + CSS.escape(alvo.id) + '"]');
  }

  // ---------------------------------------------------------------- prévia a cada quadro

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

  function mostrar(op) {
    S().gesto = true;
    previa.op = op;
    if (!previa.quadro) pedirQuadro();
  }

  // o gesto acabou: a prévia que faltava não vale mais (o desenho do passo gravado vem depois)
  function gravar(op, chave) {
    previa.op = null;
    S().gesto = false;
    P().mudou(op, chave);
  }

  // ---------------------------------------------------------------- enquadrar arrastando

  var enquadrando = false;
  var arraste = null;

  function noAlvo(alvo, cx, cy) {
    if (alvo.fundo) {
      var r = el("palco-card").getBoundingClientRect();
      return cx >= r.left && cx <= r.right && cy >= r.top && cy <= r.bottom;
    }
    var div = divDaFoto(alvo);
    return !!div && document.elementsFromPoint(cx, cy).some(function (x) {
      return div === x || div.contains(x);
    });
  }

  function imagensDa(div) {
    return Array.prototype.filter.call(div ? div.children : [], function (x) {
      return x.tagName === "IMG" || x.tagName === "VIDEO";
    });
  }

  function aoApertar(e) {
    if (!enquadrando || e.button !== 0) return;
    var alvo = alvoSel();
    if (!alvo || !noAlvo(alvo, e.clientX, e.clientY)) return;
    var imgs = imagensDa(divDaFoto(alvo));
    if (!imgs.length || !imgs[0].naturalWidth) return;
    // o palco não fica sabendo: arrastar aqui é enquadrar, não mover a peça
    e.stopPropagation();
    e.preventDefault();
    arraste = { alvo: alvo, enq: enqCompleto(alvo.obj.enq), x0: e.clientX, y0: e.clientY, k: window.Tela.palco.escala,
                imgs: imgs, l: imgs[0].naturalWidth, a: imgs[0].naturalHeight, andou: false, atual: null };
  }

  function aoMover(e) {
    var g = arraste;
    if (!g) return;
    var dx = (e.clientX - g.x0) / g.k;
    var dy = (e.clientY - g.y0) / g.k;
    if (!g.andou && Math.abs(dx) + Math.abs(dy) < 1) return;
    g.andou = true;
    S().gesto = true;
    g.atual = enqArrastado(g.l, g.a, g.alvo.caixa, g.enq, dx, dy);
    var j = window.CM.janela(g.l, g.a, g.alvo.caixa.l, g.alvo.caixa.a, g.atual);
    var k = g.alvo.caixa.l / j.sl;
    g.imgs.forEach(function (img) {
      img.style.left = -j.sx * k + "px";
      img.style.top = -j.sy * k + "px";
      img.style.width = g.l * k + "px";
      img.style.height = g.a * k + "px";
    });
  }

  function aoSoltar() {
    var g = arraste;
    arraste = null;
    if (!g || !g.andou || !g.atual) return;
    S().gesto = false;
    P().mudou(opEnq(g.alvo, g.atual));
    P().gravarAgora();
  }

  function ligarEnquadrar(sim) {
    enquadrando = !!sim;
    el("palco-moldura").classList.toggle("enquadrando", enquadrando);
    var b = el("foto-enquadrar");
    if (b) b.setAttribute("aria-pressed", enquadrando ? "true" : "false");
  }

  // ---------------------------------------------------------------- trocar a foto

  function situacao(texto) {
    var s = el("foto-situacao");
    if (s) {
      s.textContent = texto || "";
      s.hidden = !texto;
    }
  }

  function trocar(arquivo, cardId, id) {
    var alvo = alvoDe(cardId, id);
    if (!alvo) {
      P().mostrarAviso("solte a foto em cima de uma foto do card", true);
      return Promise.resolve(false);
    }
    if (!arquivo || (arquivo.type && !/^(image|video)\//.test(arquivo.type))) {
      P().mostrarAviso("isso não é uma foto nem um vídeo: use JPG, PNG, WEBP, HEIC, MP4, MOV ou WEBM", true);
      return Promise.resolve(false);
    }
    var antigo = alvo.obj.arquivo;
    situacao(/^video\//.test(arquivo.type || "") ? "subindo o vídeo…" : "subindo a foto…");
    return window.Tela.api
      .enviarFoto(arquivo, arquivo.name || "foto")
      .then(function (r) {
        if (r.status !== 200 || !r.dados || !r.dados.arquivo) {
          throw new Error((r.dados && r.dados.msg) || "não consegui subir a foto (" + r.status + ")");
        }
        var novo = r.dados.arquivo;
        var temRecorte = (alvo.card.pecas || []).some(function (q) {
          return q.tipo === "recorte" && q.arquivo === antigo;
        });
        if (r.dados.video) {
          S().videos = S().videos || {};
          S().videos[novo] = r.dados.info || null;
          return { novo: novo, video: true, recorte: temRecorte ? false : null, semRecorte: true };
        }
        if (!temRecorte) return { novo: novo, recorte: null };
        situacao("procurando a pessoa na foto nova…");
        return window.Tela.api.recortar(novo).then(function (rr) {
          var ok = rr.status === 200 && rr.dados;
          return { novo: novo, recorte: ok ? !!rr.dados.tem_pessoa : false, falha: ok ? "" : (rr.dados && rr.dados.msg) || "" };
        });
      })
      .then(function (res) {
        situacao("");
        trocou(cardId, id, antigo, res);
        return true;
      })
      .catch(function (e) {
        situacao("");
        P().mostrarAviso(String((e && e.message) || e), true);
        return false;
      });
  }

  // grava a troca num passo só, contra o projeto de agora (pode ter mudado enquanto a foto subia)
  function trocou(cardId, id, antigo, res) {
    var alvo = alvoDe(cardId, id);
    if (!alvo) return;
    var campos = { arquivo: res.novo };
    if (res.video && alvo.obj.tipo !== "video") campos.tipo = "video";
    if (!res.video && alvo.obj.tipo === "video") {
      campos.tipo = "foto";
      ["inicio", "fim", "quadro", "som"].forEach(function (k) {
        campos[k] = undefined;
      });
    }
    if (res.video && alvo.obj.tipo === "video") {
      // vídeo novo: o corte e o quadro do antigo não valem mais
      ["inicio", "fim", "quadro"].forEach(function (k) {
        campos[k] = undefined;
      });
    }
    var ops = [opDe(alvo, campos)];
    var recortes = (alvo.card.pecas || []).filter(function (q) {
      return q.tipo === "recorte" && q.arquivo === antigo;
    });
    recortes.forEach(function (q) {
      if (res.recorte) ops.push({ op: "peca", card: cardId, peca: q.id, campos: { arquivo: res.novo } });
      else ops.push({ op: "peca-", card: cardId, peca: q.id });
    });
    P().mudou(ops.length > 1 ? { op: "lote", ops: ops } : ops[0]);
    P().gravarAgora();
    if (recortes.length && !res.recorte) {
      P().mostrarAviso(res.semRecorte
        ? "vídeo não tem recorte da pessoa: tirei o recorte do card"
        : res.falha
        ? "não consegui recortar a pessoa da foto nova (" + res.falha + "): tirei o recorte do card"
        : "a foto nova não tem pessoa: tirei o recorte do card", true);
    }
  }

  // a foto do card no ponto da tela (a de cima entre as que estão ali), ou o fundo de foto
  function fotoNoPonto(cx, cy) {
    var raiz = el("palco-card");
    var cardId = window.Tela.palco.card;
    var lista = document.elementsFromPoint(cx, cy);
    for (var i = 0; i < lista.length; i++) {
      if (!raiz.contains(lista[i])) continue;
      var div = lista[i].closest(".peca");
      if (!div || div.classList.contains("fundo") || !div.dataset.id) continue;
      if (alvoDe(cardId, div.dataset.id)) return div.dataset.id;
    }
    return alvoDe(cardId, "fundo") ? "fundo" : null;
  }

  function temArquivo(e) {
    var tipos = (e.dataTransfer && e.dataTransfer.types) || [];
    return Array.prototype.indexOf.call(tipos, "Files") >= 0;
  }

  function soltouNoCard(e) {
    if (!temArquivo(e)) return;
    e.preventDefault();
    e.stopPropagation();
    var id = fotoNoPonto(e.clientX, e.clientY);
    if (id) window.Tela.palco.selecionar(id);
    trocar(e.dataTransfer.files[0], window.Tela.palco.card, id);
  }

  function soltouNoPainel(e) {
    if (!temArquivo(e)) return;
    e.preventDefault();
    e.stopPropagation();
    el("foto-soltar").classList.remove("por-cima");
    trocar(e.dataTransfer.files[0], window.Tela.palco.card, window.Tela.palco.selecao);
  }

  // ---------------------------------------------------------------- painel

  function botao(texto, dados, acao) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "painel-botao";
    b.textContent = texto;
    Object.keys(dados || {}).forEach(function (k) {
      b.dataset[k] = dados[k];
    });
    b.addEventListener("click", acao);
    return b;
  }

  function campo(rotulo, filho) {
    var c = document.createElement("div");
    c.className = "campo";
    var r = document.createElement("p");
    r.className = "rotulo";
    r.textContent = rotulo;
    c.appendChild(r);
    if (filho) c.appendChild(filho);
    return c;
  }

  function numero(v) {
    return String(arred(v, 2)).replace(".", ",");
  }

  // uma linha de deslizante: o número ao lado, prévia ao mexer e um passo ao soltar
  function deslizante(id, rotulo, menor, maior, passo, opDoValor, chave) {
    var linha = document.createElement("div");
    linha.className = "linha-ajuste";
    var nome = document.createElement("label");
    nome.className = "ajuste-nome";
    nome.htmlFor = id;
    nome.textContent = rotulo;
    var faixa = document.createElement("input");
    faixa.type = "range";
    faixa.id = id;
    faixa.min = menor;
    faixa.max = maior;
    faixa.step = passo;
    var n = document.createElement("output");
    n.className = "ajuste-numero";
    n.id = id + "-n";
    n.htmlFor = id;
    faixa.addEventListener("input", function () {
      n.textContent = numero(Number(faixa.value));
      var op = opDoValor(Number(faixa.value));
      if (op) mostrar(op);
    });
    faixa.addEventListener("change", function () {
      var op = opDoValor(Number(faixa.value));
      if (op) gravar(op, chave());
      else S().gesto = false;
    });
    linha.appendChild(nome);
    linha.appendChild(faixa);
    linha.appendChild(n);
    return linha;
  }

  function opDeTrat(campo_, valor) {
    var alvo = alvoSel();
    if (!alvo) return null;
    var trat = copia(alvo.obj.trat || {});
    trat[campo_] = arred(valor, 2);
    return opDe(alvo, { trat: trat });
  }

  function chaveSel(campo_) {
    return function () {
      var alvo = alvoSel();
      return alvo ? chaveDe(alvo, campo_) : null;
    };
  }

  var montado = null;

  function montar(alvo) {
    var painel = el("painel-foto");
    painel.textContent = "";
    if (!alvo) {
      var v = document.createElement("p");
      v.className = "painel-vazio";
      v.textContent = "clique numa foto ou num vídeo do card (ou no fundo, se ele for foto ou vídeo)";
      painel.appendChild(v);
      return;
    }
    var ajustes = document.createElement("div");
    AJUSTES.forEach(function (a) {
      ajustes.appendChild(deslizante("foto-" + a[0], a[1], a[2], a[3], 0.01, function (v) {
        return opDeTrat(a[0], v);
      }, chaveSel("trat")));
    });
    painel.appendChild(campo("ajustes", ajustes));

    var lados = document.createElement("div");
    lados.className = "botoes";
    lados.id = "foto-lado";
    LADOS.forEach(function (l) {
      lados.appendChild(botao(l[1], { lado: l[0] }, function () {
        var alvo_ = alvoSel();
        if (!alvo_) return;
        var trat = copia(alvo_.obj.trat || {});
        trat.degrade_de = l[0];
        P().mudou(opDe(alvo_, { trat: trat }));
      }));
    });
    painel.appendChild(campo("degradê", lados));

    var original = botao("voltar ao original", { acao: "original" }, function () {
      var alvo_ = alvoSel();
      if (alvo_) P().mudou(opDe(alvo_, { trat: semAjustes(alvo_.obj.trat) }));
    });
    original.id = "foto-original";
    var linhaOriginal = document.createElement("div");
    linhaOriginal.className = "botoes";
    linhaOriginal.appendChild(original);
    painel.appendChild(linhaOriginal);

    var enq = document.createElement("div");
    var botoes = document.createElement("div");
    botoes.className = "botoes";
    var liga = botao("enquadrar arrastando", {}, function () {
      ligarEnquadrar(!enquadrando);
    });
    liga.id = "foto-enquadrar";
    liga.title = "com isto ligado, arrastar dentro da foto muda o que aparece dela";
    var centro = botao("centralizar", {}, function () {
      var alvo_ = alvoSel();
      if (alvo_) P().mudou(opEnq(alvo_, { x: 0.5, y: 0.5, zoom: 1 }));
    });
    centro.id = "foto-centralizar";
    botoes.appendChild(liga);
    botoes.appendChild(centro);
    enq.appendChild(botoes);
    enq.appendChild(deslizante("foto-zoom", "zoom", 1, ZOOM_MAX, 0.01, function (v) {
      var alvo_ = alvoSel();
      if (!alvo_) return null;
      var e = enqCompleto(alvo_.obj.enq);
      e.zoom = arred(v, 2);
      return opEnq(alvo_, e);
    }, chaveSel("zoom")));
    painel.appendChild(campo("enquadrar", enq));

    var zona = document.createElement("div");
    zona.className = "foto-soltar";
    zona.id = "foto-soltar";
    var dica = document.createElement("p");
    dica.textContent = "solte outra foto (ou um vídeo) aqui, ou em cima da foto no card";
    var entrada = document.createElement("input");
    entrada.type = "file";
    entrada.accept = "image/*,video/mp4,video/quicktime,video/webm,.mp4,.mov,.m4v,.webm";
    entrada.id = "foto-arquivo";
    entrada.hidden = true;
    entrada.addEventListener("change", function () {
      var f = entrada.files && entrada.files[0];
      entrada.value = "";
      if (f) trocar(f, window.Tela.palco.card, window.Tela.palco.selecao);
    });
    var escolher = botao("escolher arquivo", {}, function () {
      entrada.click();
    });
    escolher.id = "foto-escolher";
    var estado = document.createElement("p");
    estado.className = "foto-situacao";
    estado.id = "foto-situacao";
    estado.hidden = true;
    zona.appendChild(dica);
    zona.appendChild(escolher);
    zona.appendChild(entrada);
    zona.appendChild(estado);
    zona.addEventListener("dragover", function (e) {
      if (!temArquivo(e)) return;
      e.preventDefault();
      zona.classList.add("por-cima");
    });
    zona.addEventListener("dragleave", function () {
      zona.classList.remove("por-cima");
    });
    zona.addEventListener("drop", soltouNoPainel);
    painel.appendChild(campo(alvo.obj.tipo === "video" ? "trocar o vídeo" : "trocar a foto", zona));
    if (alvo.obj.tipo === "video" && window.Tela.video) window.Tela.video.montar(painel, alvo);
  }

  function atualizar() {
    var alvo = alvoSel();
    var chave = alvo ? alvo.card.id + "/" + alvo.id + "/" + alvo.obj.tipo : null;
    if (chave !== montado) {
      montado = chave;
      montar(alvo);
    }
    if (!alvo) return;
    var trat = alvo.obj.trat || {};
    AJUSTES.forEach(function (a) {
      var faixa = el("foto-" + a[0]);
      if (document.activeElement === faixa) return; // a pessoa está mexendo nele
      var v = trat[a[0]] == null ? a[4] : trat[a[0]];
      faixa.value = v;
      el("foto-" + a[0] + "-n").textContent = numero(v);
    });
    Array.prototype.forEach.call(el("foto-lado").querySelectorAll("[data-lado]"), function (b) {
      b.setAttribute("aria-pressed", b.dataset.lado === (trat.degrade_de || "baixo") ? "true" : "false");
    });
    var zoom = el("foto-zoom");
    var z = enqCompleto(alvo.obj.enq).zoom;
    if (document.activeElement !== zoom) {
      zoom.value = z;
      el("foto-zoom-n").textContent = numero(z);
    }
    el("foto-enquadrar").setAttribute("aria-pressed", enquadrando ? "true" : "false");
    if (alvo.obj.tipo === "video" && window.Tela.video) window.Tela.video.atualizar(alvo);
  }

  // ---------------------------------------------------------------- ligações

  function iniciar() {
    var moldura = el("palco-moldura");
    moldura.addEventListener("pointerdown", aoApertar, true);
    document.addEventListener("pointermove", aoMover);
    document.addEventListener("pointerup", aoSoltar);
    document.addEventListener("pointercancel", function () {
      if (arraste && arraste.andou) S().gesto = false;
      arraste = null;
      P().redesenharAberto();
    });
    moldura.addEventListener("dragover", function (e) {
      if (!temArquivo(e)) return;
      e.preventDefault();
      e.dataTransfer.dropEffect = "copy";
    });
    moldura.addEventListener("drop", soltouNoCard);
    // um arquivo solto em qualquer outro lugar não pode tirar a pessoa da tela (o navegador abriria o arquivo)
    document.addEventListener("dragover", function (e) {
      if (temArquivo(e)) e.preventDefault();
    });
    document.addEventListener("drop", function (e) {
      if (temArquivo(e)) e.preventDefault();
    });
    document.addEventListener("tela:selecao", function () {
      if (alvoSel()) P().aba("foto");
      else if (enquadrando) ligarEnquadrar(false);
      atualizar();
    });
    document.addEventListener("tela:desenhou", atualizar);
  }

  window.Tela = window.Tela || {};
  window.Tela.foto = {
    alvoSel: alvoSel,
    opDe: opDe,
    botao: botao,
    campo: campo,
    enqArrastado: enqArrastado,
    semAjustes: semAjustes,
    trocar: trocar,
    enquadrar: ligarEnquadrar,
  };
  Object.defineProperty(window.Tela.foto, "enquadrando", {
    get: function () {
      return enquadrando;
    },
  });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
