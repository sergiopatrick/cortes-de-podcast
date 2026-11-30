# Thumbs, benchmark e estilos

Benchmark feito em 29/11/2026 com as thumbs mais vistas dos vídeos recentes de Cortes do Flow, JRE Clips, Lex Clips, The Diary of a CEO, Podpah, PrimoCast, Filipe Deschamps, Fireship, O Primo Rico, Me Poupe, Bruno Perini, Rockstar Games e MrBeast (coleta com `coletar_referencias.py`, uma página a cada 6 s).

## O que se repete nos canais grandes

1. Cena cheia do próprio vídeo no fundo, saturada. Nunca fundo liso (fundo liso com brilho foi o que deu cara de IA na primeira versão).
2. Rosto grande, com emoção, recortado e com contorno branco. Muitas vezes os dois participantes.
3. Texto de 2 a 4 palavras em letra condensada pesada, com uma palavra em caixa amarela ou vermelha.
4. Um elemento de contexto (logo da empresa, objeto, número grande, print, seta, emoji de reação).
5. Moldura colorida em volta da "prova" e marca pequena num canto fixo.

## Estilos em `motor/thumbs.py`

| Estilo | Quando usar | Peças |
| --- | --- | --- |
| `manchete` | Padrão. Uma frase forte do convidado | Rosto à direita ancorado pelo rosto, texto embaixo à esquerda, elemento no topo |
| `prova` | Assunto com objeto, empresa ou duelo de opinião | Convidado e apresentador nas laterais, cartão de prova no meio |
| `numero` | Só quando o número sozinho é a história. Perdeu no teste com público, fora do padrão | Número gigante, emoji de reação, seta para o rosto |

Fontes Anton, Archivo Black e Bebas Neue (@fontsource). Logos do pacote simple-icons, ícones do Tabler, emojis do Noto do Google em SVG (Apache 2.0). O rosto é ancorado pelo arquivo `.json` que `fotos.recortar_pessoa` grava ao lado de cada recorte.

## Regras de texto (teste com público, 29/11/2026)

Mostramos 12 thumbs de um episódio de tecnologia para uma pessoa de fora. Ela descartou toda a coluna Número e escolheu pelo texto, não pelo desenho. Venceram "A IA agora programa", "A IA chegou no limite?", "A IA teimou" e "Ferrari ou fusca?". Perderam "2026 mudou tudo", "A bolha da IA", "Quase perdi 90 TB", "IA local presta?" e todas as de número.

1. O assunto que todo mundo conhece vira personagem, com verbo de gente (a IA programa, teimou, chegou no limite).
2. Pergunta ou contraste que abre curiosidade ("chegou no limite?", "Ferrari ou fusca?").
3. Nada que dependa de contexto. Número, sigla e jargão sozinhos perdem (90 TB, US$ 4 mil, GPT-6).
4. De 2 a 5 palavras, completando o título sem repetir.

## Escolha automática das pessoas

`thumbs.escolher_pessoas` amostra o corte inteiro, reconhece os rostos com os modelos oficiais do OpenCV (YuNet e SFace, limiar de cosseno 0,363) e pega o quadro mais expressivo de cada pessoa. A que mais aparece é a principal. Separar por cor de roupa não funcionou (a mesma pessoa em duas câmeras muda de cor). Se a segunda pessoa aparece pouco, o estilo Prova cai para Manchete sozinho.
