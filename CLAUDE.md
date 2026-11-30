# Cortes de podcast

Reaproveitamento de vídeo do YouTube. A pessoa manda a URL de um episódio, o sistema baixa, transcreve, escolhe os melhores momentos e devolve um lote de cortes (Shorts e horizontais, e temáticos quando o episódio rende) com enredo, cartelas explicativas, SEO e thumb. Depois da revisão, agenda no YouTube Studio pelo Chrome.

Nada é criado do zero. Imagem, áudio e falas são do vídeo original. Sem voz gerada, sem roteiro novo, sem vídeo novo. O que o sistema desenha é só a camada por cima (legenda, gancho, cartela) e a thumb.

Responder sempre em português. Passo a passo completo para quem está começando em GUIA.md, rotinas agendadas em rotinas/.

## Comandos (skills em .claude/skills)

| Comando | Quando |
| --- | --- |
| `/onboarding` | Primeira vez, canal novo ou mudança de visual. Marca, direitos, ritmo, prévia A, B e C |
| `/cortes` | Chegou uma URL. Baixa, transcreve, escolhe os momentos, escreve o cortes.json, renderiza, confere e abre a revisão |
| `/postar` | Lote aprovado. Sobe e agenda no Studio pelo Chrome, com OK explícito no chat |

## Fluxo e comandos de terminal

```bash
./setup.sh                                                     # uma vez por máquina
.venv/bin/python -m motor.novo <canal> "<URL do YouTube>"      # baixa e cria a pasta do episódio
.venv/bin/python -m motor.transcrever "episodios/<canal>/<NN - Título>"
# eu escrevo episodios/<canal>/<NN - Título>/cortes.json (formato no /cortes)
.venv/bin/python -m motor.renderizar "episodios/<canal>/<NN - Título>" [--so s01,h01]
.venv/bin/python -m motor.revisao "episodios/<canal>/<NN - Título>"    # http://localhost:8765
.venv/bin/python -m motor.postagem lista <canal>
.venv/bin/python -m motor.limpar "episodios/<canal>/<NN - Título>"      # apaga intermediários depois da revisão
.venv/bin/python -m motor.renderizar "<episódio>" --so-thumbs | --so-pacote   # refaz só thumbs ou só o pacote do YouTube
.venv/bin/python -m pytest testes -q                           # testes do motor, menos de 1 s
.venv/bin/python -m testes.visual_artes <canal> <quadro.jpg>   # folha visual de todas as artes
```

## Onde fica cada coisa

- `motor/` código Python. `comum` (caminhos, ffmpeg), `baixar` (yt-dlp), `novo` (episódio e direitos), `transcrever` (Whisper no Mac), `linha` (trechos para tempo do corte, pausas encurtadas), `legendas`, `rostos` (MediaPipe, enquadramento vertical), `fotos` (retrato e recorte da pessoa), `artes` (modelos HTML de legenda, gancho, cartelas, thumb), `marca` (validação de contraste e fonte), `cortes` (validação), `seo`, `renderizar`, `revisao` (página e servidor), `agenda`, `postagem`, `onboarding`.
- `render/artes.mjs` desenha HTML em PNG no Chrome sem janela (puppeteer-core com o Chrome instalado).
- `canais/<canal>/` marca.yaml, podcasts.yaml (direitos), canal.yaml (ritmo), agenda.csv, logo, onboarding/.
- `episodios/<canal>/NN - Título/` episodio.yaml, origem/ (vídeo e dados do YouTube), transcricao/, cortes.json, cortes/NN formato - Título/{render,publicar}, aprovacao.json. Fora do git (vídeo pesa).
- `docs/regras-youtube.md` regras do YouTube com fonte e onde cada uma trava.
- `canais/teste/` e `episodios/teste/` são só para testar o motor, com um vídeo de teste. Não é produto. Rodar com `CORTES_MODO_TESTE=1` (libera horizontal curto).

## Regras que não mudam

- Só corta podcast liberado em podcasts.yaml (`motor/novo.py` barra). Liberar com `--autorizacao` (por escrito, politica publica ou declarada) e `--comprovante` na primeira URL daquele podcast. Sem liberação, `--so-teste` corta no Mac mas nada vai para a agenda nem para o YouTube.
- Short até 60 s (Content ID bloqueia o resto no mundo todo).
- Toda cartela com fonte pesquisada e aberta. Foto de pessoa só do próprio episódio ou de banco livre com crédito.
- Nada vai ao ar sem aprovação na página de revisão e OK explícito no chat antes do /postar, a menos que o canal.yaml ligue o piloto (piloto.aprovar_sozinho e piloto.postar_sozinho) para as rotinas. Criar conta e canal é com a pessoa.
- Depois de mexer no motor, rodar os testes e, se mexeu em artes ou render, olhar quadros do vídeo e a folha visual antes de dizer que está pronto.

## Armadilhas já resolvidas (não reabrir)

- yt-dlp precisa do resolvedor de desafio do YouTube (`yt-dlp[default]`, traz o yt-dlp-ejs) e do Node como runtime (`--js-runtimes node:...`). Sem isso só aparecem 144p e 240p.
- O Whisper separa palavra com hífen ("quinta -feira"). `transcrever.py` junta de volta.
- Medir rolagem de texto no Chrome: acento passa da linha. O encolhe-até-caber tolera 35% do corpo da letra.
- Foto de tela no Chrome custa uns 50 ms. Legendas do mesmo tamanho saem em tiras e são recortadas no Python (`artes.desenhar`).
- Camada com fade entra só na sua janela (`-t` da janela + `setpts`), e o logo entra como quadro único. Com `-loop 1` no vídeo inteiro, o ffmpeg decodifica o PNG a cada quadro.
- loudnorm precisa de `-vn` na medição e de `aformat` estéreo antes do AAC.
- Codificador padrão é o do chip (`h264_videotoolbox`, 12 Mbps). `CORTES_X264=1` usa x264.
- Projeto no disco interno. Disco externo em exFAT cria arquivos ._ que atrapalham o render.
- Folga do corte (0,12 s antes, 0,3 s depois) nunca invade a palavra vizinha. Fala colada logo depois do fim entrava no corte.
- Recorte do Short acompanha o rosto dentro do plano (trilha suave com `sendcmd` no `crop@`), e gancho e cartela descem para o meio quando cobririam os olhos (`rostos.olhos_no_short`).
- Thumbs no padrão dos canais grandes (`motor/thumbs.py`, `docs/thumbs/`), com as regras de texto do teste com público. Pessoas separadas por reconhecimento de rosto (SFace), não por cor de roupa.
- Episódio real de 4h17 em 1080p60: download 3 GB em uns 10 min, transcrição em 20 min, rosto achado em 99% das amostras, troca de câmera seguida. Ainda não validados tela dividida com dois rostos no mesmo plano e o upload no Studio pelo Chrome.
