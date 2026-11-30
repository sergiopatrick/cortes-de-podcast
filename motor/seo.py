"""Pacote do YouTube de cada corte. Título, descrição com minutagem e crédito, tags, hashtags,
comentário fixado, legenda. As regras de limite vêm de docs/regras-youtube.md e são checadas
também em cortes.py, antes do render.
"""
import re
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from .comum import ler_tempo, mmss
from .transcrever import srt_tempo

CATEGORIA_PADRAO = "Entretenimento"


def limpar(t):
    return (t or "").replace("*", "")


def link_no_minuto(link, segundos):
    """Link do episódio original já no minuto do trecho, quando é YouTube."""
    if not link:
        return ""
    u = urlparse(link)
    if "youtube.com" in u.netloc or "youtu.be" in u.netloc:
        q = parse_qs(u.query)
        q["t"] = [f"{int(segundos)}s"]
        return urlunparse(u._replace(query=urlencode({k: v[0] for k, v in q.items()})))
    return link


def capitulos(c, mapa):
    out = []
    for k, cap in enumerate(c.get("capitulos", [])):
        t = 0.0 if k == 0 else mapa.para_corte(ler_tempo(cap["em"]))
        if t is not None:
            out.append((t, cap["titulo"]))
    return out


def descricao(cfg, c, mapa, cartelas):
    regras = cfg.get("regras_do_podcast", {})
    pessoas = cfg.get("convidados", []) + cfg.get("apresentadores", [])
    convidados = ", ".join(pessoas[:-1]) + (" e " if len(pessoas) > 1 else "") + (pessoas[-1] if pessoas else "")
    blocos = [limpar(c["descricao"]).strip()]
    caps = capitulos(c, mapa) if c["formato"] != "short" else []
    if caps:
        blocos.append("\n".join(f"{mmss(t)} {limpar(tt)}" for t, tt in caps))
    inicio = ler_tempo(c["trechos"][0]["inicio"])
    cred = regras.get("credito") or f"Corte do {cfg['podcast']}"
    linha = f"{cred}. Episódio {cfg['titulo']}" + (f", com {convidados}" if convidados else "") + "."
    link = link_no_minuto(cfg.get("link_original", ""), inicio)
    if link:
        linha += f"\nEpisódio completo, já no minuto deste trecho\n{link}"
    blocos.append(linha)
    fontes = [ca for ca in cartelas if ca.get("fonte")]
    if fontes:
        blocos.append("Fontes das explicações na tela\n" + "\n".join(
            f"{limpar(ca['titulo'])}. {ca['fonte']}" + (f" {ca['fonte_url']}" if ca.get("fonte_url") else "") for ca in fontes))
    blocos.append(" ".join(c["hashtags"]))
    texto = "\n\n".join(b for b in blocos if b)
    return texto.replace("<", "").replace(">", "")[:5000]


def pacote(cfg, m, c, mapa, dur, cartelas, thumbs):
    return {
        "id": c["id"], "formato": c["formato"], "duracao": dur,
        "titulo": limpar(c["titulos"][0]), "titulos_alternativos": [limpar(t) for t in c["titulos"][1:]],
        "descricao": descricao(cfg, c, mapa, cartelas),
        "tags": c["tags"], "hashtags": c["hashtags"], "comentario": c["comentario"],
        "categoria": m.get("canal", {}).get("categoria", CATEGORIA_PADRAO),
        "idioma": m.get("canal", {}).get("idioma", "pt-BR"),
        "publico_infantil": False,
        "playlist": c.get("playlist", ""),
        "related_video": c.get("related_video", ""),
        "gancho": limpar(c.get("gancho", "")), "promessa": c.get("promessa", ""),
        "arquivos": {"video": "video.mp4", "legenda": "legenda.srt", "thumbs": thumbs},
        "podcast": cfg["podcast"], "episodio": cfg["titulo"], "link_original": cfg.get("link_original", ""),
    }


def texto_studio(p):
    """Tudo o que vai para o YouTube Studio, campo por campo, na ordem da tela de upload."""
    sec = [
        ("TÍTULO", p["titulo"]),
        ("TÍTULOS ALTERNATIVOS (teste de título no Studio)", "\n".join(p["titulos_alternativos"])),
        ("DESCRIÇÃO", p["descricao"]),
        ("THUMB", ", ".join(p["arquivos"]["thumbs"]) or "quadro sugerido pelo Studio"),
        ("PLAYLIST", p["playlist"] or "definir na revisão"),
        ("PÚBLICO", "Não, não é conteúdo para crianças"),
        ("TAGS", ", ".join(p["tags"])),
        ("IDIOMA DO VÍDEO", p["idioma"]),
        ("LEGENDA", p["arquivos"]["legenda"]),
        ("CATEGORIA", p["categoria"]),
        ("RELATED VIDEO (Short)", p["related_video"] or ("ligar ao corte horizontal do mesmo assunto" if p["formato"] == "short" else "não se aplica")),
        ("COMENTÁRIO PARA FIXAR (depois de publicado)", p["comentario"]),
    ]
    return "\n\n".join(f"== {k} ==\n{v}" for k, v in sec) + "\n"


def srt_corte(palavras, max_palavras=8):
    blocos, atual = [], []
    for w in palavras:
        if atual and (len(atual) >= max_palavras or w["ini"] - atual[-1]["fim"] > 0.7 or atual[-1]["w"][-1:] in ".?!"):
            blocos.append(atual)
            atual = []
        atual.append(w)
    if atual:
        blocos.append(atual)
    return "\n".join(f"{k}\n{srt_tempo(b[0]['ini'])} --> {srt_tempo(b[-1]['fim'])}\n{' '.join(w['w'] for w in b)}\n"
                     for k, b in enumerate(blocos, 1))

