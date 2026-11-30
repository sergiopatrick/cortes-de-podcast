"""Radar diário de oportunidades de corte.

Para cada canal, lê as fontes liberadas em canais/<canal>/podcasts.yaml, olha os episódios recentes de
cada fonte no YouTube e separa os que combinam com o nicho do canal (palavras do canal.yaml em
radar.palavras, buscadas no título, na descrição e nos capítulos). Episódio já cortado sai da lista.
Episódio com menos de 24 h fica marcado como espera (regra do Inteligência Ltda e do Podpah).

Saída em radar/
  radar/<canal>.md e .json   oportunidades do canal, da mais forte para a mais fraca, com os capítulos que bateram
  radar/AAAA-MM-DD.md        resumo do dia de todos os canais e das fontes que ainda pedem autorização

Coleta devagar, uma página do YouTube a cada 7 s, e para no primeiro erro de limite.
Dados de cada vídeo ficam em .trabalho/radar/ para não buscar de novo.

uso
  .venv/bin/python -m ferramentas.radar                 todos os canais
  .venv/bin/python -m ferramentas.radar meu-canal       um canal
  .venv/bin/python -m ferramentas.radar --por-fonte 12  quantos episódios recentes olhar por fonte
"""
import argparse
import json
import re
import subprocess
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

from motor.baixar import _base
from motor.comum import CANAIS, EPISODIOS, RAIZ, ler_yaml

LIBERADAS = {"por escrito", "politica publica", "declarada"}
SAIDA = RAIZ / "radar"
CACHE = RAIZ / ".trabalho" / "radar"
PAUSA = 7
# canal do YouTube das fontes que ainda não têm canal_youtube no podcasts.yaml
CANAL_YT = {
    "Flow Podcast": "https://www.youtube.com/@FlowPodcast",
    "Inteligência Ltda": "https://www.youtube.com/@InteligenciaLtda",
    "Podpah": "https://www.youtube.com/@podpah",
}
# palavras do nicho para canal que ainda não tem radar.palavras no canal.yaml
PALAVRAS_PADRAO = {
    "exemplo-tecnologia": ["ia", "inteligencia artificial", "tecnologia", "programacao", "programador", "chatgpt", "openai",
                     "nvidia", "robo", "robos", "computador", "internet", "hacker", "startup", "software", "chip",
                     "ciencia", "algoritmo", "big tech", "elon musk", "apple", "google"],
}
_ultima = [0.0]


class Limite(Exception):
    pass


def _norm(t):
    t = unicodedata.normalize("NFKD", str(t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _yt(args):
    espera = PAUSA - (time.time() - _ultima[0])
    if espera > 0:
        time.sleep(espera)
    r = subprocess.run(_base()[:3] + args, capture_output=True, text=True)
    _ultima[0] = time.time()
    if "429" in r.stderr or "Too Many Requests" in r.stderr:
        raise Limite(r.stderr[-300:])
    return r


def recentes(url_canal, n):
    out = []
    for aba in ("streams", "videos"):
        r = _yt(["--flat-playlist", "-J", "--playlist-end", str(n), f"{url_canal.rstrip('/')}/{aba}"])
        if r.returncode != 0:
            continue
        for e in json.loads(r.stdout).get("entries") or []:
            if e.get("live_status") in ("is_live", "is_upcoming"):
                continue
            if (e.get("duration") or 0) < 20 * 60:
                continue  # corte, trailer ou short do próprio canal
            out.append({"id": e["id"], "titulo": e.get("title", ""), "duracao": e.get("duration"),
                        "views": e.get("view_count") or 0})
    vistos, unicos = set(), []
    for e in out:
        if e["id"] not in vistos:
            vistos.add(e["id"])
            unicos.append(e)
    return unicos


def detalhes(vid):
    CACHE.mkdir(parents=True, exist_ok=True)
    arq = CACHE / f"{vid}.json"
    if arq.exists():
        return json.loads(arq.read_text())
    r = _yt(["-J", "--skip-download", "--no-playlist", f"https://www.youtube.com/watch?v={vid}"])
    if r.returncode != 0:
        return None
    d = json.loads(r.stdout)
    info = {"id": vid, "titulo": d.get("title", ""), "descricao": (d.get("description") or "")[:4000],
            "publicado_em": d.get("upload_date") or "", "timestamp": d.get("release_timestamp") or d.get("timestamp"),
            "views": d.get("view_count") or 0, "duracao": d.get("duration"),
            "capitulos": [{"em": int(c["start_time"]), "titulo": c["title"]} for c in (d.get("chapters") or [])]}
    arq.write_text(json.dumps(info, ensure_ascii=False))
    return info


def ja_cortados(canal):
    ids = set()
    for info in (EPISODIOS / canal).glob("*/origem/info.json"):
        try:
            ids.add(json.loads(info.read_text()).get("id"))
        except (ValueError, OSError):
            pass
    return ids


def _hms(s):
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}"


def pontuar(info, palavras):
    texto = _norm(info["titulo"] + " " + info["descricao"])
    achadas = sorted({p for p in palavras if re.search(rf"\b{re.escape(_norm(p))}\b", texto)})
    caps = [c for c in info["capitulos"] if any(re.search(rf"\b{re.escape(_norm(p))}\b", _norm(c["titulo"])) for p in palavras)]
    no_titulo = sum(1 for p in palavras if re.search(rf"\b{re.escape(_norm(p))}\b", _norm(info["titulo"])))
    pontos = 3 * no_titulo + len(achadas) + 2 * len(caps)
    return pontos, achadas, caps


def fontes(canal):
    regs = ler_yaml(CANAIS / canal / "podcasts.yaml").get("podcasts", [])
    lib, pend = [], []
    for r in regs:
        url = r.get("canal_youtube") or CANAL_YT.get(r["nome"])
        (lib if r.get("autorizacao") in LIBERADAS else pend).append({**r, "canal_youtube": url})
    return lib, pend


def radar(canais, por_fonte):
    agora = datetime.now()
    resumo, cache_fonte = {}, {}
    try:
        for canal in canais:
            cfg = ler_yaml(CANAIS / canal / "canal.yaml") if (CANAIS / canal / "canal.yaml").exists() else {}
            palavras = cfg.get("radar", {}).get("palavras") or PALAVRAS_PADRAO.get(canal, [])
            lib, pend = fontes(canal)
            feitos = ja_cortados(canal)
            ops = []
            for f in lib:
                url = f["canal_youtube"]
                if not url or "youtube.com" not in url:
                    continue
                if url not in cache_fonte:
                    cache_fonte[url] = recentes(url, por_fonte)
                for e in cache_fonte[url]:
                    if e["id"] in feitos:
                        continue
                    info = detalhes(e["id"])
                    if not info:
                        continue
                    pontos, achadas, caps = pontuar(info, palavras)
                    if pontos < 3:
                        continue  # uma palavra solta na descrição não faz o episódio ser do nicho
                    pub = info.get("timestamp")
                    espera = bool(pub and agora - datetime.fromtimestamp(pub) < timedelta(hours=24))
                    ops.append({"fonte": f["nome"], "url": f"https://www.youtube.com/watch?v={e['id']}", **info,
                                "pontos": pontos + min(info["views"] // 200000, 5), "palavras": achadas,
                                "capitulos_no_nicho": caps, "espera_24h": espera})
            ops.sort(key=lambda o: -o["pontos"])
            resumo[canal] = {"oportunidades": ops, "pendentes": pend, "liberadas": [f["nome"] for f in lib]}
            gravar_canal(canal, resumo[canal], agora)
    except Limite as erro:
        print(f"parei no limite do YouTube, sem insistir. {erro}")
    gravar_dia(resumo, agora)
    return resumo


def gravar_canal(canal, r, agora):
    SAIDA.mkdir(exist_ok=True)
    (SAIDA / f"{canal}.json").write_text(json.dumps({"gerado_em": agora.isoformat(timespec="minutes"), **r},
                                                    ensure_ascii=False, indent=1))
    nome = ler_yaml(CANAIS / canal / "marca.yaml").get("canal", {}).get("nome", canal)
    ls = [f"# Radar do {nome}", "", f"Atualizado em {agora:%d/%m/%Y %H:%M}.", ""]
    ls.append(f"Fontes liberadas {', '.join(r['liberadas']) or 'nenhuma ainda'}.")
    ls.append("")
    if not r["oportunidades"]:
        ls.append("Nenhum episódio novo das fontes liberadas bateu com o nicho.")
    for o in r["oportunidades"][:15]:
        data = f"{o['publicado_em'][6:8]}/{o['publicado_em'][4:6]}" if o.get("publicado_em") else "sem data"
        ls.append(f"## {o['titulo']}")
        ls.append("")
        ls.append(f"{o['fonte']}, {data}, {o['views']:,} views, {_hms(o['duracao'] or 0)}. Força {o['pontos']}."
                  .replace(",", "."))
        ls.append("")
        ls.append(f"Link {o['url']}")
        if o["espera_24h"]:
            ls.append("")
            ls.append("Ainda dentro das 24 h, esperar para cortar.")
        if o["palavras"]:
            ls.append("")
            ls.append(f"Bateu com {', '.join(o['palavras'])}.")
        for c in o["capitulos_no_nicho"][:8]:
            ls.append(f"- {_hms(c['em'])} {c['titulo']}")
        ls.append("")
    if r["pendentes"]:
        ls += ["## Fontes que ainda pedem autorização", ""]
        ls += [f"- {p['nome']}, {p.get('observacao', '')}" for p in r["pendentes"]]
    (SAIDA / f"{canal}.md").write_text("\n".join(ls) + "\n")


def gravar_dia(resumo, agora):
    SAIDA.mkdir(exist_ok=True)
    ls = [f"# Radar de {agora:%d/%m/%Y}", ""]
    for canal, r in resumo.items():
        top = [o for o in r["oportunidades"] if not o["espera_24h"]][:3]
        ls.append(f"## {canal}")
        ls.append("")
        ls.append(f"{len(r['oportunidades'])} oportunidades, {len(r['pendentes'])} fontes esperando autorização.")
        for o in top:
            ls.append(f"- {o['titulo']} ({o['fonte']}) {o['url']}")
        ls.append("")
    (SAIDA / f"{agora:%Y-%m-%d}.md").write_text("\n".join(ls))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("canais", nargs="*")
    ap.add_argument("--por-fonte", type=int, default=12)
    a = ap.parse_args()
    todos = sorted(p.name for p in CANAIS.iterdir() if (p / "podcasts.yaml").exists() and p.name != "teste")
    radar(a.canais or todos, a.por_fonte)
    print(SAIDA)
