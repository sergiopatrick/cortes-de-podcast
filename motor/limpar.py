"""Apaga os arquivos intermediários pesados de um episódio, depois que o lote foi revisado.

Fica tudo que vai para o YouTube (publicar/), o resumo e a análise de cada corte, a transcrição e
o vídeo original. Sai o bruto de cada corte (vídeo sem compressão, uns 400 MB por minuto de corte),
os quadros de legenda e os quadros de thumb. Para renderizar de novo, o motor recria tudo.

uso: .venv/bin/python -m motor.limpar "episodios/<canal>/<NN - Título>" [--tambem-original]
"""
import argparse
import shutil

from .comum import pasta_episodio


def tamanho(p):
    return sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.exists() else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("--tambem-original", action="store_true", help="apaga também o vídeo baixado do YouTube")
    a = ap.parse_args()
    ep = pasta_episodio(a.episodio)
    antes = tamanho(ep)
    for render in (ep / "cortes").glob("*/render"):
        for f in list(render.glob("bruto.*")) + list(render.glob("*-quadro.jpg")) + list(render.glob("*.foto.jpg")):
            f.unlink()
        for pasta in ("artes", "artes-thumb"):
            shutil.rmtree(render / pasta, ignore_errors=True)
    (ep / "trabalho" / "audio.wav").unlink(missing_ok=True)
    if a.tambem_original:
        (ep / "origem" / "video.mp4").unlink(missing_ok=True)
    depois = tamanho(ep)
    print(f"{(antes - depois) / 1e9:.1f} GB liberados, o episódio ocupa {depois / 1e9:.1f} GB")


if __name__ == "__main__":
    main()
