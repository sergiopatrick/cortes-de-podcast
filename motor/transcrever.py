"""Transcreve o episódio inteiro com o tempo de cada palavra, no Mac, sem mandar o áudio para fora.

Gera em <episódio>/transcricao/
  palavras.json    todas as palavras com início e fim (base de corte, legenda e minutagem)
  transcricao.md   texto legível em parágrafos com minutagem, é o que eu leio para escolher os cortes
  episodio.srt     legenda do episódio inteiro

uso: .venv/bin/python -m motor.transcrever "episodios/<canal>/<NN - Título>"
"""
import time

from .comum import ffmpeg, gravar_json, ler_episodio, mmss, pasta_episodio, video_origem

MODELO = "mlx-community/whisper-large-v3-turbo"
PAUSA_PARAGRAFO = 1.6  # segundos de silêncio que abrem parágrafo novo na leitura


def srt_tempo(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}"


def transcrever_audio(wav, idioma="pt", dica=""):
    import mlx_whisper
    r = mlx_whisper.transcribe(
        str(wav), path_or_hf_repo=MODELO, word_timestamps=True, language=idioma,
        condition_on_previous_text=False,  # evita o laço de frase repetida em áudio longo
        initial_prompt=dica or None, verbose=None,
    )
    palavras = []
    for seg in r["segments"]:
        for w in seg.get("words", []):
            txt = w["word"].strip()
            if not txt:
                continue
            # o Whisper separa "quinta -feira", "fechá -la", "meia -noite". Volta a ser uma palavra só
            if txt.startswith("-") and palavras and len(txt) > 1:
                ant = palavras[-1]
                ant["w"] += txt
                ant["fim"] = round(w["end"], 3)
                ant["p"] = round(min(ant["p"], w.get("probability", 1.0)), 3)
                continue
            palavras.append({"i": len(palavras), "w": txt, "ini": round(w["start"], 3),
                             "fim": round(w["end"], 3), "p": round(w.get("probability", 1.0), 3)})
    return palavras


def paragrafos(palavras):
    """Agrupa as palavras em parágrafos por pausa longa ou por tamanho."""
    out, atual = [], []
    for w in palavras:
        if atual and (w["ini"] - atual[-1]["fim"] > PAUSA_PARAGRAFO or
                      (len(atual) > 90 and atual[-1]["w"][-1:] in ".?!")):
            out.append(atual)
            atual = []
        atual.append(w)
    if atual:
        out.append(atual)
    return out


def escrever_md(palavras, cfg):
    linhas = [f"# {cfg.get('titulo', 'Episódio')}", "",
              f"Podcast {cfg.get('podcast', '')}. Convidados {', '.join(cfg.get('convidados', []))}.",
              "Minutagem no formato [mm:ss] do episódio original. Palavras com baixa confiança marcadas com (?).", ""]
    caps = cfg.get("capitulos_originais") or []
    if caps:
        linhas += ["## Capítulos do vídeo original", ""] + [f"- [{mmss(c['em'])}] {c['titulo']}" for c in caps] + [""]
    linhas += ["## Transcrição", ""]
    for par in paragrafos(palavras):
        txt = " ".join(w["w"] + ("(?)" if w["p"] < 0.35 else "") for w in par)
        linhas.append(f"[{mmss(par[0]['ini'])}] {txt}")
        linhas.append("")
    return "\n".join(linhas)


def escrever_srt(palavras, max_palavras=10):
    blocos, atual = [], []
    for w in palavras:
        if atual and (len(atual) >= max_palavras or w["ini"] - atual[-1]["fim"] > 0.8):
            blocos.append(atual)
            atual = []
        atual.append(w)
    if atual:
        blocos.append(atual)
    return "\n".join(f"{k}\n{srt_tempo(b[0]['ini'])} --> {srt_tempo(b[-1]['fim'])}\n{' '.join(w['w'] for w in b)}\n"
                     for k, b in enumerate(blocos, 1))


def main():
    ep = pasta_episodio()
    cfg = ler_episodio(ep)
    pasta = ep / "transcricao"
    pasta.mkdir(exist_ok=True)
    wav = ep / "trabalho" / "audio.wav"
    wav.parent.mkdir(exist_ok=True)
    t0 = time.time()
    if not wav.exists():
        ffmpeg("-i", video_origem(ep), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav)
    # nomes próprios no prompt inicial ajudam o Whisper a acertar a grafia
    dica = ", ".join([cfg.get("podcast", "")] + cfg.get("convidados", []) + cfg.get("apresentadores", []) + cfg.get("termos", []))
    palavras = transcrever_audio(wav, cfg.get("idioma", "pt")[:2], dica.strip(", "))
    gravar_json(pasta / "palavras.json", palavras)
    (pasta / "transcricao.md").write_text(escrever_md(palavras, cfg), encoding="utf-8")
    (pasta / "episodio.srt").write_text(escrever_srt(palavras), encoding="utf-8")
    dur = palavras[-1]["fim"] if palavras else 0
    print(f"{len(palavras)} palavras, {mmss(dur)} de áudio, em {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
