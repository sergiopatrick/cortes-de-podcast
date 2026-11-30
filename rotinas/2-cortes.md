Rotina de cortes. Responda em português.

1. Para cada canal em `canais/` (menos `teste`), veja na `canais/<canal>/agenda.csv` quantos dias de cortes aprovados ou agendados ainda faltam publicar. Se o canal já tem 7 dias ou mais de estoque, pule esse canal.
2. Para cada canal que precisa de estoque, abra `radar/<canal>.md` e pegue a oportunidade mais forte que já passou das 24 h e ainda não foi cortada. Se o radar estiver vazio ou com mais de 2 dias, rode `.venv/bin/python -m ferramentas.radar <canal>` antes.
3. Rode o fluxo do /cortes com essa URL, do começo ao fim, seguindo a skill à risca (download e transcrição em segundo plano, leitura inteira, cartelas com fonte, render e conferência dos quadros).
4. No fim
   - se `canais/<canal>/canal.yaml` tem `piloto.aprovar_sozinho: true`, rode `.venv/bin/python -m motor.revisao "<episódio>" --aprovar-tudo` e depois `.venv/bin/python -m motor.limpar "<episódio>"`;
   - senão, deixe o lote pronto para revisão e avise no relatório o comando da página de revisão.

Nunca corte fonte que não está liberada no `podcasts.yaml`. Não abra o Chrome e não publique nada nesta rotina. Relatório final curto, por canal, com o episódio escolhido, quantos Shorts e horizontais saíram, o que foi aprovado e qualquer erro.
