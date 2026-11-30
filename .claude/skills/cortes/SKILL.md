---
name: cortes
description: Transforma um episódio de podcast em um lote de cortes prontos para o YouTube (Shorts, horizontais e temáticos), com enredo, cartelas explicativas, SEO e thumbs, até a página de revisão. Use quando a pessoa mandar um episódio (arquivo ou link) ou pedir "faz os cortes", "corta esse podcast", "/cortes".
---

# /cortes, do episódio ao lote para revisão

Reaproveitamento de conteúdo. Imagem, áudio e falas vêm do episódio. Eu escolho os trechos, escrevo o enredo e a embalagem, e a única peça criada do zero é a thumb. Nada vai ao ar sem a aprovação do lote na página de revisão.

## 0. Antes de tudo

1. O canal tem marca? `canais/<canal>/marca.yaml`. Se não tiver, rode o /onboarding primeiro.
2. A entrada é a URL do vídeo no YouTube (ou um arquivo local, se a pessoa mandar um). O podcast é o canal do YouTube que publicou o vídeo.
3. Esse podcast está liberado em `canais/<canal>/podcasts.yaml`? Se não estiver, pergunte uma vez como é a autorização (o podcast libera cortes publicamente, a pessoa tem o OK por escrito, ou ela declara que tem e guarda o comprovante depois) e registre com `--autorizacao` e `--comprovante` no passo 1. Corte sem autorização gera reivindicação de Content ID e strike, e três strikes derrubam o canal.

## 1. Criar o episódio, baixar e transcrever

```bash
.venv/bin/python -m motor.novo <canal> "<URL do YouTube>"
# primeira vez com esse podcast:
.venv/bin/python -m motor.novo <canal> "<URL>" --autorizacao "politica publica" --comprovante "<link da regra>"
```
Título, canal, link, data, descrição e capítulos do original vêm sozinhos do YouTube. O vídeo baixa em até 1080p para `origem/video.mp4` (um episódio de 2 horas tem 1 a 2 GB, rode em segundo plano).

Abra `episodio.yaml` e preencha `convidados`, `apresentadores` e `termos` (nomes próprios e siglas) lendo o título e a descrição do original em `origem/info.json`. Isso ajuda o Whisper a acertar a grafia e vira o crédito do corte. Depois:
```bash
.venv/bin/python -m motor.transcrever "episodios/<canal>/<NN - Título>"
```
Um episódio de 2 horas leva uns 14 minutos. Rode em segundo plano.

## 2. Ler a transcrição inteira e escolher os momentos

Episódio acima de 1 hora: divida e leia em paralelo, um leitor (subagente) por parte, cada um lendo a sua parte inteira e devolvendo candidatos em JSON com início e fim exatos.
```bash
.venv/bin/python -m motor.trecho "episodios/<canal>/<NN - Título>" --partes 4      # corta nos capítulos do original
.venv/bin/python -m motor.trecho "episodios/<canal>/<NN - Título>" 1:23:10 1:24:30 --cada 3   # tempo por palavra
```
Guarde os candidatos em `candidatos/parte-N.json`. Depois confira a primeira e a última frase de cada escolhido com o `motor.trecho` antes de escrever.

Erros do Whisper que aparecem na legenda (nome de produto, sigla) vão para `correcoes` no `episodio.yaml`, palavra inteira, por exemplo `{"Iá": "IA", "Tolkien": "token", "Antropic": "Anthropic"}`. Valem para legenda, SRT e trecho sem retranscrever.


Leia `transcricao/transcricao.md` do começo ao fim, sem pular. Os capítulos do vídeo original, quando existem, estão no topo e ajudam a achar os assuntos. Para cada trecho candidato, dê nota de 0 a 3 em cada critério e só fique com quem somar 10 ou mais.

| Critério | O que procurar |
| --- | --- |
| Gancho | Os 3 primeiros segundos prendem sem precisar de contexto |
| História fechada | Começo, virada e fim dentro do trecho |
| Frase forte | Uma fala que dá para citar ou virar título |
| Tensão | Discordância, revelação, número que surpreende |
| Busca | Gente procurando o assunto no YouTube (autocompletar do YouTube e Semrush) |

Formatos e metas para um episódio de 2 horas (ajuste ao que o episódio rende, qualidade antes de quantidade):

| Formato | Duração | Quantos | Regra |
| --- | --- | --- | --- |
| `short` | 30 a 60 s | 10 a 20 | Nunca acima de 60 s. Short acima de 1 min com Content ID ativo é bloqueado no mundo todo |
| `horizontal` | 5 a 15 min | 2 a 4 | Um assunto inteiro, com capítulos |
| `tematico` | 8 a 20 min | 0 a 2 | Vários trechos sobre um tema, em ordem que conta uma história, com cartelas de ponte |

Nenhum trecho se repete em dois cortes do mesmo formato. Um Short pode sair de dentro de um horizontal (formatos diferentes).

O começo do trecho é o gancho. Se a melhor frase está no meio, comece nela e deixe o contexto para a cartela. Corte o "então", o "é", o "tipo assim" do início. Termine na frase que fecha, nunca no meio de um raciocínio.

## 3. Enredo e embalagem de cada corte

Antes de escrever, defina numa frase a `promessa` (o que a pessoa ganha com o corte). Título, gancho, thumb e descrição repetem essa promessa com palavras diferentes, e o corte precisa cumprir o que promete (título enganoso fere a política de spam do YouTube).

- `titulos`: 3 opções, 50 a 60 caracteres (limite 100), palavra-chave nos primeiros 40. A primeira é a recomendada.
- `gancho` (Short): até 8 palavras, com *uma* palavra entre asteriscos para a cor de destaque.
- `thumb_textos`: 2 a 5 palavras que completam o título sem repetir. 3 no horizontal, 1 no Short. Siga as regras de texto de thumb de docs/thumbs/README.md (a IA ou a pessoa como personagem com verbo de gente, pergunta ou contraste, nada que precise de contexto).
- `descricao`: palavra-chave e promessa nos primeiros 150 caracteres, depois o contexto do trecho. O sistema acrescenta sozinho capítulos, crédito, link do original no minuto exato, fontes das cartelas e hashtags.
- `capitulos` (horizontal e temático): o primeiro em `0:00`, no mínimo 3, cada um com 10 s ou mais. O tempo é do episódio, o sistema converte.
- `tags`: 5 a 15, com convidado, podcast, assunto e variações de grafia.
- `hashtags`: 3 a 5.
- `comentario`: uma pergunta que puxa debate, para fixar.
- `playlist`: nome da playlist (por convidado ou tema).

Estilo do texto do canal: sem travessão e sem dois-pontos (a validação barra). Sem as palavras proibidas do tom do canal.

## 4. Cartelas explicativas

Quando alguém cita uma pessoa, conceito, sigla, lei, empresa, número solto ou fato anterior que nem todo mundo conhece, entra uma cartela. Elas são o que dá ao corte valor próprio (política de conteúdo reutilizado do YouTube vale mesmo com autorização e pega o canal inteiro), então todo corte horizontal ou temático tem pelo menos uma, e o Short tem no máximo duas.

| tipo | Quando | Campos |
| --- | --- | --- |
| `quem_e` | Primeira vez que uma pessoa é citada ou aparece | titulo = nome, texto = quem é e por que importa |
| `o_que_e` | Termo, sigla, lei, empresa, evento | titulo = termo, texto = explicação em até 25 palavras |
| `numero` | Número solto na fala | titulo = o número, texto = a comparação que dá escala |
| `contexto` | A fala depende de algo anterior | titulo = data ou fato curto, texto = o fato numa linha |
| `ponte` | Entre trechos do temático | titulo = curto, texto = a ligação entre um trecho e outro |

Regras:
- Pesquise cada explicação na web e guarde `fonte` (nome) e `fonte_url`. Abra a página, não confie em trecho de busca. Sem fonte, sem cartela.
- `em` é o momento do episódio em que a cartela entra (logo depois da palavra citada). `duracao` de 4 a 6 s.
- Foto: `{"quadro": "mm:ss", "rosto": "maior|esquerda|direita"}` quando a pessoa aparece no episódio. Se não aparece, use foto de banco livre (Wikimedia Commons) com o crédito no campo fonte, baixada para `episodios/.../fotos/`, e `{"arquivo": "caminho"}`. Nunca foto pega no Google sem licença. Confira o nome do arquivo da Commons antes de confiar que a foto é da pessoa certa.
- No Short a cartela só entra depois do gancho (o sistema empurra se precisar).

Pesquisa das cartelas em paralelo também (dois ou três pesquisadores, 10 a 15 termos cada), sempre com a página aberta e a URL devolvida. Fato dito pelo convidado que não se confirma (acusação a empresa, número sem fonte) não vira cartela, e o trecho que depende dele fica fora do lote. Contexto que vem do próprio episódio pode ter como fonte o episódio com o minuto, por exemplo "Flow Podcast #663, a partir de 2:35:16".

## 5. Escrever o cortes.json

Em `episodios/<canal>/<NN - Título>/cortes.json`:

```json
{"cortes": [
  {"id": "s01", "formato": "short",
   "trechos": [{"inicio": "12:03.5", "fim": "12:58.0"}],
   "titulos": ["...", "...", "..."], "gancho": "... *destaque* ...", "promessa": "...",
   "thumb_textos": ["..."], "descricao": "...", "tags": ["..."], "hashtags": ["#..."],
   "comentario": "...", "playlist": "...",
   "cartelas": [{"em": "12:10", "duracao": 5, "tipo": "quem_e", "titulo": "...", "texto": "...",
                 "fonte": "...", "fonte_url": "https://...", "foto": {"quadro": "12:08", "rosto": "direita"}}]},
  {"id": "h01", "formato": "horizontal", "assunto": "linha do crédito na abertura",
   "trechos": [{"inicio": "40:12", "fim": "51:30"}],
   "capitulos": [{"em": "40:12", "titulo": "..."}, {"em": "43:05", "titulo": "..."}, {"em": "47:40", "titulo": "..."}],
   "...": "mesmos campos de embalagem, 3 thumb_textos"}
]}
```
ids: `s01..` Shorts, `h01..` horizontais, `t01..` temáticos. Tempos aceitam `mm:ss`, `mm:ss.s`, `h:mm:ss` ou segundos.

## 6. Renderizar

```bash
.venv/bin/python -m motor.renderizar "episodios/<canal>/<NN - Título>"
```
A validação roda antes e lista o que precisa mudar. Para refazer só alguns: `--so s01,h02`. O Short de 40 s leva uns 30 s; o horizontal de 10 min, alguns minutos. Rode em segundo plano.

## 7. Conferir antes de mostrar

Para cada corte, tire 3 ou 4 quadros (`bin/ffmpeg -ss <t> -i publicar/video.mp4 -frames:v 1 ...`) e olhe: rosto enquadrado, legenda legível, gancho e cartela sem cobrir rosto, texto sem estourar a caixa. Olhe as thumbs. Leia `publicar/youtube.txt`. Corrija e renderize de novo o que estiver errado.

## 8. Revisão

```bash
.venv/bin/python -m motor.revisao "episodios/<canal>/<NN - Título>"
```
Abra http://localhost:8765 no navegador embutido e passe o link para a pessoa. Lá ela aprova, ajusta ou descarta cada corte, escolhe título e thumb e confirma data e hora. Ao salvar, os aprovados entram no `canais/<canal>/agenda.csv`. Cortes marcados "Ajustar" voltam para o passo 3 com a nota.

Depois da aprovação, a postagem é com o /postar. Com o lote revisado, rode `motor.limpar` no episódio para liberar os intermediários (um episódio de 4 horas com 20 cortes deixa uns 19 GB).

Palavrões saem mascarados na legenda e no SRT (p*rra), pela lista em `motor/legendas.py`. A marca do canal desliga com `legenda.mascarar_palavroes: false` ou acrescenta com `legenda.palavroes_extra`.
