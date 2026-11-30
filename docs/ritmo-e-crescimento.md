# Ritmo de postagem e crescimento dos canais

Atualizado em 29/11/2026.

Todos os canais seguem a mesma recorrência, para a operação ser uma só e o estoque ser medido do mesmo jeito. O ritmo fica em `canais/<canal>/canal.yaml`, em `ritmo`, e a agenda (`motor/agenda.py`) encaixa os cortes aprovados nos horários livres.

## O que os dados dizem

- O maior estudo público, da vidIQ com 10,2 milhões de canais, mostra crescimento mediano de inscritos maior a cada faixa de frequência, de 1 a 3 vídeos por mês até mais de 12 ([vidIQ, julho de 2026](https://vidiq.com/research/youtube-upload-frequency-study/)). É correlação, não prova que postar mais faz crescer.
- O estudo da Metricool com 799 mil vídeos aponta que Shorts ajudam os vídeos longos do canal, mas o ganho some acima de uns 35 Shorts por mês ([Metricool, 2026](https://metricool.com/youtube-trends/)).
- O YouTube pede uma frequência que se sustente no longo prazo, sem dizer um número ([Ajuda do YouTube](https://support.google.com/youtube/answer/13616979)).
- Ninguém publicou estudo que compare Shorts diários com Shorts semanais para canal novo. Por isso o plano sobe o volume em degraus e só sobe quando o canal responde.

## Plano em degraus, igual para os quatro canais

| Fase | Quando | Shorts por dia | Horizontais por dia | Por canal na semana |
|---|---|---|---|---|
| 1 | primeiras 4 semanas | 2 (12:30 e 19:30) | 1 (18:00) | 14 Shorts e 7 horizontais |
| 2 | depois de 4 semanas, se passar no critério | 3 (12:30, 19:30 e 21:30) | 1 (18:00) | 21 Shorts e 7 horizontais |
| 3 | depois de mais 4 semanas, se passar de novo | 4 (09:00, 12:30, 19:30 e 21:30) | 1 (18:00) | 28 Shorts e 7 horizontais |

Já na fase 1 o canal passa dos 35 Shorts por mês em que a Metricool viu sumir o ganho nos vídeos longos. Então o volume de Shorts se paga pelo alcance e pelos inscritos que os próprios Shorts trazem, e é isso que o critério abaixo mede antes de cada degrau.

**Critério para subir de fase.** Estoque agendado de 7 dias ou mais em todo momento. Média de views por Short das duas últimas semanas igual ou maior que a das duas anteriores. Nenhuma reivindicação de Content ID nem aviso de diretriz no período.

**Critério para descer.** Views por Short caindo mais de 30% por duas semanas seguidas, ou estoque abaixo de 3 dias. Descer um degrau é melhor que deixar buraco na agenda.

## Estoque e rotina

- **Estoque mínimo de 7 dias** em cada canal. Na fase 1 isso são 21 cortes por canal, o que um episódio bom de 2 a 4 horas costuma render (um episódio de 4 horas rendeu 20 no teste).
- **Radar diário** (`.venv/bin/python -m ferramentas.radar`) lista os episódios novos das fontes liberadas que combinam com o nicho de cada canal, com os capítulos que bateram, e grava em `radar/`. É a lista de onde sai o próximo episódio a cortar.
- **Corte duas vezes por semana por canal**, sempre a partir do topo do radar, respeitando as 24 horas depois do episódio quando a fonte pede.
- **Fonte só entra com liberação.** Canal sem fonte liberada não tem estoque, então pedir autorização é parte da rotina, não tarefa avulsa.

## Volume total

Com os quatro canais na fase 1 são 84 cortes por semana, uns 4 episódios cortados por semana. Na fase 3 sobe para 140. A revisão na página continua obrigatória para tudo, então o gargalo real é o tempo de revisão, e o degrau só sobe se a revisão couber na semana.
