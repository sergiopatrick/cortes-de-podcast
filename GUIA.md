# Guia passo a passo, do tema ao piloto automático

Este guia mostra como usar o projeto com o Claude, desde achar o nicho e os podcasts até deixar o canal rodando sozinho com rotinas agendadas. Leia na ordem na primeira vez.

## Como o fluxo funciona

```
Nicho e palavras ─▶ Podcasts que liberam cortes ─▶ Radar diário ─▶ /cortes ─▶ Revisão ─▶ /postar ─▶ Comentário fixado
   (onboarding)        (podcasts.yaml)            (ferramentas.radar)  (motor)   (localhost)  (Chrome)    (rotina)
```

1. **Nicho.** Você define o assunto do canal e as palavras que interessam ao seu público.
2. **Fontes.** Você escolhe podcasts do nicho que liberam cortes e registra a autorização de cada um.
3. **Radar.** Todo dia o sistema olha os episódios novos dessas fontes e lista os que batem com o nicho.
4. **Cortes.** Você (ou a rotina) manda a URL do melhor episódio. O Claude baixa, transcreve, lê tudo, escolhe os momentos e renderiza Shorts e horizontais com legenda, cartelas e thumb.
5. **Revisão.** Uma página local mostra cada corte com título, descrição, thumb, data e hora. Você aprova, pede ajuste ou descarta.
6. **Postagem.** O Claude abre o YouTube Studio no seu Chrome (extensão Claude in Chrome) e sobe e agenda os aprovados.
7. **Depois do ar.** Uma passada diária fixa o comentário com o link do episódio completo.

Cada etapa funciona sozinha pelo chat. O piloto automático (parte 7 deste guia) só junta tudo em rotinas.

## 1. O que você precisa

- Mac com chip Apple (M1 ou mais novo). A transcrição usa o mlx-whisper, que só roda nesse chip.
- Uns 30 GB livres no disco. Um episódio de 4 horas ocupa uns 20 GB enquanto é cortado (o `motor.limpar` libera depois).
- [Claude Code](https://claude.com/claude-code), de preferência pelo app Claude para desktop (aba Code), que é onde ficam as rotinas agendadas.
- Extensão Claude in Chrome (Chrome Web Store) no Google Chrome, logada na sua conta Claude. É ela que opera o YouTube Studio.
- Python 3.12, Node 20 ou mais novo e o Google Chrome instalados. Com o Homebrew, `brew install python@3.12 node`.
- Uma conta Google com o canal do YouTube. Recomendamos criar o canal como **Conta de Marca**, que pode ter gerentes e ser transferida depois.

## 2. Instalar, uma vez por máquina

```bash
git clone https://github.com/sergiopatrick/cortes-de-podcast.git
cd cortes-de-podcast
./setup.sh
.venv/bin/python -m pytest testes -q
```

O `setup.sh` cria o ambiente Python, instala as dependências, baixa o ffmpeg e os modelos de rosto. Os testes devem passar em menos de 1 segundo. Depois abra a pasta no Claude Code (no app, escolha a pasta do projeto ao abrir uma sessão nova).

Quem recebeu o projeto em zip descompacta e entra na pasta `cortes-de-podcast`. O `.gitignore` já deixa de fora vídeos, modelos e o ambiente.

## 3. Onboarding do canal, `/onboarding`

É a parte mais importante. Tudo que o sistema desenha depois sai daqui. Digite `/onboarding` no Claude Code e responda à conversa, uma pergunta por vez. Leva uns 10 minutos.

| Etapa | O que você decide | Onde fica |
| --- | --- | --- |
| Canal | Nome, @, idioma e nicho | `canais/<canal>/marca.yaml` |
| Direitos | Quais podcasts vai cortar e como cada um autoriza | `canais/<canal>/podcasts.yaml` |
| Logo | Arquivo PNG transparente ou SVG, ou um logotipo só de letras | `canais/<canal>/logo.png` |
| Cores | Fundo, texto, destaque e suave, validados por contraste | `marca.yaml` |
| Fontes | Duas do Google Fonts, título e texto, nada fino | `marca.yaml` |
| Referências | Dois ou três canais que você admira, como direção | só na conversa |
| Tom | Como os títulos falam e as palavras proibidas | `marca.yaml` |
| Radar | As palavras do nicho que o radar procura | `canais/<canal>/canal.yaml` |
| Piloto | Se as rotinas podem aprovar e publicar sozinhas | `canal.yaml` |
| Ritmo | Quantos Shorts e horizontais por dia e em que horários | `canal.yaml` |

No fim, o Claude gera três direções visuais, A, B e C, aplicadas a um Short, uma cartela, a legenda e a thumb. Você escolhe uma, pede ajustes e ele grava a marca. Para ver tudo junto depois, `.venv/bin/python -m testes.visual_artes <canal> quadro.jpg`.

Criar a conta e o canal no YouTube é sempre você. Com o canal criado, peça ao Claude para montar o kit (perfil, banner e marca d'água) com `motor/kit.py` e subir pelo Studio.

## 4. Achar temas e podcasts

### Escolher o nicho

Peça ao Claude algo como

> Quero um canal de cortes sobre finanças pessoais. Pesquisa quais assuntos do nicho mais têm busca no YouTube agora e sugere 20 palavras para o radar.

Um nicho bom tem podcasts longos e frequentes, público que busca o assunto e anunciantes que pagam bem. Tecnologia, negócios, finanças, games e entretenimento funcionam.

### Achar podcasts que liberam cortes

> Pesquisa podcasts brasileiros de finanças com episódios longos no YouTube e me diz quais liberam cortes publicamente, com o link da regra.

O Claude abre as páginas e as descrições dos canais e separa três grupos.

- **Libera publicamente.** O podcast publicou que aceita cortes, às vezes com regras (crédito, link, esperar 24 h). Registre como `politica publica` com o link da regra como comprovante.
- **Libera com pedido.** Mande uma mensagem pedindo autorização por escrito. Registre como `por escrito` quando chegar, com o print ou o e-mail como comprovante.
- **Não libera ou não responde.** Fica como `pendente` e o sistema não corta.

Peça ao Claude para escrever a mensagem de pedido de autorização. Ele adapta ao podcast.

Exemplo de `canais/<canal>/podcasts.yaml`

```yaml
podcasts:
- nome: Nome do Podcast
  canal_youtube: https://www.youtube.com/@NomeDoPodcast
  autorizacao: politica publica
  comprovante: https://link-da-regra-de-cortes
  credito: Corte do Nome do Podcast
  link_obrigatorio: true
  divisao_de_receita: nenhuma
```

**Por que isso importa.** Corte sem autorização gera reivindicação de Content ID e strike. Três strikes derrubam o canal, e o YouTube costuma derrubar junto os outros canais da mesma pessoa. O sistema trava o corte de fonte não liberada de propósito.

### O radar

```bash
.venv/bin/python -m ferramentas.radar
```

Para cada canal, olha os episódios recentes das fontes liberadas, procura as palavras do nicho no título, na descrição e nos capítulos e grava a lista em `radar/<canal>.md`, da oportunidade mais forte para a mais fraca, com os capítulos que bateram. Episódio já cortado sai da lista e episódio com menos de 24 h fica em espera. A coleta é lenta de propósito (uma página a cada 7 s) e para no primeiro aviso de limite do YouTube.

## 5. Cortar, `/cortes`

Digite `/cortes` e cole a URL do episódio. O Claude faz, em ordem

1. Baixa o vídeo em até 1080p e cria a pasta do episódio (`motor.novo`).
2. Transcreve com o Whisper no seu Mac (`motor.transcrever`, uns 14 min para 2 horas).
3. Lê a transcrição inteira, em partes paralelas quando o episódio é longo, e pontua cada candidato em gancho, história fechada, frase forte, tensão e busca.
4. Escreve título, gancho, descrição, tags e as cartelas de contexto, sempre com fonte pesquisada.
5. Renderiza (`motor.renderizar`) Shorts de até 60 s com enquadramento no rosto, horizontais de 5 a 15 min e as thumbs.
6. Confere quadros do vídeo e abre a página de revisão.

Um episódio de 2 a 4 horas costuma render de 10 a 20 Shorts e de 2 a 4 horizontais.

## 6. Revisar e publicar

### Revisão

```bash
.venv/bin/python -m motor.revisao "episodios/<canal>/<NN - Título>"
```

Abra http://localhost:8765. Cada corte toca ao lado do título, da descrição, das thumbs e da data proposta. Aprove, peça ajuste com uma nota ou descarte, e salve. Os aprovados entram no `canais/<canal>/agenda.csv`.

### Postagem, `/postar`

Com o Chrome aberto e logado no canal, digite `/postar`. O Claude mostra a lista do lote, espera o seu OK, abre o YouTube Studio e, corte por corte, sobe o vídeo, preenche título, descrição, tags, idioma, categoria e thumb, e agenda na data e hora do calendário. No fim manda o link de cada um.

Canal novo tem limite de 10 envios por dia. O Claude para no limite e retoma no dia seguinte.

## 7. Piloto automático com rotinas no Claude

As rotinas são tarefas agendadas do app Claude para desktop. Cada uma é um prompt que roda sozinho no horário marcado, dentro da pasta do projeto, como se você tivesse digitado. Os prompts prontos estão em `rotinas/`.

| Rotina | Quando | O que faz | Prompt |
| --- | --- | --- | --- |
| Radar | Todo dia, 8h | Roda o radar e manda as 3 melhores oportunidades por canal | `rotinas/1-radar.md` |
| Cortes | 2 vezes por semana, 9h | Pega a melhor oportunidade do radar e roda o /cortes até a revisão (ou até aprovar, com o piloto ligado) | `rotinas/2-cortes.md` |
| Postagem | Todo dia, 14h | Sobe e agenda os aprovados e fixa o comentário dos que já foram ao ar | `rotinas/3-postar.md` |

### Criar uma rotina

Jeito mais fácil, no chat do Claude Code dentro da pasta do projeto

> Cria uma tarefa agendada chamada "Radar de cortes", todo dia às 8h, nesta pasta, com o prompt de rotinas/1-radar.md.

O Claude cria a tarefa e ela aparece na seção de rotinas da barra lateral do app. Também dá para criar à mão pelo app, colando o conteúdo do arquivo como prompt e escolhendo a pasta do projeto.

### Cuidados para a rotina não travar

- **Primeira execução sempre com você na frente.** Na primeira vez a rotina pede permissão para cada tipo de comando. Se ninguém aprovar, ela fica parada esperando. Rode cada rotina uma vez pelo botão de executar agora e aprove com "sempre permitir".
- O arquivo `.claude/settings.json` já libera os comandos do projeto (`.venv/bin/python`, `bin/ffmpeg`, os scripts de `ferramentas/`) para reduzir esses pedidos.
- O Mac precisa estar ligado e acordado e o app Claude aberto no horário da rotina. Para a postagem, o Chrome também precisa estar aberto, com a extensão conectada e o canal logado.
- Rotinas na nuvem não servem aqui, porque o vídeo, a transcrição e o Chrome estão no seu Mac.

### Os três níveis de automação

| Nível | Configuração no `canal.yaml` | O que fica com você |
| --- | --- | --- |
| 1. Radar | nada | Escolher o episódio, revisar e dar o OK de cada postagem |
| 2. Corte automático | nada | Revisar o lote na página e dar o OK de cada postagem |
| 3. Piloto completo | `piloto.aprovar_sozinho: true` e `piloto.postar_sozinho: true` | Ler os relatórios e conferir o canal de vez em quando |

```yaml
piloto:
  aprovar_sozinho: true   # a rotina de cortes aprova o lote com as datas propostas
  postar_sozinho: true    # a rotina de postagem sobe sem pedir OK no chat
```

Recomendamos começar no nível 2 e só ligar o nível 3 depois de umas 3 semanas revisando lotes, quando os cortes que o Claude escolhe já forem os que você aprovaria. Mesmo no nível 3, nada passa por cima destas travas.

- Fonte sem autorização no `podcasts.yaml` não é cortada.
- Short nunca passa de 60 s.
- Corte com aviso de direitos autorais nas Verificações do Studio não é agendado.
- O Claude nunca digita senha nem código, nunca aceita termos, nunca muda configuração do canal e nunca apaga vídeo.

### Rotina sugerida

- Estoque mínimo de 7 dias na agenda de cada canal.
- Ritmo em degraus, começando com 2 Shorts e 1 horizontal por dia (detalhes em `docs/ritmo-e-crescimento.md`).
- Depois de cada lote aprovado, `motor.limpar` no episódio para liberar disco.

## 8. Problemas comuns

| Sintoma | Causa e saída |
| --- | --- |
| Download só em 144p ou 240p | Falta o resolvedor de desafio do YouTube. Rode o `./setup.sh` de novo, ele instala o `yt-dlp[default]` e usa o Node |
| Radar parou com erro de limite | O YouTube pediu calma. Espere algumas horas, nunca tente contornar |
| "O limite diário de envios foi alcançado" | Canal novo sobe 10 por dia. A rotina do dia seguinte continua |
| Rotina com status esperando | Pedido de permissão sem resposta. Abra a execução, aprove e rode de novo com você presente |
| Postagem não acha o Studio | Chrome fechado, extensão desconectada ou outro canal ativo. Confira o nome e o @ no canto do Studio |
| Disco cheio | `.venv/bin/python -m motor.limpar "episodios/<canal>/<NN - Título>"` nos lotes já revisados |

## 9. Regras do YouTube

O que o sistema respeita, com a fonte de cada regra, está em `docs/regras-youtube.md`. Baixar vídeo do YouTube com ferramenta externa contraria os Termos de Serviço da plataforma. Use só com fontes que autorizam o reaproveitamento e por sua conta.
