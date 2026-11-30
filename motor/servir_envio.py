"""Serve os vídeos de um lote só para a página do YouTube Studio, em 127.0.0.1, enquanto dura o envio.

O anexo de arquivo do Claude in Chrome tem limite de 10 MB, e os vídeos passam disso. Com este servidor
a página do Studio busca o arquivo local e entrega ao campo de envio dela. Só responde ao Studio, só
lê arquivos da pasta indicada e só GET.

uso: .venv/bin/python -m motor.servir_envio "<pasta com os vídeos>" [porta]
"""
import sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

ORIGEM = "https://studio.youtube.com"


def handler(pasta):
    pasta = Path(pasta).resolve()

    class H(SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(pasta), **k)

        def log_message(self, *a):
            pass

        def end_headers(self):
            self.send_header("Access-Control-Allow-Origin", ORIGEM)
            self.send_header("Access-Control-Allow-Private-Network", "true")
            self.send_header("Access-Control-Allow-Methods", "GET")
            self.send_header("Vary", "Origin")
            super().end_headers()

        def _permitido(self):
            alvo = (pasta / unquote(urlparse(self.path).path).lstrip("/")).resolve()
            return self.headers.get("Origin") == ORIGEM and alvo.is_relative_to(pasta)

        def do_OPTIONS(self):
            self.send_response(204 if self._permitido() else 403)
            self.end_headers()

        def do_GET(self):
            if not self._permitido():
                self.send_error(403)
                return
            super().do_GET()

        def list_directory(self, path):
            self.send_error(403)

    return H


if __name__ == "__main__":
    porta = int(sys.argv[2]) if len(sys.argv) > 2 else 8777
    ThreadingHTTPServer(("127.0.0.1", porta), handler(sys.argv[1])).serve_forever()
