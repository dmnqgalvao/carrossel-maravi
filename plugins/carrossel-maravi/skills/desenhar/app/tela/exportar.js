/* carrossel maravi: o painel exportar da tela (imagens prontas pra postar, ou o PDF que abre editável no Canva).
 *
 * Antes de exportar, a tela grava o que está pendente e espera o "salvo" (a exportação lê o projeto do disco).
 * Se o último conferir tem erro, pergunta antes: "tem erro no conferir (N). Exportar assim mesmo?". O servidor
 * roda o `cm exportar` (uma exportação por vez); o painel consulta GET /api/tarefa até ela acabar e mostra:
 *   PNG   → "pronto: N imagens em <pasta>" (com vídeo: "N imagens e M vídeos em"; o card com vídeo sai MP4) e
 *           "mostrar na pasta";
 *   Canva → o caminho do PDF, as duas linhas de como importar, as fontes ("o Canva já tem", "suba no Canva
 *           antes de importar"), os avisos, "mostrar na pasta" e, no Mac com o app, "abrir no app do Canva".
 *
 *   Tela.exportar.exportar(formato) -> Promise    o mesmo que clicar no botão ("png" ou "canva")
 *
 * Pros testes: #painel-exportar ganha data-estado = "" | "pergunta" | "rodando" | "pronto" | "erro".
 */
(function () {
  "use strict";

  var CONSULTA_MS = 500;
  var COMO_IMPORTAR = [
    "1. No Canva, clique em Criar design → Importar arquivo e escolha este PDF (ou arraste o PDF pra página " +
      "inicial do Canva).",
    "2. Ele vira um design editável de 1080 × 1350: confira os textos antes de mexer.",
  ];
  var RODANDO = {
    png: "exportando as imagens e os vídeos… (leva alguns segundos; vídeo leva mais)",
    canva: "preparando o PDF pro Canva… (leva alguns segundos, mais com muitas fotos)",
  };

  var ocupado = false;
  var perguntando = null; // o formato que espera a resposta da pergunta

  function el(id) {
    return document.getElementById(id);
  }

  function paragrafo(classe, texto) {
    var p = document.createElement("p");
    p.className = classe;
    p.textContent = texto;
    return p;
  }

  function botao(texto, id, acao) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "painel-botao";
    if (id) b.id = id;
    b.textContent = texto;
    b.addEventListener("click", acao);
    return b;
  }

  function painel() {
    return el("painel-exportar");
  }

  function estado(nome) {
    painel().dataset.estado = nome;
    el("exportar-png").disabled = el("exportar-canva").disabled = nome === "rodando";
  }

  function situacao(texto, classe) {
    var caixa = el("exportar-situacao");
    caixa.textContent = "";
    if (texto) caixa.appendChild(paragrafo(classe || "exportar-frase", texto));
  }

  // ---------------------------------------------------------------- pergunta do conferir

  function errosDoConferir() {
    var r = window.Tela.conferir && window.Tela.conferir.resultado();
    return ((r && r.achados) || []).filter(function (a) {
      return a.nivel === "erro";
    }).length;
  }

  function perguntar(formato, n) {
    perguntando = formato;
    el("exportar-pergunta-frase").textContent = "tem erro no conferir (" + n + "). Exportar assim mesmo?";
    el("exportar-pergunta").hidden = false;
    situacao("");
    el("exportar-resultado").textContent = "";
    estado("pergunta");
  }

  function esconderPergunta() {
    perguntando = null;
    el("exportar-pergunta").hidden = true;
    if (painel().dataset.estado === "pergunta") estado("");
  }

  // ---------------------------------------------------------------- exportar

  function esperarTarefa(id) {
    return new Promise(function (cumpre, falha) {
      (function olhar() {
        window.Tela.api.pedir("GET", "/api/tarefa").then(function (r) {
          var t = r.dados;
          if (r.status === 200 && t && t.id === id && t.estado !== "rodando") return cumpre(t);
          setTimeout(olhar, CONSULTA_MS);
        }, function () {
          falha(new Error("a tela perdeu a conexão: o comando cm servir ainda está rodando?"));
        });
      })();
    });
  }

  function exportar(formato, confirmado) {
    if (ocupado) return Promise.resolve();
    var n = errosDoConferir();
    if (n && !confirmado) {
      perguntar(formato, n);
      return Promise.resolve();
    }
    esconderPergunta();
    ocupado = true;
    estado("rodando");
    el("exportar-resultado").textContent = "";
    situacao("salvando o que você mexeu antes de exportar…");
    return window.Tela.principal
      .gravarAgora()
      .then(function () {
        situacao(RODANDO[formato]);
        return window.Tela.api.pedir("POST", "/api/exportar", { formato: formato });
      })
      .then(function (r) {
        if (r.status !== 202) throw new Error((r.dados && r.dados.msg) || "o servidor recusou (" + r.status + ")");
        return esperarTarefa(r.dados.tarefa);
      })
      .then(function (t) {
        if (t.estado === "erro") throw new Error(t.msg || "a exportação falhou");
        situacao("");
        if (formato === "png") mostrarImagens(t.saida);
        else mostrarCanva(t.saida);
        estado("pronto");
      })
      .catch(function (e) {
        situacao("não exportou: " + String((e && e.message) || e), "exportar-falha");
        estado("erro");
      })
      .then(function () {
        ocupado = false;
      });
  }

  // ---------------------------------------------------------------- resultado

  function botaoMostrar(texto, id, oQue, caminho) {
    return botao(texto, id, function () {
      var b = this;
      window.Tela.api.pedir("POST", "/api/mostrar", { o_que: oQue }).then(function (r) {
        var aberto = r.status === 200 && r.dados && r.dados.aberto;
        var nota = el("exportar-nota");
        nota.textContent = aberto ? "" : "não consegui abrir daqui: o arquivo está em " + caminho;
        nota.hidden = aberto;
        b.blur();
      });
    });
  }

  function caminho(texto) {
    var c = document.createElement("code");
    c.className = "exportar-caminho";
    c.textContent = texto;
    return c;
  }

  function nota() {
    var p = paragrafo("exportar-nota", "");
    p.id = "exportar-nota";
    p.hidden = true;
    return p;
  }

  function mostrarImagens(saida) {
    var caixa = el("exportar-resultado");
    var arquivos = saida.arquivos || [];
    var v = arquivos.filter(function (a) {
      return /\.mp4$/i.test(a);
    }).length;
    var n = arquivos.length - v;
    var partes = [];
    if (n || !v) partes.push(n + (n === 1 ? " imagem" : " imagens"));
    if (v) partes.push(v + (v === 1 ? " vídeo" : " vídeos"));
    caixa.appendChild(paragrafo("exportar-pronto", "pronto: " + partes.join(" e ") + " em " + saida.pasta));
    caixa.appendChild(botaoMostrar("mostrar na pasta", "exportar-mostrar", "exportados", saida.pasta));
    caixa.appendChild(nota());
  }

  function lista(classe, itens) {
    var ul = document.createElement("ul");
    ul.className = classe;
    itens.forEach(function (t) {
      var li = document.createElement("li");
      li.textContent = t;
      ul.appendChild(li);
    });
    return ul;
  }

  function mostrarCanva(saida) {
    var caixa = el("exportar-resultado");
    caixa.appendChild(paragrafo("exportar-pronto", "pronto: o PDF pro Canva está em"));
    caixa.appendChild(caminho(saida.pdf));
    var como = document.createElement("div");
    como.className = "exportar-como";
    COMO_IMPORTAR.forEach(function (linha) {
      como.appendChild(paragrafo("exportar-passo", linha));
    });
    caixa.appendChild(como);
    var fontes = saida.fontes || [];
    var tem = fontes.filter(function (f) {
      return f.o_canva_tem;
    }).map(function (f) {
      return f.familia;
    });
    var falta = fontes.filter(function (f) {
      return !f.o_canva_tem;
    }).map(function (f) {
      return f.familia;
    });
    if (tem.length) caixa.appendChild(paragrafo("exportar-fontes", "o Canva já tem: " + tem.join(", ")));
    if (falta.length) {
      caixa.appendChild(paragrafo("exportar-fontes exportar-falta", "suba no Canva antes de importar: " +
        falta.join(", ")));
    }
    var avisos = saida.avisos || [];
    if (avisos.length) {
      caixa.appendChild(paragrafo("rotulo", "o que conferir no Canva"));
      caixa.appendChild(lista("exportar-avisos", avisos));
    }
    var botoes = document.createElement("div");
    botoes.className = "exportar-botoes";
    botoes.appendChild(botaoMostrar("mostrar na pasta", "exportar-mostrar", "pdf", saida.pdf));
    if (saida.tem_app_do_canva) {
      botoes.appendChild(botaoMostrar("abrir no app do Canva", "exportar-app", "canva", saida.pdf));
    }
    caixa.appendChild(botoes);
    caixa.appendChild(nota());
  }

  // ---------------------------------------------------------------- painel

  function montar() {
    var p = painel();
    p.textContent = "";
    p.dataset.estado = "";

    var imagens = document.createElement("div");
    imagens.className = "campo";
    imagens.appendChild(paragrafo("rotulo", "imagens e vídeos prontos pra postar"));
    imagens.appendChild(botao("imagens e vídeos (PNG/MP4)", "exportar-png", function () {
      exportar("png");
    }));
    p.appendChild(imagens);

    var noCanva = document.createElement("div");
    noCanva.className = "campo";
    noCanva.appendChild(paragrafo("rotulo", "continuar no Canva"));
    noCanva.appendChild(botao("abrir no Canva", "exportar-canva", function () {
      exportar("canva");
    }));
    noCanva.appendChild(paragrafo("exportar-explica", "sai um PDF que o Canva abre como design editável"));
    p.appendChild(noCanva);

    var pergunta = document.createElement("div");
    pergunta.id = "exportar-pergunta";
    pergunta.className = "estilo-pergunta";
    pergunta.hidden = true;
    var frase = paragrafo("estilo-pergunta-frase", "");
    frase.id = "exportar-pergunta-frase";
    pergunta.appendChild(frase);
    var sim = botao("exportar assim mesmo", null, function () {
      var formato = perguntando;
      if (formato) exportar(formato, true);
    });
    sim.dataset.resposta = "sim";
    var nao = botao("voltar", null, esconderPergunta);
    nao.dataset.resposta = "nao";
    pergunta.appendChild(sim);
    pergunta.appendChild(nao);
    p.appendChild(pergunta);

    var sit = document.createElement("div");
    sit.id = "exportar-situacao";
    sit.className = "exportar-situacao";
    sit.setAttribute("role", "status");
    p.appendChild(sit);

    var resultado = document.createElement("div");
    resultado.id = "exportar-resultado";
    resultado.className = "exportar-resultado";
    p.appendChild(resultado);
  }

  function iniciar() {
    montar();
  }

  window.Tela = window.Tela || {};
  window.Tela.exportar = { exportar: exportar };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
