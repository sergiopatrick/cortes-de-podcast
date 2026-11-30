---
name: onboarding
description: Onboarding da identidade visual de um canal de cortes (cores, fontes, logo, referências, tom), com prévia de três direções A, B e C aplicadas a Short, cartela, legenda e thumb. Use na primeira vez que alguém usa o repositório, quando cria um canal novo ou quando pede para mudar o visual, ou com "/onboarding".
---

# /onboarding, a marca do canal

Uma conversa de uns 10 minutos. Tudo que o sistema desenha depois (legenda, gancho, cartela, thumb) sai da marca que sai daqui. Pergunte uma coisa de cada vez, em tom de conversa, e ofereça opções quando a pessoa não souber.

## Perguntas, em ordem

1. **Canal.** Nome, @ pretendido, idioma, nicho, e quais podcasts vão ser cortados.
2. **Direitos.** Para cada podcast (canal do YouTube que vai ser cortado), como está a autorização: o podcast libera cortes publicamente, ou a pessoa tem o OK por escrito, ou ainda não pediu. Registre em `canais/<canal>/podcasts.yaml` com `nome` (igual ao nome do canal no YouTube), `autorizacao`, `comprovante`, `credito` (texto que aparece no corte), `link_obrigatorio` e `divisao_de_receita`. Podcast sem autorização fica como `pendente` e o `motor.novo` não deixa cortar.
3. **Logo.** Peça o arquivo em SVG ou PNG transparente e salve em `canais/<canal>/logo.png` (ou .svg). Sem logo, proponha um logotipo só de letras com o nome do canal e confirme.
4. **Cores.** Rode `.venv/bin/python -m motor.onboarding paleta <logo ou print de referência>` para tirar as cores dominantes. Proponha fundo, texto, destaque e suave. A marca é validada sozinha: texto sobre fundo contraste 7 ou mais, destaque sobre fundo 3 ou mais, destaque contra vídeo escuro 4,5 ou mais (é a cor da palavra dita na legenda), suave sobre fundo 4,5 ou mais.
5. **Fontes.** Duas do Google Fonts (pacotes @fontsource, livres para uso comercial), uma para título e outra para texto. Peso 500 ou mais, nada fino (a pessoa pode ter dificuldade de leitura com letra fina). Sugestões que funcionam bem em corte: Inter, Manrope, Montserrat, Poppins, Archivo, Sora, Fraunces (título editorial), DM Serif Display (título editorial).
6. **Referências.** Dois ou três canais de cortes que a pessoa admira. Abra no Chrome e observe posição da legenda, cartela e thumb. Use como direção, nunca copie layout, logo ou nome.
7. **Tom.** Como os títulos falam (sério, provocador, didático) e as palavras que o canal não usa. Vai para `tom.descricao` e `tom.palavras_proibidas`, que a validação dos cortes respeita.
8. **Radar.** De 15 a 30 palavras do nicho, sem acento, que o radar procura no título, na descrição e nos capítulos dos episódios novos das fontes liberadas. Vão para `canais/<canal>/canal.yaml` em `radar.palavras`. Em cada fonte do `podcasts.yaml`, grave também `canal_youtube` com a URL do canal do podcast (por exemplo https://www.youtube.com/@podcast).
9. **Piloto automático.** Pergunte se a pessoa quer que as rotinas aprovem e publiquem sozinhas. O padrão é não (`piloto.aprovar_sozinho: false` e `piloto.postar_sozinho: false` no `canal.yaml`), e o recomendado é ligar só depois de umas 3 semanas revisando lotes na página.
10. **Ritmo.** Quantos Shorts e horizontais por dia e em que horários. Vai para `canais/<canal>/canal.yaml` em `ritmo` (veja `motor/agenda.py`, RITMO_PADRAO).

## Prévia A, B e C

Escreva `canais/<canal>/onboarding/direcoes.yaml` com `base` (canal, logo, tom) e três `direcoes` bem diferentes entre si (por exemplo uma escura com destaque quente, uma editorial com serifa no título, uma clara). Se a pessoa já mandou um episódio, use um quadro dele (`bin/ffmpeg -ss 600 -i <video> -frames:v 1 quadro.jpg`). Depois:

```bash
.venv/bin/python -m motor.onboarding previa <canal> canais/<canal>/onboarding/direcoes.yaml --quadro quadro.jpg
```
Saem `direcao-A.jpg`, `direcao-B.jpg`, `direcao-C.jpg` e `direcoes.jpg` (as três juntas) em `canais/<canal>/onboarding/`. Direção com problema de contraste aparece com o aviso em vermelho. Mostre a folha para a pessoa (SendUserFile) e peça a escolha e os ajustes. Ajuste o yaml e gere de novo até aprovar.

## Aplicar

```bash
.venv/bin/python -m motor.onboarding aplicar <canal> canais/<canal>/onboarding/direcoes.yaml <letra>
```
Grava `canais/<canal>/marca.yaml` e mostra se sobrou algum problema. Para conferir o visual completo depois: `.venv/bin/python -m testes.visual_artes <canal> quadro.jpg`.

Criar a conta e o canal no YouTube é sempre com a pessoa (criação de conta). Eu opero o Studio depois, pelo Chrome.
