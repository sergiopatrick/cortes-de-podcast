"""Caminhos, ffmpeg e utilidades compartilhadas por todo o motor."""
import json
import os
import shutil
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
BIN = RAIZ / "bin"
CANAIS = RAIZ / "canais"
EPISODIOS = RAIZ / "episodios"
TEMPLATES = RAIZ / "templates"
MODELOS = RAIZ / "modelos"
FFMPEG = str(BIN / "ffmpeg")
FFPROBE = str(BIN / "ffprobe")
NODE = os.environ.get("NODE") or next((str(c) for c in (Path.home() / ".local" / "bin" / "node",) if c.exists()), None) or shutil.which("node") or "node"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
os.environ["PATH"] = f"{BIN}:{os.environ['PATH']}"


def rodar(cmd, silencioso=True):
    """Roda um comando e mostra o fim do erro se falhar."""
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write((r.stderr or r.stdout)[-3000:])
        raise RuntimeError(f"falhou: {' '.join(map(str, cmd[:4]))} ...")
    return r.stdout if silencioso else r


def ffmpeg(*args):
    return rodar([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *map(str, args)])


def sondar(video):
    """Largura, altura, fps e duração de um vídeo."""
    out = rodar([FFPROBE, "-v", "error", "-select_streams", "v:0", "-show_entries",
                 "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(video)])
    d = json.loads(out)
    s = d["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return {"largura": int(s["width"]), "altura": int(s["height"]),
            "fps": float(num) / float(den or 1), "duracao": float(d["format"]["duration"])}


def ler_json(caminho):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def gravar_json(caminho, dados):
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    Path(caminho).write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")


def ler_yaml(caminho):
    return yaml.safe_load(Path(caminho).read_text(encoding="utf-8")) or {}


def gravar_yaml(caminho, dados):
    Path(caminho).parent.mkdir(parents=True, exist_ok=True)
    Path(caminho).write_text(yaml.safe_dump(dados, allow_unicode=True, sort_keys=False), encoding="utf-8")


def slug(texto, limite=60):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:limite].strip("-") or "sem-nome"


def nome_pasta(texto, limite=80):
    """Nome legível para pasta, sem caracteres que o macOS ou o git estranham."""
    t = re.sub(r'[/\\:*?"<>|]+', " ", texto)
    return re.sub(r"\s+", " ", t).strip()[:limite].rstrip(" .")


def mmss(t):
    t = int(round(t))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def ler_tempo(v):
    """Aceita 83.5, "83.5", "1:23", "1:23.5" ou "1:02:03" e devolve segundos."""
    if isinstance(v, (int, float)):
        return float(v)
    partes = [float(p) for p in str(v).strip().split(":")]
    s = 0.0
    for p in partes:
        s = s * 60 + p
    return s


def pasta_episodio(arg=None):
    arg = arg or (sys.argv[1] if len(sys.argv) > 1 else None)
    if not arg:
        sys.exit('informe a pasta do episódio, ex. "episodios/meu-canal/01 - Convidado"')
    p = Path(arg)
    p = p if p.is_absolute() else (RAIZ / p)
    if not p.exists():
        sys.exit(f"pasta não encontrada: {p}")
    return p.resolve()


def ler_episodio(ep):
    return ler_yaml(ep / "episodio.yaml")


def video_origem(ep):
    cfg = ler_episodio(ep)
    v = Path(cfg["arquivo"])
    return v if v.is_absolute() else (ep / v)


def carregar_palavras(ep):
    """palavras.json com as correções do episodio.yaml, preservando a pontuação em volta.
    Chave de uma palavra troca a palavra inteira ({"Iá": "IA"}). Chave de várias palavras troca a
    sequência só quando ela aparece junta ({"Cloud Code": "Claude Code"}), palavra por palavra."""
    palavras = ler_json(ep / "transcricao" / "palavras.json")
    corr = ler_episodio(ep).get("correcoes") or {}
    if not corr:
        return palavras
    nucleo = re.compile(r"^([^\w]*)(.*?)([^\w]*)$")

    def partes(w):
        m = nucleo.match(w)
        return m.group(1), m.group(2), m.group(3)

    multi = [(k.split(), v.split()) for k, v in corr.items() if " " in k.strip()]
    for chave, troca in sorted(multi, key=lambda kv: -len(kv[0])):
        n = len(chave)
        for i in range(len(palavras) - n + 1):
            nucleos = [partes(palavras[i + j]["w"])[1] for j in range(n)]
            if [x.lower() for x in nucleos] == [c.lower() for c in chave]:
                for j in range(n):
                    a, _, z = partes(palavras[i + j]["w"])
                    novo = troca[j] if j < len(troca) else ""
                    palavras[i + j]["w"] = a + novo + z
    simples = {k: v for k, v in corr.items() if " " not in k.strip()}
    for w in palavras:
        a, miolo, z = partes(w["w"])
        if miolo in simples:
            w["w"] = a + simples[miolo] + z
    return palavras
