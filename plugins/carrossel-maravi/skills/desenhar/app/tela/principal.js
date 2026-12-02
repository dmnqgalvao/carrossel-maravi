/* carrossel maravi: a tela de ajuste (o que liga tudo).
 *
 * Lê o projeto do servidor, desenha a tira de miniaturas (Tela.tira) e o card aberto com o mesmo card.js da
 * prévia e do PNG, guarda o que a pessoa faz como operações (Tela.estado) e grava só os cards, sempre dizendo em que
 * versão do arquivo se baseou. Se o arquivo mudou por fora (o Claude rodou um `cm`): sem nada pendente,
 * relê e redesenha; com algo pendente, o servidor recusa a gravação (409) e a tela reaplica só o que não
 * bate de frente com a mudança do Claude.
 *
 *   Tela.principal.iniciar()            chamado sozinho ao carregar a página
 *   Tela.principal.mudou(op, chave)     um gesto: aplica, redesenha e grava 400 ms depois do último
 *   Tela.principal.gravarAgora() -> Promise   grava já (ao soltar um arraste, antes de exportar); a promessa
 *                                       cumpre quando não sobra nada por gravar, e falha com a frase se não salvou
 *   Tela.principal.desfazer() / refazer()
 *   Tela.principal.mudouMedindo(op, chave) -> Promise   o mesmo, mas antes mede a altura dos textos e tarjas
 *                                       que a operação mexe e junta o `a` medido nela (como o `cm medir` gravaria)
 *   Tela.principal.abrir(id)            abre o card no palco
 *   Tela.principal.redesenharAberto()   desenha de novo só o card aberto (um gesto cancelado no meio)
 *   Tela.principal.previa(op)           desenha o card aberto como ficaria com `op`, sem guardar (deslizante)
 *   Tela.principal.aba(nome)            mostra a aba do painel da direita (texto, foto, estilo, conferir, exportar)
 *   Tela.principal.segurar(bool)        SÓ PARA TESTE: com true a fila não grava (pra simular duas mãos
 *                                       ao mesmo tempo); com false grava o que ficou
 *
 * A cada consulta da vigia (GET /api/versao, uma por segundo) sai o evento `tela:versao` no document, com a
 * resposta em `detail` (é por ele que o painel conferir sabe que há resultado novo).
 *
 * Pros testes: document.documentElement.dataset ganha pronto="1" depois do primeiro desenho, versao (a
 * última gravada ou lida) e salvo="1"|"0".
 */
(function () {
  "use strict";

  var CARD_L = 1080;
  var CARD_A = 1350;
  var VIGIA_MS = 1000;
  var GRAVAR_MS = 400;
  var DE_NOVO_MS = 3000; // sem conexão: tenta gravar de novo depois disto
  var AVISO_MS = 6000;
  var SALVAR_ANTES_MS = 20000; // quanto o gravarAgora espera o "salvo" antes de desistir

  // o estado da tela: os campos de Tela.estado.criar (base, versao, pendentes, atual, passos, refeitos) e os
  // da página; `projeto` é sempre o que está desenhado (o atual)
  var S = { cssFontes: "", aberto: null, faltaFonte: [], atual: null };
  Object.defineProperty(S, "projeto", {
    get: function () {
      return S.atual;
    },
  });
  var raiz = document.documentElement;
  var fila = Promise.resolve(); // um desenho por vez, na ordem em que foram pedidos
  var avisoFixo = "";
  var avisoTimer = null;
  var gravacao = { timer: null, viajando: false, segurada: false, frase: "" };
  var geracao = 0; // muda a cada gravação: a resposta da vigia pedida antes dela não vale

  function el(id) {
    return document.getElementById(id);
  }

  function base() {
    return window.location.origin + "/p/";
  }

  // ---------------------------------------------------------------- avisos

  function mostrarAviso(texto, passageiro) {
    var caixa = el("aviso");
    clearTimeout(avisoTimer);
    caixa.textContent = texto || avisoFixo;
    caixa.hidden = !caixa.textContent;
    if (passageiro && avisoFixo !== texto) {
      avisoTimer = setTimeout(function () {
        mostrarAviso(avisoFixo);
      }, AVISO_MS);
    }
  }

  function avisoDasFontes(faltam) {
    avisoFixo = faltam.length
      ? "falta o arquivo da fonte: " + faltam.join(", ") + " (a tela mostra outra no lugar; peça o arquivo no chat)"
      : "";
  }

  var NOMES_TEXTO = { titulo: "o título", corpo: "o texto", detalhe: "o detalhe", assinatura: "a assinatura" };
  var NOMES_PECA = { foto: "a foto", recorte: "o recorte", forma: "a forma", tarja: "a tarja", desenho: "o desenho",
                    video: "o vídeo" };

  // "a capa", "o card 3"
  function nomeDoCard(projeto, id) {
    var cards = projeto.cards || [];
    for (var i = 0; i < cards.length; i++) {
      if (cards[i].id === id) return i === 0 && cards[i].papel === "capa" ? "a capa" : "o card " + (i + 1);
    }
    return "um card";
  }

  function doCard(projeto, id) {
    return nomeDoCard(projeto, id).replace(/^a /, "da ").replace(/^o /, "do ").replace(/^um /, "de um ");
  }

  // "o título da capa", "o fundo do card 3": o que uma operação descartada mexia, em palavras
  function oQue(op, projeto) {
    if (op.op === "peca" || op.op === "peca-" || op.op === "peca+") {
      var id = typeof op.peca === "string" ? op.peca : op.peca.id;
      var p = window.Tela.estado.acharPeca(projeto, op.card, id) || (typeof op.peca === "object" ? op.peca : {});
      var nome = p.tipo === "texto" ? NOMES_TEXTO[p.papel] || "o texto" : NOMES_PECA[p.tipo] || "uma peça";
      return nome + " " + doCard(projeto, op.card);
    }
    if (op.op === "card" && op.campos && "fundo" in op.campos) return "o fundo " + doCard(projeto, op.card);
    if (op.op === "card" || op.op === "card-" || op.op === "card+") {
      return nomeDoCard(projeto, typeof op.card === "string" ? op.card : op.card.id);
    }
    if (op.op === "ordem") return "a ordem dos cards";
    if (op.op === "camadas") return "as camadas " + doCard(projeto, op.card);
    return "uma mudança";
  }

  function emPalavras(lista) {
    var unicos = lista.filter(function (x, i) {
      return lista.indexOf(x) === i;
    });
    if (unicos.length < 2) return unicos.join("");
    return unicos.slice(0, -1).join(", ") + " e " + unicos[unicos.length - 1];
  }

  // ---------------------------------------------------------------- desenho

  function soOCard(card) {
    return { marca: S.atual.marca, cards: [card] };
  }

  function desenharEm(card, alvo) {
    // só o card aberto no palco toca o vídeo (as miniaturas mostram o quadro parado)
    return window.CM.desenhar(soOCard(card), { base: base(), cssFontes: S.cssFontes, alvo: alvo,
                                               aoVivo: alvo === el("palco-card") });
  }

  function cardAberto() {
    return S.atual ? window.Tela.estado.acharCard(S.atual, S.aberto) : null;
  }

  function marcarAberto() {
    Array.prototype.forEach.call(el("tira").querySelectorAll(".miniatura"), function (b) {
      b.classList.toggle("aberta", b.dataset.id === S.aberto);
    });
    if (window.Tela.gosto) window.Tela.gosto.mostrar(cardAberto() ? S.aberto : null);
  }

  function ajustarPalco() {
    var palco = el("palco");
    var escala = Math.min(palco.clientHeight / CARD_A, palco.clientWidth / CARD_L);
    if (!(escala > 0)) escala = 0.4;
    var moldura = el("palco-moldura");
    moldura.style.width = CARD_L * escala + "px";
    moldura.style.height = CARD_A * escala + "px";
    el("palco-card").style.transform = "scale(" + escala + ")";
    if (S.atual) window.Tela.palco.desenhou();
  }

  function desenharAberto() {
    var alvo = el("palco-card");
    var card = cardAberto();
    marcarAberto();
    if (!card) {
      alvo.textContent = "";
      window.Tela.palco.desenhou();
      return Promise.resolve();
    }
    ajustarPalco();
    return desenharEm(card, alvo).then(function () {
      window.Tela.palco.desenhou();
    });
  }

  function redesenharAberto() {
    return emFila(desenharAberto);
  }

  // desenha o card aberto como ficaria com `op`, sem guardar nada (um deslizante no meio do gesto)
  function previa(op) {
    return emFila(function () {
      if (!S.atual) return null;
      var card = window.Tela.estado.acharCard(window.Tela.estado.aplicar(S.atual, op), S.aberto);
      if (!card) return null;
      return desenharEm(card, el("palco-card")).then(function () {
        window.Tela.palco.desenhou();
      });
    });
  }

  // ---------------------------------------------------------------- altura dos textos

  // as peças (card, peca) que uma operação mexe
  function pecasDa(op, lista) {
    lista = lista || [];
    if (op.op === "peca") lista.push([op.card, op.peca]);
    else if (op.op === "lote") op.ops.forEach(function (sub) {
      pecasDa(sub, lista);
    });
    return lista;
  }

  function medidor() {
    var m = el("medidor");
    if (!m) {
      m = document.createElement("div");
      m.id = "medidor";
      m.className = "medidor";
      m.setAttribute("aria-hidden", "true");
      document.body.appendChild(m);
    }
    return m;
  }

  // a operação com o `a` medido de cada texto e tarja de largura fixa que ela mexe: desenha o card como vai
  // ficar num alvo escondido, em escala 1, e mede como o `cm medir`
  function comAltura(op) {
    var E = window.Tela.estado;
    var depois = E.aplicar(S.atual, op);
    var alvos = pecasDa(op).filter(function (cp) {
      var p = E.acharPeca(depois, cp[0], cp[1]);
      return p && (p.tipo === "texto" || (p.tipo === "tarja" && p.l));
    });
    var cards = alvos.map(function (cp) {
      return cp[0];
    }).filter(function (c, i, todos) {
      return todos.indexOf(c) === i;
    });
    if (!cards.length) return Promise.resolve(op);
    var alturas = {};
    var alvo = medidor();
    return cards
      .reduce(function (antes, id) {
        return antes.then(function () {
          return desenharEm(E.acharCard(depois, id), alvo).then(function () {
            window.CM.medidas(alvo).forEach(function (m) {
              alturas[m.card + "/" + m.peca] = Math.round(m.altura * 100) / 100;
            });
          });
        });
      }, Promise.resolve())
      .then(function () {
        alvo.textContent = "";
        var nova = JSON.parse(JSON.stringify(op));
        (function juntar(o) {
          if (o.op === "lote") return o.ops.forEach(juntar);
          var a = alturas[o.card + "/" + o.peca];
          if (o.op === "peca" && a != null && alvos.some(function (cp) {
            return cp[0] === o.card && cp[1] === o.peca;
          })) o.campos.a = a;
        })(nova);
        return nova;
      });
  }

  function emFila(trabalho) {
    fila = fila.then(trabalho).catch(function (e) {
      mostrarAviso(String((e && e.message) || e).replace(/^CM: /, ""));
    });
    return fila;
  }

  // o card aberto continua aberto; se ele sumiu, abre o que ficou no lugar dele
  function manterAberto() {
    var cards = S.atual.cards;
    if (cardAberto()) {
      S.posAberto = cards.indexOf(cardAberto());
      return;
    }
    if (!cards.length) {
      S.aberto = null;
      return;
    }
    var i = Math.min(Math.max(S.posAberto || 0, 0), cards.length - 1);
    S.aberto = cards[i].id;
    S.posAberto = i;
  }

  function redesenhar() {
    manterAberto();
    atualizarBotoes();
    return emFila(function () {
      return Promise.all([window.Tela.tira.desenhar(S), desenharAberto()]);
    });
  }

  function abrir(id) {
    S.aberto = id;
    manterAberto();
    return emFila(desenharAberto);
  }

  // ---------------------------------------------------------------- gravação

  function indicar() {
    var pendente = S.pendentes && S.pendentes.length > 0;
    var texto = gravacao.frase
      ? "não salvou: " + gravacao.frase
      : gravacao.viajando || pendente
        ? "salvando…"
        : "● salvo";
    el("indicador").textContent = texto;
    el("indicador").classList.toggle("erro", !!gravacao.frase);
    raiz.dataset.salvo = !pendente && !gravacao.viajando ? "1" : "0";
  }

  function atualizarBotoes() {
    el("desfazer").disabled = !(S.passos && S.passos.length);
    el("refazer").disabled = !(S.refeitos && S.refeitos.length);
  }

  function agendar(ms) {
    clearTimeout(gravacao.timer);
    gravacao.timer = setTimeout(gravar, ms);
  }

  function gravarAgora() {
    clearTimeout(gravacao.timer);
    gravar();
    var salvo = esperarSalvo();
    salvo.catch(function () {}); // quem não espera (soltar um arraste) não precisa tratar a falha
    return salvo;
  }

  // cumpre quando nada está pendente, viajando ou sendo medido; falha com a frase se a gravação parou num erro
  function esperarSalvo() {
    var fim = Date.now() + SALVAR_ANTES_MS;
    return new Promise(function (cumpre, falha) {
      (function olhar() {
        var pendente = (S.pendentes && S.pendentes.length > 0) || S.medindo > 0;
        if (!pendente && !gravacao.viajando) return cumpre();
        if (gravacao.frase && !gravacao.viajando) return falha(new Error(gravacao.frase));
        if (Date.now() > fim) return falha(new Error("demorou demais pra salvar"));
        if (pendente && !gravacao.viajando && !gravacao.segurada) gravarDaqui();
        setTimeout(olhar, 50);
      })();
    });
  }

  // o que ficou por gravar (uma medida que terminou agora) vai já, sem esperar os 400 ms
  function gravarDaqui() {
    if (S.pendentes && S.pendentes.length) {
      clearTimeout(gravacao.timer);
      gravar();
    }
  }

  function gravar() {
    if (gravacao.viajando || gravacao.segurada || !S.pendentes.length) return;
    var enviados = S.pendentes.length;
    var cards = S.atual.cards;
    gravacao.viajando = true;
    geracao++;
    indicar();
    window.Tela.api
      .gravar(cards, S.versao)
      .then(
        function (r) {
          gravacao.viajando = false;
          geracao++;
          if (r.status === 200) return gravou(r.dados, enviados);
          if (r.status === 409) return conflito(r.dados);
          if (r.status === 400) return recusou(r.dados);
          // recusa que tentar de novo não resolve: para e avisa
          if (r.status === 403) return parou("reabra a tela pelo link que o cm servir mostrou");
          parou((r.dados && r.dados.msg) || "o servidor recusou (" + r.status + ")");
        },
        function () {
          // só falta de rede tenta de novo
          gravacao.viajando = false;
          semGravar("a tela perdeu a conexão: o comando cm servir ainda está rodando?");
        }
      )
      .catch(function (e) {
        // um erro da própria tela ao tratar a resposta (não é a conexão)
        gravacao.viajando = false;
        mostrarAviso("a tela deu um erro: " + String((e && e.message) || e));
        indicar();
      });
  }

  function gravou(dados, enviados) {
    var antes = S.atual;
    gravacao.frase = "";
    S.base = dados.projeto;
    S.versao = dados.versao;
    if (dados.guias) S.guias = dados.guias;
    S.pendentes.splice(0, enviados);
    S.atual = S.pendentes.reduce(window.Tela.estado.aplicar, S.base);
    raiz.dataset.versao = S.versao;
    // o card que mudou não mostra mais a marcação de gostei / não gostei que era do conteúdo de antes
    if (dados.gosto && window.Tela.gosto) window.Tela.gosto.receber(dados.gosto);
    indicar();
    if (!window.Tela.estado.igual(antes, S.atual)) redesenhar();
    if (S.pendentes.length) gravar();
  }

  function conflito(dados) {
    var E = window.Tela.estado;
    var deles = dados.projeto;
    var marcaMudou = !E.igual(deles.marca, S.base.marca);
    var r = E.rebase(S.base, deles, S.pendentes);
    var novo = E.criar(deles, dados.versao);
    novo.pendentes = r.pendentes;
    novo.atual = r.pendentes.reduce(E.aplicar, deles);
    reiniciar(novo);
    if (dados.guias) S.guias = dados.guias;
    raiz.dataset.versao = S.versao;
    gravacao.frase = "";
    if (r.descartados.length) {
      var quais = r.descartados.map(function (d) {
        return oQue(d.op, deles);
      });
      mostrarAviso("o Claude mudou " + emPalavras(quais) + " ao mesmo tempo; ficou o dele", true);
    }
    indicar();
    var fontes = marcaMudou ? recarregarFontes() : Promise.resolve();
    fontes.then(redesenhar);
    if (S.pendentes.length) gravar();
  }

  function recusou(dados) {
    var E = window.Tela.estado;
    reiniciar(E.criar(S.base, S.versao));
    gravacao.frase = (dados && dados.msg) || "a mudança não coube no projeto";
    indicar();
    redesenhar();
  }

  function semGravar(frase) {
    gravacao.frase = frase;
    indicar();
    agendar(DE_NOVO_MS);
  }

  function parou(frase) {
    gravacao.frase = frase;
    indicar();
  }

  // todo gesto (e desfazer, refazer) avisa: o recado "card apagado · desfazer" sai, senão o desfazer dele
  // desfaria outra coisa
  function gesto() {
    document.dispatchEvent(new CustomEvent("tela:gesto"));
  }

  function recarregarFontes() {
    return window.Tela.api.ler().then(function (r) {
      if (r.status !== 200 || !r.dados) return;
      S.cssFontes = r.dados.css_fontes || "";
      S.faltaFonte = r.dados.falta_fonte || [];
      S.fontes = r.dados.fontes || {};
      avisoDasFontes(S.faltaFonte);
    });
  }

  function segurar(sim) {
    gravacao.segurada = !!sim;
    if (!sim) gravarAgora();
  }

  // ---------------------------------------------------------------- gestos

  var filaMedida = Promise.resolve(); // uma medida por vez (o medidor é um só), na ordem dos gestos

  function mudouMedindo(op, chave) {
    if (!S.atual) return Promise.resolve();
    S.medindo = (S.medindo || 0) + 1;
    filaMedida = filaMedida.then(function () {
      return comAltura(op);
    });
    return filaMedida
      .then(function (nova) {
        S.medindo--;
        mudou(nova, chave);
      }, function (e) {
        S.medindo--;
        mostrarAviso(String((e && e.message) || e).replace(/^CM: /, ""));
        mudou(op, chave);
      });
  }

  function mudou(op, chave) {
    if (!S.atual) return;
    gesto();
    window.Tela.estado.fazer(S, op, chave || null);
    gravacao.frase = "";
    indicar();
    redesenhar();
    agendar(GRAVAR_MS);
  }

  function desfazer() {
    if (!S.atual || !window.Tela.estado.desfazer(S)) return false;
    gesto();
    indicar();
    redesenhar();
    agendar(GRAVAR_MS);
    return true;
  }

  function refazer() {
    if (!S.atual || !window.Tela.estado.refazer(S)) return false;
    gesto();
    indicar();
    redesenhar();
    agendar(GRAVAR_MS);
    return true;
  }

  // deslizante não é escrita: com ele em foco, Cmd+Z ainda desfaz
  function escrevendo(alvo) {
    if (alvo && alvo.tagName === "INPUT" && alvo.type === "range") return false;
    return alvo && (alvo.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(alvo.tagName));
  }

  function teclas(e) {
    if (!(e.metaKey || e.ctrlKey) || e.altKey || escrevendo(e.target)) return;
    var tecla = (e.key || "").toLowerCase();
    if (tecla === "z" && !e.shiftKey) {
      e.preventDefault();
      desfazer();
    } else if ((tecla === "z" && e.shiftKey) || (tecla === "y" && !e.shiftKey)) {
      e.preventDefault();
      refazer();
    }
  }

  // ---------------------------------------------------------------- projeto

  function reiniciar(novo) {
    Object.keys(novo).forEach(function (k) {
      S[k] = novo[k];
    });
  }

  function receber(dados) {
    reiniciar(window.Tela.estado.criar(dados.projeto, dados.versao));
    S.cssFontes = dados.css_fontes || "";
    S.faltaFonte = dados.falta_fonte || [];
    S.guias = dados.guias || {};
    S.fontes = dados.fontes || {};
    S.videos = dados.videos || {};
    S.temFfmpeg = dados.tem_ffmpeg !== false;
    if (window.Tela.gosto) window.Tela.gosto.receber(dados.gosto || {});
    S.gostoCarimbo = dados.gosto_carimbo || "";
    el("nome-projeto").textContent = S.atual.nome || "";
    document.title = "carrossel maravi · " + (S.atual.nome || "");
    raiz.dataset.versao = S.versao;
    gravacao.frase = "";
    indicar();
    avisoDasFontes(S.faltaFonte);
  }

  // lê o projeto e redesenha tudo; devolve false se o servidor não conseguiu ler o arquivo
  function carregar() {
    return window.Tela.api.ler().then(function (r) {
      if (r.status !== 200 || !r.dados || !r.dados.projeto) {
        mostrarAviso((r.dados && r.dados.msg) || "não consegui ler o projeto");
        return false;
      }
      receber(r.dados);
      return redesenhar()
        .then(function () {
          return window.Tela.caminhos ? window.Tela.caminhos.receber(r.dados) : null;
        })
        .then(function () {
          mostrarAviso(avisoFixo);
          raiz.dataset.pronto = "1";
          return true;
        });
    });
  }

  // ---------------------------------------------------------------- vigia do arquivo

  function ocupado() {
    // um gesto no meio (arraste, texto sendo editado) ou uma medida por fazer também seguram a releitura
    return gravacao.viajando || (S.pendentes && S.pendentes.length > 0) || !!S.gesto || S.medindo > 0;
  }

  function vigiar() {
    var pedida = geracao;
    window.Tela.api
      .versao()
      .then(function (r) {
        var v = r.dados && r.dados.versao;
        // quem mais olha a versão (o conferir) fica sabendo a cada consulta
        if (r.dados) document.dispatchEvent(new CustomEvent("tela:versao", { detail: r.dados }));
        // o gosto marcado pelo chat (cm gosto marcar) aparece sem recarregar: o carimbo da gaveta mudou
        if (r.dados && r.dados.gosto != null && r.dados.gosto !== S.gostoCarimbo) {
          S.gostoCarimbo = r.dados.gosto;
          window.Tela.api.pedir("GET", "/api/gosto").then(function (g) {
            if (g.status === 200 && g.dados && window.Tela.gosto) window.Tela.gosto.receber(g.dados.gosto || {});
          });
        }
        // com algo pendente, quem resolve a mudança de fora é a gravação (409 e rebase)
        if (!v || v === S.versao || ocupado() || pedida !== geracao) return null;
        var tinha = S.atual !== null;
        S.versao = v; // não relê de novo a mesma versão se ela estiver quebrada
        return carregar().then(function (ok) {
          if (ok && tinha) mostrarAviso("o Claude mexeu no projeto: já estou mostrando", true);
        });
      })
      .catch(function () {
        mostrarAviso("a tela perdeu a conexão: o comando cm servir ainda está rodando?");
      })
      .then(function () {
        setTimeout(vigiar, VIGIA_MS);
      });
  }

  // ---------------------------------------------------------------- abas do painel

  function aba(nome) {
    Array.prototype.forEach.call(document.querySelectorAll(".aba"), function (b) {
      b.classList.toggle("ativa", b.dataset.aba === nome);
      b.setAttribute("aria-selected", b.dataset.aba === nome ? "true" : "false");
    });
    el("painel-titulo").textContent = nome;
    var tem = false;
    Array.prototype.forEach.call(el("painel").querySelectorAll("[data-painel]"), function (p) {
      p.hidden = p.dataset.painel !== nome;
      if (!p.hidden) tem = true;
    });
    el("painel-vazio").hidden = tem;
  }

  function iniciar() {
    Array.prototype.forEach.call(document.querySelectorAll(".aba"), function (b) {
      b.addEventListener("click", function () {
        aba(b.dataset.aba);
      });
    });
    if (window.ResizeObserver) new ResizeObserver(ajustarPalco).observe(el("palco"));
    else window.addEventListener("resize", ajustarPalco);
    el("desfazer").addEventListener("click", desfazer);
    el("refazer").addEventListener("click", refazer);
    document.addEventListener("keydown", teclas);
    carregar()
      .catch(function () {
        mostrarAviso("a tela perdeu a conexão: o comando cm servir ainda está rodando?");
      })
      .then(function () {
        setTimeout(vigiar, VIGIA_MS);
      });
  }

  window.Tela = window.Tela || {};
  window.Tela.principal = {
    iniciar: iniciar,
    abrir: abrir,
    mudou: mudou,
    mudouMedindo: mudouMedindo,
    aba: aba,
    redesenharAberto: redesenharAberto,
    previa: previa,
    gravarAgora: gravarAgora,
    desfazer: desfazer,
    refazer: refazer,
    segurar: segurar,
    mostrarAviso: mostrarAviso,
    desenharEm: desenharEm,
    carregar: carregar,
    estado: S,
  };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
