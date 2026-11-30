"""Mostra um trecho do episódio com o tempo de cada palavra, para cortar no ponto exato.

uso: .venv/bin/python -m motor.trecho "episodios/<canal>/<NN - Título>" 1:23:10 1:24:30 [--cada 5]
     .venv/bin/python -m motor.trecho "episodios/<canal>/<NN - Título>" --partes 4

Na primeira forma, imprime o texto com [h:mm:ss.s] a cada N palavras e em toda frase nova.
Na segunda, divide transcricao.md em N partes em transcricao/partes/, cortando nos capítulos do
vídeo original quando existem, para a leitura em paralelo.
"""
import argparse

from .comum import carregar_palavras, ler_episodio, ler_tempo, mmss, pasta_episodio


def fmt(t):
    base = mmss(int(t))
    return f"{base}.{int((t % 1) * 10)}"


def mostrar(palavras, ini, fim, cada=5):
    sel = [w for w in palavras if w["fim"] > ini and w["ini"] < fim]
    out, k = [], 0
    for j, w in enumerate(sel):
        nova_frase = j == 0 or sel[j - 1]["w"][-1:] in ".?!" or w["ini"] - sel[j - 1]["fim"] > 0.8
        if nova_frase or k >= cada:
            out.append(f"[{fmt(w['ini'])}]")
            k = 0
        out.append(w["w"])
        k += 1
    if sel:
        out.append(f"[fim {fmt(sel[-1]['fim'])}]")
    return " ".join(out)


def partes(ep, n):
    cfg = ler_episodio(ep)
    palavras = carregar_palavras(ep)
    dur = palavras[-1]["fim"]
    caps = [c["em"] for c in cfg.get("capitulos_originais", [])] or []
    alvos = [dur * k / n for k in range(1, n)]
    # corta no capítulo mais próximo de cada divisão ideal
    cortes = [min(caps, key=lambda c: abs(c - a)) if caps else a for a in alvos]
    limites = [0.0] + sorted(set(cortes)) + [dur + 1]
    pasta = ep / "transcricao" / "partes"
    pasta.mkdir(exist_ok=True)
    arquivos = []
    for k, (a, b) in enumerate(zip(limites, limites[1:]), 1):
        caps_aqui = [c for c in cfg.get("capitulos_originais", []) if a <= c["em"] < b]
        cab = [f"# Parte {k} de {len(limites) - 1}, de {mmss(a)} a {mmss(min(b, dur))}", ""]
        if caps_aqui:
            cab += ["Capítulos do vídeo original nesta parte", ""] + [f"- [{mmss(c['em'])}] {c['titulo']}" for c in caps_aqui] + [""]
        cab += ["Texto com [h:mm:ss.s] a cada 8 palavras e em toda frase nova.", ""]
        arq = pasta / f"parte-{k}.md"
        arq.write_text("\n".join(cab) + mostrar(palavras, a, b, cada=8) + "\n", encoding="utf-8")
        arquivos.append((arq, a, min(b, dur)))
    return arquivos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("inicio", nargs="?")
    ap.add_argument("fim", nargs="?")
    ap.add_argument("--cada", type=int, default=5)
    ap.add_argument("--partes", type=int)
    a = ap.parse_args()
    ep = pasta_episodio(a.episodio)
    if a.partes:
        for arq, ini, fim in partes(ep, a.partes):
            print(f"{arq}  {mmss(ini)} a {mmss(fim)}  {arq.stat().st_size // 1024} KB")
        return
    palavras = carregar_palavras(ep)
    print(mostrar(palavras, ler_tempo(a.inicio), ler_tempo(a.fim), a.cada))


if __name__ == "__main__":
    main()
