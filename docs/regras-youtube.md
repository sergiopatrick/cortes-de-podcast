# Regras do YouTube que o sistema segue

Conferidas nas páginas oficiais em 29/11/2026. O que vira trava automática traz o arquivo que barra.

## Direito autoral e monetização

| Regra | Efeito no sistema | Fonte |
| --- | --- | --- |
| Short acima de 1 minuto com reivindicação ativa de Content ID é bloqueado no mundo todo e fica sem monetização (vídeos enviados depois de 15/10/2024) | Short de 15 a 60 s, trava em `motor/cortes.py` | [Ajuda, Shorts de 3 minutos](https://support.google.com/youtube/answer/15424877?hl=en) |
| Conteúdo reutilizado (clipes e compilações) só monetiza com valor próprio. Aceita vídeo de outros criadores com enredo e comentário, recusa momentos colados com pouca ou nenhuma narrativa. Vale mesmo com permissão do dono e é avaliado no canal inteiro | Cartelas explicativas, enredo, corte temático. Horizontal e temático saem com pelo menos uma cartela (regra do /cortes) | [Ajuda, políticas do Programa de Parcerias](https://support.google.com/youtube/answer/1311392?hl=en) |
| Conteúdo inautêntico (antes "repetitivo", renomeado em 15/07/2025). Produção em massa com template igual | Cada corte com título, gancho e cartelas próprios | [Ajuda](https://support.google.com/youtube/answer/1311392?hl=en) |
| Três strikes de direitos autorais encerram o canal | Só podcast liberado em `canais/<canal>/podcasts.yaml`, trava em `motor/novo.py` | [Ajuda, strikes](https://support.google.com/youtube/answer/2814000) |
| Os Termos de Serviço do YouTube não autorizam baixar vídeo com ferramenta de fora | A entrada é a URL do YouTube, por decisão do dono do projeto. O risco fica menor cortando só podcast que libera corte | Termos de Serviço do YouTube |

## Embalagem

| Campo | Regra | Onde trava | Fonte |
| --- | --- | --- | --- |
| Título | até 100 caracteres, sem < e >. Mirar 50 a 60, palavra-chave nos primeiros 40 | `cortes.py` | [Ajuda](https://support.google.com/youtube/answer/57407) |
| Descrição | até 5.000 caracteres, sem < e >. Promessa nos primeiros 150 | `cortes.py`, `seo.py` | [Ajuda](https://support.google.com/youtube/answer/57407) |
| Capítulos | primeiro em 0:00, no mínimo 3, cada um com 10 s ou mais | `cortes.py` | [Ajuda](https://support.google.com/youtube/answer/9884579) |
| Hashtags | 3 a 5. As 3 primeiras aparecem acima do título, mais de 60 anula todas | `cortes.py` | [Ajuda](https://support.google.com/youtube/answer/6390658) |
| Tags | papel pequeno na busca. 5 a 15, até 500 caracteres | `cortes.py` | [Ajuda](https://support.google.com/youtube/answer/146402) |
| Thumb do horizontal | 1280 x 720, JPG abaixo de 2 MB | `artes.py` | [Ajuda](https://support.google.com/youtube/answer/72431) |
| Thumb do Short | upload próprio só para canal do Programa de Parcerias (anúncio de 24/07/2026). Antes, um dos 3 quadros sugeridos | `/postar` | [YouTube Blog](https://blog.youtube/news-and-events/youtube-studio-custom-thumbnail-updates/) |
| Teste de título e thumb | até 3 variantes, só vídeo longo, no Studio desktop | 3 títulos e 3 thumbs por horizontal | [Ajuda](https://support.google.com/youtube/answer/13861714) |
| Related video do Short | único link clicável num Short, apontar para o horizontal do mesmo assunto | `/postar` | [YouTube Blog](https://blog.youtube/creator-and-artist-stories/youtube-related-videos-traffic-guide/) |
| Título enganoso | proibido pela política de spam | promessa que o corte cumpre (regra do /cortes) | [Ajuda](https://support.google.com/youtube/answer/2801973) |

## Técnico

- Volume em −14 LUFS integrados, pico de −1,5 dBTP (`renderizar.py`, duas passadas do loudnorm).
- Vídeo H.264 high, 30 fps, 12 Mbps (acima dos 8 Mbps recomendados para 1080p30), áudio AAC 192 kbps 48 kHz, `+faststart`.
- Short 1080 x 1920. A interface do Short cobre o topo, a base (uns 25%) e a coluna da direita, então gancho e cartela começam a 150 px do topo e a legenda fica a 64% da altura.
- Download em até 1080p. O Short é recortado de dentro do quadro, então resolução menor deixa o rosto mole.

## Programa de Parcerias a partir de 01/02/2027

Canal novo precisa de 1.000 inscritos e 8.000 horas em 365 dias, ou 20 milhões de views de Shorts em 90 dias ([YouTube Blog, 10/08/2026](https://blog.youtube/news-and-events/youtube-partner-program-updates-2027-new-opportunities-earn/)). Por isso os cortes horizontais (tempo de exibição) têm o mesmo peso que os Shorts (alcance).
