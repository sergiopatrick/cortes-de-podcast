#!/bin/zsh
# Rotina diária dos canais. Radar das fontes liberadas de todos os canais.
# uso: ferramentas/rotina_diaria.sh
cd "$(dirname "$0")/.."
.venv/bin/python -m ferramentas.radar
