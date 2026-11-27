/* carrossel maravi: o painel estilo da tela (a identidade da marca e a troca dentro da paleta).
 *
 * A identidade é só leitura: as cores com nome de gente e o hex, as fontes de cada voz escritas nelas mesmas e
 * uma linha pra caixa do título, legibilidade, enfeite, cantos, assinatura e margem (e as observações). Trocar
 * fonte, cor da marca ou o jeito do carrossel é no chat: a tela nunca muda a `marca`.
 *
 * O que a tela muda é QUAL cor da paleta uma coisa usa:
 *   - fundo deste card: clicar numa amostra faz {"op":"card","campos":{"fundo":{"tipo":"cor","cor":<nome>}}}; se o
 *     fundo era foto, a tela pergunta antes ("trocar a foto do fundo por cor?");
 *   - trocar no carrossel: uma cor da paleta por outra em todos os cards, num lote só (um passo de desfazer).
 *
 * Função pura:
 *   Tela.estilo.trocarCor(projeto, de, para) -> [ops]
 *     troca o nome `de` por `para` em fundos de cor, `cor` e `marca_texto` de trechos (também dentro de tarjas),
 *     `cor` e `contorno.cor` de formas, `cor` de tarjas e `trat.cor` (película) de fotos e fundos de foto. Cada
 *     operação leva o valor inteiro do campo de primeiro nível que mudou. Hex escrito à mão não é tocado.
 */
(function () {
  "use strict";

  var CORES = ["fundo_claro", "fundo_escuro", "texto_claro", "texto_escuro", "acento", "acento2"];
  var NOMES_COR = {
    fundo_claro: "fundo claro",
    fundo_escuro: "fundo escuro",
    texto_claro: "texto claro",
    texto_escuro: "texto escuro",
    acento: "acento",
    acento2: "acento 2",
  };
  var VOZES = [["grita", "títulos (grita)"], ["conversa", "texto (conversa)"], ["extra", "extra"]];
  var CAIXAS = { normal: "como foi escrito", alta: "tudo em maiúsculas", minusculas: "tudo em minúsculas" };
  var LEGIBILIDADES = {
    escurecer: "escurece a foto atrás do texto",
    degrade: "degradê atrás do texto",
    sombra: "sombra atrás do texto",
    suporte: "tarja atrás do texto",
  };
  var ENFEITES = { seco: "pouco (seco)", medio: "médio", enfeitado: "bastante (enfeitado)" };
  var CANTOS = { retos: "retos", arredondados: "arredondados" };
  var POSICOES = {
    sup_esq: "em cima, à esquerda",
    sup_centro: "em cima, no centro",
    sup_dir: "em cima, à direita",
    inf_esq: "embaixo, à esquerda",
    inf_centro: "embaixo, no centro",
    inf_dir: "embaixo, à direita",
  };
  var FRASE_CHAT = "trocar fonte, cor da marca ou o jeito do carrossel é no chat com o Claude";

  var montada = null; // a marca que o painel mostra (JSON): só remonta quando ela muda
  var perguntando = null; // a cor esperando o "sim" pra trocar a foto do fundo

  function el(id) {
    return document.getElementById(id);
  }

  function P() {
    return window.Tela.principal;
  }

  function S() {
    return P().estado;
  }

  function copia(v) {
    return JSON.parse(JSON.stringify(v));
  }

  // ---------------------------------------------------------------- função pura

  // os trechos com `de` trocado por `para`, ou null se nenhum usava `de`
  function trechosTrocados(trechos, de, para) {
    var mudou = false;
    var novos = (trechos || []).map(function (tr) {
      var n = copia(tr);
      if (n.cor === de) {
        n.cor = para;
        mudou = true;
      }
      if (n.marca_texto === de) {
        n.marca_texto = para;
        mudou = true;
      }
      return n;
    });
    return mudou ? novos : null;
  }

  // o trat com a película trocada, ou null
  function tratTrocado(trat, de, para) {
    if (!trat || trat.cor !== de) return null;
    var n = copia(trat);
    n.cor = para;
    return n;
  }

  function camposDaPeca(p, de, para) {
    var campos = {};
    var trechos, trat;
    if (p.tipo === "texto") {
      trechos = trechosTrocados(p.trechos, de, para);
      if (trechos) campos.trechos = trechos;
    } else if (p.tipo === "tarja") {
      if (p.cor === de) campos.cor = para;
      trechos = p.texto ? trechosTrocados(p.texto.trechos, de, para) : null;
      if (trechos) {
        var texto = copia(p.texto);
        texto.trechos = trechos;
        campos.texto = texto;
      }
    } else if (p.tipo === "forma") {
      if (p.cor === de) campos.cor = para;
      if (p.contorno && p.contorno.cor === de) {
        var contorno = copia(p.contorno);
        contorno.cor = para;
        campos.contorno = contorno;
      }
    } else if (p.tipo === "foto" || p.tipo === "video") {
      trat = tratTrocado(p.trat, de, para);
      if (trat) campos.trat = trat;
    }
    return Object.keys(campos).length ? campos : null;
  }

  function fundoTrocado(f, de, para) {
    if (!f) return null;
    if (f.tipo === "cor" && f.cor === de) {
      var n = copia(f);
      n.cor = para;
      return n;
    }
    if (f.tipo === "foto" || f.tipo === "video") {
      var trat = tratTrocado(f.trat, de, para);
      if (trat) {
        var nf = copia(f);
        nf.trat = trat;
        return nf;
      }
    }
    return null;
  }

  function trocarCor(projeto, de, para) {
    var ops = [];
    if (!de || !para || de === para) return ops;
    (projeto.cards || []).forEach(function (card) {
      var fundo = fundoTrocado(card.fundo, de, para);
      if (fundo) ops.push({ op: "card", card: card.id, campos: { fundo: fundo } });
      (card.pecas || []).forEach(function (p) {
        var campos = camposDaPeca(p, de, para);
        if (campos) ops.push({ op: "peca", card: card.id, peca: p.id, campos: campos });
      });
    });
    return ops;
  }

  // ---------------------------------------------------------------- painel

  function paragrafo(classe, texto) {
    var p = document.createElement("p");
    p.className = classe;
    p.textContent = texto;
    return p;
  }

  function campo(rotulo, id, classe) {
    var c = document.createElement("div");
    c.className = "campo";
    c.appendChild(paragrafo("rotulo", rotulo));
    var corpo = document.createElement("div");
    if (id) corpo.id = id;
    if (classe) corpo.className = classe;
    c.appendChild(corpo);
    return { campo: c, corpo: corpo };
  }

  function botao(texto, classe, acao) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = classe || "painel-botao";
    b.textContent = texto;
    b.addEventListener("click", acao);
    return b;
  }

  function coresDaMarca(marca) {
    var cores = marca.cores || {};
    return CORES.filter(function (n) {
      return cores[n];
    }).map(function (n) {
      return [n, cores[n]];
    });
  }

  function amostra(nome, hex, acao) {
    var b = botao("", "cor-amostra", acao);
    b.dataset.cor = nome;
    b.title = NOMES_COR[nome];
    b.setAttribute("aria-label", NOMES_COR[nome]);
    b.style.backgroundColor = hex;
    return b;
  }

  function linhaJeito(lista, nome, valor) {
    var li = document.createElement("li");
    var n = document.createElement("span");
    n.className = "estilo-jeito-nome";
    n.textContent = nome;
    li.appendChild(n);
    li.appendChild(document.createTextNode(" " + valor));
    lista.appendChild(li);
  }

  function assinatura(a) {
    if (!a || a.tipo === "nenhuma" || !a.tipo) return "nenhuma";
    var onde = POSICOES[a.posicao] ? ", " + POSICOES[a.posicao] : "";
    return (a.tipo === "arroba" ? a.texto : "o logo") + onde;
  }

  function montar(marca) {
    var painel = el("painel-estilo");
    painel.textContent = "";
    perguntando = null;

    var cores = campo("cores da marca", "estilo-cores", "estilo-cores");
    coresDaMarca(marca).forEach(function (c) {
      var linha = document.createElement("div");
      linha.className = "estilo-cor";
      linha.dataset.cor = c[0];
      var bola = document.createElement("span");
      bola.className = "estilo-cor-bola";
      bola.style.backgroundColor = c[1];
      linha.appendChild(bola);
      linha.appendChild(paragrafo("estilo-cor-nome", NOMES_COR[c[0]]));
      linha.appendChild(paragrafo("estilo-cor-hex", c[1].toLowerCase()));
      cores.corpo.appendChild(linha);
    });
    painel.appendChild(cores.campo);

    var fontes = campo("fontes", "estilo-fontes");
    VOZES.forEach(function (v) {
      var f = (marca.fontes || {})[v[0]];
      if (!f || !f.familia) return;
      var linha = document.createElement("div");
      linha.className = "estilo-fonte";
      linha.dataset.voz = v[0];
      linha.appendChild(paragrafo("estilo-fonte-voz", v[1]));
      var nome = paragrafo("estilo-fonte-nome", f.familia);
      nome.style.fontFamily = '"' + String(f.familia).replace(/"/g, "") + '", sans-serif';
      if (f.peso) nome.style.fontWeight = f.peso;
      linha.appendChild(nome);
      fontes.corpo.appendChild(linha);
    });
    painel.appendChild(fontes.campo);

    var jeito = campo("o jeito do carrossel");
    var lista = document.createElement("ul");
    lista.id = "estilo-jeito";
    lista.className = "estilo-jeito";
    linhaJeito(lista, "caixa do título:", CAIXAS[marca.titulo_caixa] || marca.titulo_caixa);
    linhaJeito(lista, "legibilidade:", LEGIBILIDADES[marca.legibilidade] || marca.legibilidade);
    linhaJeito(lista, "enfeite:", ENFEITES[marca.enfeite] || marca.enfeite);
    linhaJeito(lista, "cantos:", CANTOS[marca.cantos] || marca.cantos);
    linhaJeito(lista, "assinatura:", assinatura(marca.assinatura));
    linhaJeito(lista, "margem:", marca.margem + " px");
    (marca.observacoes || []).forEach(function (o) {
      linhaJeito(lista, "observação:", o);
    });
    jeito.corpo.appendChild(lista);
    painel.appendChild(jeito.campo);
    painel.appendChild(paragrafo("estilo-chat", FRASE_CHAT));

    var fundo = campo("fundo deste card", "estilo-fundo", "amostras");
    coresDaMarca(marca).forEach(function (c) {
      fundo.corpo.appendChild(amostra(c[0], c[1], function () {
        fundoPorCor(c[0]);
      }));
    });
    var pergunta = document.createElement("div");
    pergunta.id = "estilo-pergunta";
    pergunta.className = "estilo-pergunta";
    pergunta.hidden = true;
    pergunta.appendChild(paragrafo("estilo-pergunta-frase", "trocar a foto do fundo por cor?"));
    var sim = botao("trocar", "painel-botao", function () {
      var cor = perguntando;
      esconderPergunta();
      if (cor) aplicarFundo(cor);
    });
    sim.dataset.resposta = "sim";
    var nao = botao("deixar a foto", "painel-botao", esconderPergunta);
    nao.dataset.resposta = "nao";
    pergunta.appendChild(sim);
    pergunta.appendChild(nao);
    fundo.campo.appendChild(pergunta);
    painel.appendChild(fundo.campo);

    var troca = campo("trocar no carrossel", null, "estilo-troca");
    troca.corpo.appendChild(seletor("estilo-de", "esta cor", marca));
    troca.corpo.appendChild(seletor("estilo-para", "por esta", marca));
    var trocar = botao("trocar em todos os cards", "painel-botao", trocarNoCarrossel);
    trocar.id = "estilo-trocar";
    troca.corpo.appendChild(trocar);
    var situacao = paragrafo("estilo-situacao", "");
    situacao.id = "estilo-troca-situacao";
    troca.corpo.appendChild(situacao);
    painel.appendChild(troca.campo);
  }

  function seletor(id, rotulo, marca) {
    var r = document.createElement("label");
    r.className = "estilo-seletor";
    var t = document.createElement("span");
    t.className = "rotulo-curto";
    t.textContent = rotulo;
    var s = document.createElement("select");
    s.id = id;
    coresDaMarca(marca).forEach(function (c) {
      var o = document.createElement("option");
      o.value = c[0];
      o.textContent = NOMES_COR[c[0]];
      s.appendChild(o);
    });
    if (id === "estilo-para" && s.options.length > 1) s.selectedIndex = 1;
    r.appendChild(t);
    r.appendChild(s);
    return r;
  }

  function esconderPergunta() {
    perguntando = null;
    var p = el("estilo-pergunta");
    if (p) p.hidden = true;
  }

  function cardAberto() {
    var s = S();
    return s.atual ? window.Tela.estado.acharCard(s.atual, window.Tela.palco.card) : null;
  }

  function fundoPorCor(cor) {
    var card = cardAberto();
    if (!card) return;
    var f = card.fundo || {};
    if (f.tipo === "cor" && f.cor === cor) return;
    if (f.tipo === "foto" || f.tipo === "video") {
      perguntando = cor;
      el("estilo-pergunta").hidden = false;
      return;
    }
    aplicarFundo(cor);
  }

  function aplicarFundo(cor) {
    var card = cardAberto();
    if (!card) return;
    P().mudou({ op: "card", card: card.id, campos: { fundo: { tipo: "cor", cor: cor } } });
  }

  function trocarNoCarrossel() {
    var de = el("estilo-de").value;
    var para = el("estilo-para").value;
    var situacao = el("estilo-troca-situacao");
    if (de === para) {
      situacao.textContent = "escolha duas cores diferentes";
      return;
    }
    var ops = trocarCor(S().atual, de, para);
    if (!ops.length) {
      situacao.textContent = "nenhum card usa o " + NOMES_COR[de] + ": nada pra trocar";
      return;
    }
    var cards = ops.map(function (o) {
      return o.card;
    }).filter(function (c, i, todos) {
      return todos.indexOf(c) === i;
    });
    P().mudou({ op: "lote", ops: ops });
    situacao.textContent = NOMES_COR[de] + " → " + NOMES_COR[para] + ": trocado em " + cards.length +
      (cards.length === 1 ? " card" : " cards");
  }

  // ---------------------------------------------------------------- atualizar

  function atualizar() {
    var s = S();
    if (!s.atual || !el("painel-estilo")) return;
    var chave = JSON.stringify(s.atual.marca);
    if (chave !== montada) {
      montada = chave;
      montar(s.atual.marca);
    }
    var card = cardAberto();
    var f = (card && card.fundo) || {};
    Array.prototype.forEach.call(el("estilo-fundo").querySelectorAll(".cor-amostra"), function (b) {
      b.setAttribute("aria-pressed", f.tipo === "cor" && f.cor === b.dataset.cor ? "true" : "false");
      b.disabled = !card;
    });
    if (perguntando && (!card || (f.tipo !== "foto" && f.tipo !== "video"))) esconderPergunta();
  }

  function iniciar() {
    document.addEventListener("tela:desenhou", atualizar);
    document.addEventListener("tela:selecao", atualizar);
    // outro gesto qualquer: a pergunta do fundo e a frase da última troca ficam velhas
    document.addEventListener("tela:gesto", function () {
      esconderPergunta();
    });
  }

  window.Tela = window.Tela || {};
  window.Tela.estilo = { trocarCor: trocarCor };

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", iniciar);
  else iniciar();
})();
