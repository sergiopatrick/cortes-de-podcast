# Cortes de podcast

Sistema aberto para montar canais de cortes no YouTube com o Claude. Você manda a URL de um episódio de podcast que libera cortes e recebe um lote de Shorts e vídeos horizontais com legenda palavra por palavra, cartelas de contexto, título, descrição, tags e thumb, prontos para revisar e agendar no YouTube Studio. Com as rotinas agendadas do Claude, o fluxo inteiro (achar episódio, cortar, publicar) pode rodar no piloto automático.

Nada é gerado do zero. Imagem, áudio e falas são do episódio original. O sistema desenha só a camada por cima (legenda, gancho, cartela) e a thumb.

## Comece aqui

1. Instale Python 3.12, Node 20+, Google Chrome, o [Claude Code](https://claude.com/claude-code) e a extensão Claude in Chrome. Funciona em Mac com chip Apple.
2. Clone com `git clone https://github.com/sergiopatrick/cortes-de-podcast.git`, entre na pasta e rode `./setup.sh` uma vez.
3. Abra a pasta no Claude Code e digite `/onboarding` para criar a marca do seu canal.
4. Digite `/cortes` e cole a URL de um episódio liberado. Revise em http://localhost:8765 e publique com `/postar`.

O passo a passo completo, do nicho ao piloto automático, está no **[GUIA.md](GUIA.md)**.

## Comandos no Claude Code

| Comando | Quando |
| --- | --- |
| `/onboarding` | Primeira vez, canal novo ou mudança de visual. Marca, direitos, radar, ritmo, prévia A, B e C |
| `/cortes` | Chegou uma URL. Baixa, transcreve, escolhe os momentos, renderiza, confere e abre a revisão |
| `/postar` | Lote aprovado. Sobe e agenda no YouTube Studio pelo Chrome |

## Piloto automático

Três rotinas prontas em `rotinas/` para as tarefas agendadas do app Claude. Radar diário, cortes duas vezes por semana e postagem diária. Os níveis de automação e os cuidados estão na parte 7 do [GUIA.md](GUIA.md).

## Onde fica cada coisa

- `motor/` o código Python (download, transcrição, enquadramento por rosto, legendas, cartelas, thumbs, render, revisão, agenda, postagem).
- `render/` desenha as artes em HTML no Chrome sem janela.
- `ferramentas/` radar de oportunidades, gerador de identidade visual e a rotina diária.
- `.claude/skills/` os comandos `/onboarding`, `/cortes` e `/postar`.
- `rotinas/` os prompts das rotinas agendadas.
- `canais/<canal>/` a marca, as fontes autorizadas, o ritmo e a agenda de cada canal. `canais/teste` serve só para testar o motor.
- `docs/` regras do YouTube, ritmo de crescimento e o padrão de thumbs.
- `CLAUDE.md` as instruções que o Claude segue dentro do projeto.

## Responsabilidade

Corte só podcast que autoriza cortes e registre a autorização em `canais/<canal>/podcasts.yaml`, porque o sistema trava o resto. Baixar vídeo do YouTube com ferramenta externa contraria os Termos de Serviço da plataforma, e o uso é por sua conta. Detalhes em `docs/regras-youtube.md`.

Licença MIT.
