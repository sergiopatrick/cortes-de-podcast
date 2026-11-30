"""Legenda animada palavra por palavra.

Agrupa as palavras em blocos curtos (até 3 palavras no Short) e gera um estado por palavra dita,
com a palavra da vez na cor de destaque. Cada estado vira um PNG transparente, e a sequência
entra no vídeo por um arquivo de concatenação do ffmpeg com a duração de cada estado.
"""
import re

PONTUACAO_FORA = re.compile(r"[.,;:…\"“”]+")

# Palavrões mascarados na legenda e no SRT (o áudio fica como está). Forma sem acento e minúscula.
# Ofensa leve (idiota, imbecil, babaca) não entra. A marca do canal liga, desliga e acrescenta.
PALAVROES = {
    "porra", "porras", "caralho", "caralhos", "caralhada", "merda", "merdas", "foda", "fodas", "foder", "fode",
    "fodeu", "fodido", "fodida", "fodidos", "fodendo", "fodase", "puta", "putas", "puto", "putos", "putaria",
    "bosta", "bostas", "cacete", "cu", "cuzao", "cuzinho", "buceta", "piroca", "pica", "arrombado", "arrombada",
    "arrombados", "viado", "viadinho", "cagar", "cagada", "cagado", "pqp", "fdp", "vsf", "krl", "crl"
}
_VOGAL = re.compile(r"[aeiouáàâãéêíóôõúAEIOUÁÀÂÃÉÊÍÓÔÕÚ]")


def _sem_acento(t):
    import unicodedata
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def _mascara_parte(parte, lista):
    if _sem_acento(parte) not in lista:
        return parte
    m = _VOGAL.search(parte, 1)
    if m:
        return parte[:m.start()] + "*" + parte[m.end():]
    return parte[0] + "*" * (len(parte) - 1)  # sigla sem vogal, pqp vira p**


def mascarar_palavra(w, lista=PALAVROES):
    """Troca a primeira vogal depois da primeira letra por asterisco (porra vira p*rra),
    preservando pontuação, maiúsculas e hífen (foda-se vira f*da-se)."""
    m = re.match(r"^([^\w]*)(.*?)([^\w]*)$", w)
    ini, miolo, fim = m.group(1), m.group(2), m.group(3)
    partes = miolo.split("-")
    juntas = _sem_acento(miolo.replace("-", ""))
    if juntas in lista and len(partes) > 1:  # foda-se escrito junto na lista como fodase
        partes[0] = _mascara_parte(partes[0], {_sem_acento(partes[0])})
    else:
        partes = [_mascara_parte(x, lista) for x in partes]
    return ini + "-".join(partes) + fim


def aplicar_mascara(palavras, marca=None):
    """Lista nova de palavras com os palavrões mascarados, conforme a marca do canal."""
    cfg = (marca or {}).get("legenda", {})
    if not cfg.get("mascarar_palavroes", True):
        return palavras
    lista = PALAVROES | {_sem_acento(x) for x in cfg.get("palavroes_extra", [])}
    return [{**w, "w": mascarar_palavra(w["w"], lista)} for w in palavras]


LIMITE_CARACTERES = {"short": 18, "horizontal": 34}
EMENDA = 0.35  # bloco seguinte começa logo depois, então o atual segura até ele


def limpar(p, caixa_alta=True):
    p = PONTUACAO_FORA.sub("", p).strip()
    return p.upper() if caixa_alta else p


def blocos(palavras, max_palavras=3, formato="short", caixa_alta=True):
    lim = LIMITE_CARACTERES[formato]
    max_palavras = max_palavras if formato == "short" else max(max_palavras, 6)
    out, atual = [], []

    def fecha():
        if atual:
            out.append(list(atual))
            atual.clear()

    for w in palavras:
        txt = limpar(w["w"], caixa_alta)
        if not txt:
            continue
        item = {**w, "txt": txt}
        if atual:
            chars = sum(len(x["txt"]) + 1 for x in atual) + len(txt)
            pausa = w["ini"] - atual[-1]["fim"]
            if len(atual) >= max_palavras or chars > lim or pausa > 0.5:
                fecha()
        atual.append(item)
        if w["w"][-1:] in ".?!":
            fecha()
    fecha()
    return out


def estados(palavras, max_palavras=3, formato="short", caixa_alta=True):
    """Lista de {ini, fim, palavras, ativa} em ordem e sem sobreposição."""
    bs = blocos(palavras, max_palavras, formato, caixa_alta)
    out = []
    for k, b in enumerate(bs):
        fim_bloco = b[-1]["fim"]
        if k + 1 < len(bs) and bs[k + 1][0]["ini"] - fim_bloco < EMENDA:
            fim_bloco = bs[k + 1][0]["ini"]
        textos = [x["txt"] for x in b]
        for j, w in enumerate(b):
            ini = w["ini"]
            fim = b[j + 1]["ini"] if j + 1 < len(b) else fim_bloco
            if fim - ini > 0.01:
                out.append({"ini": round(ini, 3), "fim": round(fim, 3), "palavras": textos, "ativa": j})
    # garante ordem sem sobreposição (Whisper às vezes cruza 10 ms)
    for a, b in zip(out, out[1:]):
        if b["ini"] < a["fim"]:
            a["fim"] = b["ini"]
    return [e for e in out if e["fim"] - e["ini"] > 0.01]


def concat_ffmpeg(estados_, arquivos, vazio, duracao):
    """Texto de um arquivo ffconcat. arquivos[k] é o PNG do estado k, vazio é o PNG transparente."""
    linhas = ["ffconcat version 1.0"]
    t = 0.0

    def poe(arq, d):
        if d > 0.0005:
            linhas.append(f"file '{arq}'")
            linhas.append(f"duration {d:.3f}")

    for e, arq in zip(estados_, arquivos):
        if e["ini"] > t:
            poe(vazio, e["ini"] - t)
        poe(arq, e["fim"] - max(e["ini"], t))
        t = max(t, e["fim"])
    if duracao > t:
        poe(vazio, duracao - t)
    linhas.append(f"file '{vazio}'")  # o último arquivo precisa aparecer de novo para valer a duração
    return "\n".join(linhas) + "\n"
