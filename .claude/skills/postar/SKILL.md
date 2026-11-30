---
name: postar
description: Sobe e agenda no YouTube Studio, pelo Chrome da pessoa, os cortes aprovados na página de revisão, e depois fixa o comentário dos que já foram ao ar. Use com "/postar", "agenda os cortes", "sobe o lote".
---

# /postar, do lote aprovado ao YouTube agendado

Eu opero o YouTube Studio no Chrome da pessoa (Claude in Chrome), com o canal já logado. Postar é publicar em nome dela, então segue estas travas sem exceção.

## Travas

1. Só sobe o que está `aprovado` no `canais/<canal>/agenda.csv` (vem da página de revisão).
2. Antes de começar, mostre no chat a lista do lote (título, formato, data e hora) e peça o OK explícito. O OK vale só para aquele lote.
   Exceção do piloto automático. Se o `canais/<canal>/canal.yaml` tem `piloto.postar_sozinho: true` e a execução veio de uma rotina agendada, o OK já foi dado pela pessoa ao ligar o piloto. Suba sem perguntar e mande a lista no relatório final. As travas 3 a 6 continuam valendo.
3. Confira no Studio que o canal aberto é o canal certo (nome e @ no canto) antes do primeiro upload.
4. Se a etapa Verificações do Studio apontar reivindicação de direitos autorais, pare aquele corte, não agende, marque `falhou` e avise. Short acima de 1 min com reivindicação é bloqueado no mundo todo, e por isso os nossos têm até 60 s.
5. Nunca mude configuração do canal, nunca apague vídeo, nunca aceite termos novos. Se o Studio pedir algo assim, pare e pergunte.
6. Nada de senha ou código de verificação. Se pedir login, a pessoa faz.

## Lista do lote

```bash
.venv/bin/python -m motor.postagem lista <canal>
```
Traz, por corte, os campos finais (título e descrição revisados, tags, thumb escolhida), os caminhos do vídeo, da legenda e da thumb, a data, a hora e o tamanho do arquivo.

## Passo a passo no Studio (desktop), um corte por vez

Tire print antes de cada clique por coordenada. Prefira `find` e `read_page` para achar campos.

1. studio.youtube.com, botão **Criar**, **Enviar vídeos**.
2. O `file_upload` do Claude in Chrome trava acima de 10 MB por chamada, e todo vídeo passa disso. O envio é pelo roteiro `motor/studio_envio.js`, que faz os passos 2 a 7 abaixo.
   - Monte `<episódio>/para-subir/` com os vídeos (hard link de `publicar/video.mp4`), `thumbs/<id>.jpg` e `envio.json` (id, arquivo, título, descrição, tags, data, hora, thumb) na ordem do calendário.
   - Suba `.venv/bin/python -m motor.servir_envio "<episódio>/para-subir"` em segundo plano. Ele só responde ao studio.youtube.com, em 127.0.0.1:8777.
   - Cole o `studio_envio.js` com o `javascript_tool`. Depois, por corte, `await __fazer('<id>')` e `await __esperarEConfirmar('<id>', 35000)`. O Chrome corta cada chamada em 45 s, então arquivo grande pede algumas chamadas de espera.
   - Canal novo tem **limite de 10 envios por dia**. No 11º o Studio mostra "O limite diário de envios foi alcançado". Pare, feche o diálogo (o vídeo não chega a ser criado) e retome 24 h depois do primeiro envio do dia. A outra saída é a verificação única de recursos avançados, que é decisão do dono do canal.
   - Ordem de envio é a do calendário, para o que publica antes subir antes.
3. **Detalhes**
   - Título e descrição nos dois campos de texto (são editáveis por conteúdo, não por `value`). Limpe o que o Studio preencheu com o nome do arquivo.
   - Thumbnail (só horizontal e temático, e Short apenas se o canal estiver no Programa de Parcerias): **Fazer upload do arquivo** com `file_upload`. Short sem esse recurso usa um dos três quadros sugeridos; escolha o mais forte.
   - Playlist, se houver.
   - Público: **Não, não é conteúdo para crianças**.
   - **Mostrar mais**: tags (separadas por vírgula), idioma do vídeo, legenda (enviar o `legenda.srt` em Idioma e legendas), categoria.
   - Short: campo de vídeo relacionado, apontando para o corte horizontal do mesmo assunto quando ele já existir. Se o campo não aparecer no desktop, registre e siga.
4. **Elementos do vídeo**: no horizontal, tela final com o vídeo mais recente e o botão de inscrição. No Short, pule.
5. **Verificações**: espere terminar. Reivindicação de direitos é a trava 4.
6. **Visibilidade**: **Programar**, data e hora do lote, fuso de Brasília. Clique **Programar**.
7. Copie o link do vídeo que o diálogo mostra e registre:
   ```bash
   .venv/bin/python -m motor.postagem marcar <canal> "<chave>" agendado "<link>"
   ```
8. Feche o diálogo e confira na lista de Conteúdo que o vídeo aparece como Programado na data certa.

Ao fim do lote, mande um resumo com o link de cada corte e a data de cada um, e o que falhou.

## Passada diária, comentário fixado

Para os cortes com status `agendado` cuja data já passou: abra o vídeo no YouTube, comente com o texto de `comentario` do pacote, fixe o comentário (menu do comentário, **Fixar**), e marque `comentario_fixado`. Uma rotina agendada pode fazer isso, mas a primeira execução é sempre com a pessoa presente.
