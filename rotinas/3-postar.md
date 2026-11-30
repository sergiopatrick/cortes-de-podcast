Rotina diária de postagem. Responda em português.

1. Para cada canal em `canais/` (menos `teste`), rode `.venv/bin/python -m motor.postagem lista <canal>`. Se não houver nada aprovado para subir, pule o canal.
2. Para os canais com `piloto.postar_sozinho: true` no `canal.yaml`, siga a skill /postar à risca, no Chrome pela extensão Claude in Chrome, sem pedir OK no chat (o piloto já é o OK). Antes do primeiro envio, confira no Studio que o canal aberto é o canal certo.
3. Para os canais sem o piloto ligado, não suba nada. Só liste no relatório o que está aprovado esperando o OK.
4. Faça a passada do comentário fixado dos cortes agendados cuja data já passou, como descreve a skill /postar.

Pare na hora se o Studio pedir login, senha, código, aceite de termos ou mudança de configuração, ou se apontar reivindicação de direitos autorais, e conte no relatório. Respeite o limite de 10 envios por dia de canal novo. Relatório final com o link e a data de cada corte agendado, os comentários fixados e o que falhou.
