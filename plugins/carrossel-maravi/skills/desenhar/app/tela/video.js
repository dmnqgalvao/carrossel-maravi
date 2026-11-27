/* carrossel maravi: os controles do vídeo na tela (no painel foto, quando a seleção é um vídeo ou o fundo de vídeo).
 *
 *   Tela.video.montar(painel, alvo)   o bloco "vídeo" no fim do painel foto
 *   Tela.video.atualizar(alvo)        os controles com os valores de agora
 *   Tela.video.tocando                o vídeo do palco está tocando (padrão: sim)
 *   Tela.video.elementos()            os <video> do card aberto
 *
 * Tocar/pausar vale pros vídeos do card aberto (e continua valendo depois de cada redesenho). Corte: o início e o
 * fim (segundos) por deslizante; "marcar aqui" usa o tempo em que o vídeo está. Capa: o quadro parado que vai na
 * prévia, no PNG e no Canva (deslizante, ou "usar o quadro de agora"); mexer nele pausa o vídeo no quadro. Som:
 * liga ou desliga o áudio do vídeo no MP4 (na tela ele toca mudo; com o som ligado, o tocar desmuta).
 * A duração vem do servidor (`videos` do /api/projeto, ou da resposta do envio); enquanto ele lê o vídeo ("lendo"),
 * a tela pergunta de novo.
 */
(function () {
  "use strict";

  var LIMITE_INSTAGRAM = 60;
  var LIMITE_ENTRADA = 90;
  var tocando = true;

  function el(id) {
    return document.getElementById(id);
  }

  function P() {
    return window.Tela.principal;
  }

  function S() {
    return P().estado;
  }

  function F() {
    return window.Tela.foto;
  }

  function arred(v, casas) {
    var k = Math.pow(10, casas);
    return Math.round(v * k) / k;
  }

  function numero(v) {
    return String(arred(v, 1)).replace(".", ",");
  }

  // o info do vídeo ({l, a, duracao, som}), ou null; "lendo" (o servidor ainda lê o vídeo) pede de novo daqui a pouco
  var relendo = false;

  function infoDe(alvo) {
    var i = (S().videos || {})[alvo.obj.arquivo];
    if (i === "lendo") {
      reler();
      return null;
    }
    return i && typeof i === "object" ? i : null;
  }

  function reler() {
    if (relendo) return;
    relendo = true;
    window.setTimeout(function () {
      window.Tela.api.ler().then(function (r) {
        relendo = false;
        if (r.status !== 200 || !r.dados) return;
        S().videos = r.dados.videos || {};
        var a = F().alvoSel();
        if (a && a.obj.tipo === "video") atualizar(a);
      }, function () {
        relendo = false;
      });
    }, 700);
  }

  // a duração do vídeo: a do servidor, senão a do <video> do palco, senão a última que se soube dele (o palco
  // recria o <video> a cada desenho, e ele fica sem duração até carregar de novo)
  var duracoes = {};

  function duracaoDe(alvo) {
    var i = infoDe(alvo);
    var v = elementos()[0];
    var d = i && i.duracao ? i.duracao : v && isFinite(v.duration) && v.duration > 0 ? v.duration : null;
    if (d) duracoes[alvo.obj.arquivo] = d;
    return d || duracoes[alvo.obj.arquivo] || null;
  }

  function corte(alvo) {
    var d = duracaoDe(alvo);
    var ini = alvo.obj.inicio || 0;
    var fim = alvo.obj.fim != null ? alvo.obj.fim : d;
    return { inicio: ini, fim: fim, duracao: d };
  }

  // os <video> do card aberto (no palco)
  function elementos() {
    return Array.prototype.slice.call(el("palco-card").querySelectorAll("video.cm-video"));
  }

  function doAlvo(alvo) {
    var raiz = el("palco-card");
    var div = alvo.fundo ? raiz.querySelector(".peca.fundo") : raiz.querySelector('.peca[data-id="' + CSS.escape(alvo.id) + '"]');
    return div ? div.querySelector("video.cm-video") : null;
  }

  function aplicarTocar() {
    elementos().forEach(function (v) {
      if (tocando) {
        var r = v.play();
        if (r && r.catch) r.catch(function () {});
      } else {
        v.pause();
      }
    });
    var b = el("video-tocar");
    if (b) {
      b.textContent = tocando ? "pausar" : "tocar";
      b.setAttribute("aria-pressed", tocando ? "true" : "false");
    }
  }

  function mudar(campos, chave) {
    var alvo = F().alvoSel();
    if (!alvo) return;
    P().mudou(F().opDe(alvo, campos), chave ? alvo.card.id + "/" + alvo.id + "/" + chave : undefined);
  }

  function linhaDeslizante(id, rotulo, aoMudar) {
    var linha = document.createElement("div");
    linha.className = "linha-ajuste";
    var nome = document.createElement("label");
    nome.className = "ajuste-nome";
    nome.htmlFor = id;
    nome.textContent = rotulo;
    var faixa = document.createElement("input");
    faixa.type = "range";
    faixa.id = id;
    faixa.min = 0;
    faixa.step = 0.1;
    var n = document.createElement("output");
    n.className = "ajuste-numero";
    n.id = id + "-n";
    faixa.addEventListener("input", function () {
      n.textContent = numero(Number(faixa.value)) + " s";
    });
    faixa.addEventListener("change", function () {
      aoMudar(arred(Number(faixa.value), 2));
    });
    linha.appendChild(nome);
    linha.appendChild(faixa);
    linha.appendChild(n);
    return linha;
  }

  function mostrarQuadro(s) {
    tocando = false;
    aplicarTocar();
    elementos().forEach(function (v) {
      try {
        v.currentTime = s;
      } catch (e) {
        // ainda sem metadados: o quadro parado já mostra
      }
    });
  }

  function montar(painel, alvo) {
    var caixa = document.createElement("div");
    caixa.id = "painel-video";

    var info = document.createElement("p");
    info.className = "video-info";
    info.id = "video-info";
    caixa.appendChild(info);

    var botoes = document.createElement("div");
    botoes.className = "botoes";
    var tocar = F().botao("pausar", {}, function () {
      tocando = !tocando;
      var a = F().alvoSel();
      elementos().forEach(function (v) {
        v.muted = !(tocando && a && a.obj.som);
      });
      aplicarTocar();
    });
    tocar.id = "video-tocar";
    var som = F().botao("som do vídeo", {}, function () {
      var a = F().alvoSel();
      if (a) mudar({ som: !a.obj.som });
    });
    som.id = "video-som";
    som.title = "liga ou desliga o áudio do vídeo no MP4 exportado";
    botoes.appendChild(tocar);
    botoes.appendChild(som);
    caixa.appendChild(botoes);

    var cortes = document.createElement("div");
    cortes.appendChild(linhaDeslizante("video-inicio", "início", function (v) {
      var c = corte(F().alvoSel());
      if (c.fim != null && v >= c.fim) v = Math.max(0, arred(c.fim - 0.1, 2));
      mudar({ inicio: v }, "corte");
    }));
    cortes.appendChild(linhaDeslizante("video-fim", "fim", function (v) {
      var c = corte(F().alvoSel());
      if (v <= c.inicio) v = arred(c.inicio + 0.1, 2);
      mudar({ fim: c.duracao != null && v >= c.duracao ? null : v }, "corte");
    }));
    var marcas = document.createElement("div");
    marcas.className = "botoes";
    var mi = F().botao("marcar início aqui", {}, function () {
      var a = F().alvoSel();
      var v = a && doAlvo(a);
      if (v) mudar({ inicio: arred(v.currentTime, 2) }, "corte");
    });
    mi.id = "video-marcar-inicio";
    var mf = F().botao("marcar fim aqui", {}, function () {
      var a = F().alvoSel();
      var v = a && doAlvo(a);
      if (v && v.currentTime > (a.obj.inicio || 0)) mudar({ fim: arred(v.currentTime, 2) }, "corte");
    });
    mf.id = "video-marcar-fim";
    marcas.appendChild(mi);
    marcas.appendChild(mf);
    cortes.appendChild(marcas);
    caixa.appendChild(F().campo("cortar", cortes));

    var capa = document.createElement("div");
    capa.appendChild(linhaDeslizante("video-quadro", "quadro", function (v) {
      mudar({ quadro: v }, "quadro");
      mostrarQuadro(v);
    }));
    var agora = F().botao("usar o quadro de agora", {}, function () {
      var a = F().alvoSel();
      var v = a && doAlvo(a);
      if (!v) return;
      var s = arred(v.currentTime, 2);
      mudar({ quadro: s });
      mostrarQuadro(s);
    });
    agora.id = "video-quadro-agora";
    var linhaAgora = document.createElement("div");
    linhaAgora.className = "botoes";
    linhaAgora.appendChild(agora);
    capa.appendChild(linhaAgora);
    caixa.appendChild(F().campo("capa (o quadro parado da prévia, do PNG e do Canva)", capa));

    painel.insertBefore(F().campo("vídeo", caixa), painel.firstChild);
  }

  function atualizar(alvo) {
    if (!el("painel-video")) return;
    var c = corte(alvo);
    var d = c.duracao;
    var info = infoDe(alvo);
    var partes = [];
    if (d != null) partes.push("vídeo de " + numero(d) + " s");
    if (c.fim != null) partes.push("cortado: " + numero(c.fim - c.inicio) + " s");
    partes.push(info && info.som === false ? "o arquivo não tem som" : alvo.obj.som ? "com som" : "sem som");
    partes.push("o card sai como MP4");
    var aviso = c.fim != null && c.fim - c.inicio > LIMITE_INSTAGRAM;
    if (aviso) partes.push("passa de 60 s: o Instagram corta");
    if (S().temFfmpeg === false) partes.push("falta o ffmpeg pra exportar: rode o instalador");
    var p = el("video-info");
    p.textContent = partes.join(" · ");
    p.classList.toggle("video-aviso", aviso || S().temFfmpeg === false);
    // sem a duração ainda, o deslizante vai até o limite de entrada (90 s): nunca corta o que a pessoa escolheu
    var max = d != null ? arred(d, 2) : Math.max(c.inicio, alvo.obj.quadro || 0, c.fim || 0, LIMITE_ENTRADA);
    [["video-inicio", c.inicio], ["video-fim", c.fim != null ? c.fim : max], ["video-quadro",
      alvo.obj.quadro != null ? alvo.obj.quadro : c.inicio]].forEach(function (x) {
      var faixa = el(x[0]);
      faixa.max = max;
      if (document.activeElement === faixa) return;
      faixa.value = x[1];
      el(x[0] + "-n").textContent = numero(x[1]) + " s";
    });
    var som = el("video-som");
    som.setAttribute("aria-pressed", alvo.obj.som ? "true" : "false");
    som.textContent = alvo.obj.som ? "som ligado" : "som desligado";
    som.disabled = !!info && info.som === false;
    aplicarTocar();
  }

  // cada redesenho cria vídeos novos: eles seguem tocando (ou parados) como a pessoa deixou
  function desenhou() {
    aplicarTocar();
  }

  function iniciar() {
    document.addEventListener("tela:desenhou", desenhou);
  }

  window.Tela = window.Tela || {};
  window.Tela.video = { montar: montar, atualizar: atualizar, elementos: elementos };
  Object.defineProperty(window.Tela.video, "tocando", {
    get: function () {
      return tocando;
    },
  });

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
