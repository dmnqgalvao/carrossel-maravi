# Avisos de terceiros

O código do carrossel maravi está sob a licença MIT (arquivo `LICENSE`). Junto com ele vêm, ou são
baixadas no primeiro uso, peças de terceiros, cada uma com a sua licença:

## Vem junto no repositório

- **Fontes** em `plugins/carrossel-maravi/skills/desenhar/fontes/`: Archivo Black, Arimo, Bricolage
  Grotesque, DM Sans, DM Serif Display, Figtree, Hanken Grotesk, Instrument Serif, Montserrat,
  Playfair Display, Plus Jakarta Sans, Rubik e Work Sans, todas sob a SIL Open Font License 1.1. O
  texto de cada licença está na mesma pasta (`OFL-<nome>.txt`).
- **Fonte da tela** em `plugins/carrossel-maravi/skills/desenhar/app/fontes-tela/`: Public Sans, sob a
  SIL Open Font License 1.1 (texto em `OFL-Public-Sans.txt`, na mesma pasta).

## Baixado no primeiro uso

- **Modelo de recorte MODNet** (versão ONNX do repositório `Xenova/modnet` no Hugging Face), sob a
  licença Apache 2.0. Vai pra `~/.carrossel-maravi/modelos/` na primeira análise de foto.
- **Modelo de recorte de objeto U²-Netp** (U-2-Net, de Xuebin Qin e outros, sob a licença Apache 2.0; a
  versão ONNX é a que o projeto rembg (MIT) publica, servida pelo repositório `BritishWerewolf/U-2-Netp` no
  Hugging Face, Apache 2.0). Vai pra `~/.carrossel-maravi/modelos/` no primeiro `cm recorte objeto` de um
  computador sem o Vision da Apple.

## Do sistema, sem baixar nada

- **Vision da Apple** (o "recortar objeto" do Fotos), no Mac com macOS 14 ou mais novo: o plugin traz só um
  script Swift próprio (`motor/recorte_objeto.swift`, MIT como o resto do código), que o `swiftc` do computador
  compila uma vez em `~/.carrossel-maravi/bin/`. O Vision é do sistema e não é redistribuído.
- **Bibliotecas que o instalador põe no ambiente próprio** (`~/.carrossel-maravi/venv`):
  - Playwright (Apache 2.0), que baixa o Chromium sem janela (licença BSD e as dos componentes dele);
  - onnxruntime (MIT);
  - NumPy (BSD-3-Clause);
  - Pillow (MIT-CMU);
  - fontTools (MIT), que prepara as fontes do PDF que vai pro Canva;
  - **PyMuPDF (AGPL-3.0, ou licença comercial da Artifex)**: quem redistribuir o plugin junto com o
    PyMuPDF, ou oferecer o plugin como serviço, precisa cumprir a AGPL ou ter a licença comercial;
  - gdown (MIT) e o que ele usa (requests, Apache 2.0; Beautiful Soup, MIT; filelock, Unlicense;
    tqdm, MPL 2.0 e MIT);
  - certifi (MPL 2.0);
  - imageio-ffmpeg (BSD-2-Clause), que traz um **binário do FFmpeg** pro sistema (licença GPL-3.0 nas
    versões que vêm com libx264, ou LGPL-2.1; o código-fonte do FFmpeg está em ffmpeg.org). É ele que lê
    o vídeo e monta o MP4 do card com vídeo; sem ele, o plugin usa o ffmpeg do sistema, se houver;
  - pytest (MIT), só pra quem desenvolve.

Nenhuma dessas peças é alterada pelo plugin.
