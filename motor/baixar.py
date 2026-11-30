"""Baixa o episódio a partir da URL do YouTube, com yt-dlp, e guarda os dados do vídeo original.

Vídeo em até 1080p (o Short é recortado de dentro do quadro, então 1080p é o mínimo para não
ficar mole) em mp4 com áudio m4a. Título, canal, data, descrição e capítulos do original vão
para origem/info.json e ajudam a escolher os cortes e a dar o crédito certo.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

from .comum import BIN, NODE, RAIZ

YTDLP = str(RAIZ / ".venv" / "bin" / "yt-dlp")
FORMATO = "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b"


def _base():
    return [YTDLP, "--js-runtimes", f"node:{NODE}", "--no-playlist", "--ffmpeg-location", str(BIN)]


def eh_url(texto):
    return str(texto).startswith(("http://", "https://", "www.", "youtu"))


def info(url):
    """Dados do vídeo sem baixar."""
    r = subprocess.run(_base() + ["-J", "--skip-download", url], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"não consegui ler o vídeo: {r.stderr.strip()[-600:]}")
    d = json.loads(r.stdout)
    return {
        "titulo": d.get("title", ""), "canal": d.get("channel") or d.get("uploader", ""),
        "url": d.get("webpage_url", url), "id": d.get("id", ""), "duracao": d.get("duration"),
        "publicado_em": d.get("upload_date", ""), "descricao": d.get("description", ""),
        "capitulos": [{"em": round(c["start_time"], 1), "titulo": c["title"]} for c in (d.get("chapters") or [])],
        "altura_max": max([f.get("height") or 0 for f in d.get("formats", [])] or [0]),
    }


def baixar(url, pasta):
    """Baixa para <pasta>/video.mp4 e mostra o progresso. Devolve o caminho."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / "video.mp4"
    cmd = _base() + ["-f", FORMATO, "--merge-output-format", "mp4", "-o", str(pasta / "video.%(ext)s"),
                     "--newline", "--progress-template", "download:%(progress._percent_str)s %(progress._eta_str)s", url]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) as p:
        ultimo = -10.0
        for linha in p.stdout:
            linha = linha.strip()
            if linha.endswith("%") or "%" in linha.split(" ")[0]:
                try:
                    pct = float(linha.split("%")[0])
                except ValueError:
                    continue
                if pct < ultimo:
                    ultimo = -10.0  # começou o próximo arquivo (áudio depois do vídeo)
                if pct - ultimo >= 10:
                    print(f"baixando {pct:5.1f}%", flush=True)
                    ultimo = pct
            elif "ERROR" in linha:
                print(linha, file=sys.stderr)
    if p.returncode != 0 or not destino.exists():
        raise SystemExit("o download falhou, veja a mensagem acima")
    return destino


if __name__ == "__main__":
    print(json.dumps(info(sys.argv[1]), ensure_ascii=False, indent=2)[:3000])
