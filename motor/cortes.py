"""Formato e validação do cortes.json, o arquivo que eu escrevo com o comando /cortes.

Cada corte declara formato, trechos do episódio, embalagem (títulos, gancho, descrição, tags,
hashtags, capítulos, comentário, textos da thumb) e cartelas. A validação roda antes do render e
barra o que fere as regras do documento aprovado e da Ajuda do YouTube.
"""
import os
import re

from .comum import ler_tempo
from .linha import Mapa, pedacos

FORMATOS = {"short", "horizontal", "tematico"}
TIPOS_CARTELA = {"quem_e", "o_que_e", "numero", "contexto", "ponte"}
DURACAO = {"short": (15, 60), "horizontal": (180, 1200), "tematico": (300, 1500)}
if os.environ.get("CORTES_MODO_TESTE"):  # só para o episódio de teste, que é curto
    DURACAO = {**DURACAO, "horizontal": (60, 1200), "tematico": (60, 1500)}


def duracao_corte(c, palavras):
    return Mapa(pedacos(palavras, c["trechos"])).duracao


def validar_corte(c, palavras, marca=None):
    """Lista de problemas do corte. Vazia quando pode ir para o render."""
    e = []
    fmt = c.get("formato")
    cid = c.get("id", "?")
    if fmt not in FORMATOS:
        return [f"{cid}: formato '{fmt}' inválido, use short, horizontal ou tematico"]
    if not c.get("trechos"):
        return [f"{cid}: sem trechos"]
    try:
        mapa = Mapa(pedacos(palavras, c["trechos"]))
    except ValueError as err:
        return [f"{cid}: {err}"]
    d = mapa.duracao
    lo, hi = DURACAO[fmt]
    if not lo <= d <= hi:
        e.append(f"{cid}: {fmt} com {d:.1f} s, precisa ficar entre {lo} e {hi} s")
    if fmt == "short" and d > 60:
        e.append(f"{cid}: Short acima de 60 s é bloqueado no mundo todo se tiver Content ID")
    if fmt == "tematico" and len(c["trechos"]) < 2:
        e.append(f"{cid}: corte temático precisa de pelo menos 2 trechos")

    tits = c.get("titulos", [])
    if len(tits) != 3:
        e.append(f"{cid}: são 3 opções de título, vieram {len(tits)}")
    for t in tits:
        if len(t) > 100:
            e.append(f"{cid}: título com {len(t)} caracteres, limite 100 ({t[:40]}...)")
        if "<" in t or ">" in t:
            e.append(f"{cid}: título não aceita < nem >")
    desc = c.get("descricao", "")
    if len(desc) < 150:
        e.append(f"{cid}: descrição curta ({len(desc)} caracteres), mínimo 150 para a palavra-chave e a promessa")
    if "<" in desc or ">" in desc:
        e.append(f"{cid}: descrição não aceita < nem >")
    hs = c.get("hashtags", [])
    if not 3 <= len(hs) <= 5:
        e.append(f"{cid}: hashtags de 3 a 5, vieram {len(hs)}")
    if any(not h.startswith("#") or " " in h for h in hs):
        e.append(f"{cid}: hashtag começa com # e não tem espaço")
    tags = c.get("tags", [])
    if not 5 <= len(tags) <= 15:
        e.append(f"{cid}: tags de 5 a 15, vieram {len(tags)}")
    if sum(len(t) + 1 for t in tags) > 480:
        e.append(f"{cid}: tags passam de 500 caracteres somadas")
    if not c.get("comentario"):
        e.append(f"{cid}: falta o comentário para fixar")
    if fmt == "short" and not c.get("gancho"):
        e.append(f"{cid}: Short precisa de gancho")
    if len(c.get("thumb_textos", [])) < (3 if fmt != "short" else 1):
        e.append(f"{cid}: textos da thumb, 3 no horizontal e 1 no Short")
    estilos_ok = {"manchete", "prova", "numero"}
    for sp in c.get("thumbs", []):
        if sp.get("estilo", "manchete") not in estilos_ok:
            e.append(f"{cid}: estilo de thumb '{sp.get('estilo')}' inválido")
        if len(str(sp.get("texto", "")).replace("*", "").split()) > 5:
            e.append(f"{cid}: texto de thumb com mais de 5 palavras ({sp.get('texto')})")
    for tt in c.get("thumb_textos", []):
        if len(tt.replace("*", "").split()) > 5:
            e.append(f"{cid}: texto de thumb com mais de 5 palavras ({tt})")

    if fmt != "short":
        caps = c.get("capitulos", [])
        if len(caps) < 3:
            e.append(f"{cid}: no mínimo 3 capítulos no {fmt}")
        tempos = []
        for k, cap in enumerate(caps):
            t = 0.0 if k == 0 else mapa.para_corte(ler_tempo(cap["em"]))
            if t is None:
                e.append(f"{cid}: capítulo '{cap['titulo']}' em {cap['em']} fora dos trechos")
                continue
            tempos.append(t)
        for a, b in zip(tempos, tempos[1:] + [d]):
            if b - a < 10:
                e.append(f"{cid}: capítulo com menos de 10 s")
                break

    for k, ca in enumerate(c.get("cartelas", [])):
        nome = f"{cid} cartela {k + 1}"
        if ca.get("tipo") not in TIPOS_CARTELA:
            e.append(f"{nome}: tipo '{ca.get('tipo')}' inválido")
        if mapa.para_corte(ler_tempo(ca.get("em", -1))) is None:
            e.append(f"{nome}: momento {ca.get('em')} fora dos trechos do corte")
        if ca.get("tipo") in ("quem_e", "o_que_e", "numero", "contexto") and not ca.get("fonte"):
            e.append(f"{nome}: toda explicação precisa de fonte")
        if len(ca.get("texto", "").split()) > 28:
            e.append(f"{nome}: texto com mais de 28 palavras")
        if not 3 <= float(ca.get("duracao", 5)) <= 7:
            e.append(f"{nome}: duração entre 3 e 7 s")
    if fmt == "short" and len(c.get("cartelas", [])) > 2:
        e.append(f"{cid}: Short aceita no máximo 2 cartelas")

    # travessão e dois-pontos ficam fora do texto do canal (estilo da casa); hora e link não contam
    textos_canal = tits + [c.get("gancho", ""), desc] + c.get("thumb_textos", [])
    for t in textos_canal:
        limpo = re.sub(r"https?://\S+|\b\d{1,2}:\d{2}(:\d{2})?\b", "", t)
        if re.search(r"[—–]|:", limpo):
            e.append(f"{cid}: sem travessão nem dois-pontos no texto do canal ({t[:50]})")
            break

    proibidas = [p.lower() for p in (marca or {}).get("tom", {}).get("palavras_proibidas", [])]
    texto_todo = " ".join(tits + [desc, c.get("gancho", "")]).lower()
    for p in proibidas:
        if p and p in texto_todo:
            e.append(f"{cid}: usa a palavra proibida pelo tom do canal '{p}'")
    return e


def validar(dados, palavras, marca=None):
    erros = []
    ids = [c.get("id") for c in dados.get("cortes", [])]
    if len(ids) != len(set(ids)):
        erros.append("ids de corte repetidos")
    for c in dados.get("cortes", []):
        erros += validar_corte(c, palavras, marca)
    # nenhum trecho se repete em dois cortes do mesmo formato
    por_fmt = {}
    for c in dados.get("cortes", []):
        for t in c.get("trechos", []):
            por_fmt.setdefault(c.get("formato"), []).append((ler_tempo(t["inicio"]), ler_tempo(t["fim"]), c.get("id")))
    for fmt, ts in por_fmt.items():
        ts.sort()
        for (a0, a1, ia), (b0, b1, ib) in zip(ts, ts[1:]):
            if b0 < a1 - 1.0 and ia != ib:
                erros.append(f"{ia} e {ib} repetem trecho no formato {fmt}")
    return erros
