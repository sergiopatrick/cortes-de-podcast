"""Render de todos os cortes de um episódio, a partir do cortes.json.

Para cada corte, em <episódio>/cortes/NN formato - Título/
  render/    bruto (trechos colados), análise de rosto, planos, artes, quadros
  publicar/  video.mp4, thumb-1..3.jpg (horizontal) ou capa.jpg (Short), legenda.srt,
             youtube.txt (tudo para o Studio) e pacote.json (o mesmo, para a revisão e a postagem)

uso: .venv/bin/python -m motor.renderizar "episodios/<canal>/<NN - Título>" [--so s01,h01] [--sem-thumb]
"""
import argparse
import json
import os
import re
import time
from pathlib import Path

from . import artes as A
from . import fotos, legendas, rostos, seo
from . import marca as M
from .comum import (FFMPEG, carregar_palavras, gravar_json, ler_episodio, ler_json, ler_tempo, nome_pasta, rodar,
                    pasta_episodio, video_origem)
from .cortes import validar
from .linha import Mapa, pedacos

FPS = 30
FADE = 0.35
# Codificador do chip do Mac por padrão (o dobro mais rápido). CORTES_X264=1 usa o x264, mais lento
# e um pouco mais eficiente. A taxa fica acima dos 8 Mbps que o YouTube recomenda para 1080p30.
X264 = bool(os.environ.get("CORTES_X264"))


def codificador(final=True):
    if X264:
        return ["-c:v", "libx264", "-preset", "medium" if final else "veryfast", "-crf", "19" if final else "14",
                "-profile:v", "high", "-pix_fmt", "yuv420p"]
    return ["-c:v", "h264_videotoolbox", "-b:v", "12M" if final else "40M", "-maxrate", "18M" if final else "60M",
            "-profile:v", "high", "-pix_fmt", "yuv420p"]


def grupos_de_leitura(peds, distancia=30.0):
    """Pedaços próximos são lidos de uma vez só. Trechos distantes (corte temático) viram leituras
    separadas, para o ffmpeg não decodificar o episódio inteiro entre eles."""
    grupos = []
    for a, b in peds:
        if grupos and a - grupos[-1][-1][1] < distancia and a >= grupos[-1][-1][0]:
            grupos[-1].append((a, b))
        else:
            grupos.append([(a, b)])
    return grupos


def gerar_bruto(origem, peds, saida):
    """Cola os pedaços do episódio, com microfade no áudio para não estalar na emenda."""
    entrada, partes, rot, k = [], [], "", 0
    for g, grupo in enumerate(grupos_de_leitura(peds)):
        t0 = max(grupo[0][0] - 1.0, 0.0)
        t1 = grupo[-1][1] + 1.0
        entrada += ["-hwaccel", "videotoolbox", "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}", "-i", str(origem)]
        n = len(grupo)
        if n > 1:
            partes.append(f"[{g}:v]split={n}" + "".join(f"[gv{g}_{j}]" for j in range(n)))
            partes.append(f"[{g}:a]asplit={n}" + "".join(f"[ga{g}_{j}]" for j in range(n)))
        for j, (a, b) in enumerate(grupo):
            sv, sa = (f"gv{g}_{j}", f"ga{g}_{j}") if n > 1 else (f"{g}:v", f"{g}:a")
            a2, b2, d = a - t0, b - t0, b - a
            partes.append(f"[{sv}]trim=start={a2:.3f}:end={b2:.3f},setpts=PTS-STARTPTS,fps={FPS}[v{k}]")
            partes.append(f"[{sa}]atrim=start={a2:.3f}:end={b2:.3f},asetpts=PTS-STARTPTS,"
                          f"afade=t=in:d=0.012,afade=t=out:st={max(d - 0.012, 0):.3f}:d=0.012[a{k}]")
            rot += f"[v{k}][a{k}]"
            k += 1
    partes.append(f"{rot}concat=n={k}:v=1:a=1[v][a]")
    rodar([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *entrada, "-filter_complex", ";".join(partes),
           "-map", "[v]", "-map", "[a]", *codificador(final=False), "-c:a", "pcm_s16le", str(saida)])


def medir_volume(video):
    r = rodar([FFMPEG, "-hide_banner", "-i", str(video), "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
               "-f", "null", "-"], silencioso=False)
    bloco = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr)
    return json.loads(bloco[-1])


def filtro_volume(medida):
    return ("loudnorm=I=-14:TP=-1.5:LRA=11:"
            f"measured_I={medida['input_i']}:measured_TP={medida['input_tp']}:measured_LRA={medida['input_lra']}:"
            f"measured_thresh={medida['input_thresh']}:offset={medida['target_offset']}:linear=true,"
            "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo")


def pasta_do_corte(ep, k, c):
    return ep / "cortes" / f"{k:02d} {c['formato']} - {nome_pasta(c['titulos'][0].replace('*', ''), 70)}"


def preparar_cartelas(c, mapa, origem, trab, dur, inicio_livre=0.0):
    """Tempo de cada cartela no corte e a foto de cada uma (quadro do episódio ou arquivo)."""
    out = []
    for k, ca in enumerate(c.get("cartelas", [])):
        t = mapa.para_corte(ler_tempo(ca["em"]))
        if t is None:
            continue
        t = max(t, inicio_livre)
        d = float(ca.get("duracao", 5))
        fim = min(t + d, dur - 0.2)
        if fim - t < 2:
            continue
        foto = None
        f = ca.get("foto") or {}
        if f.get("quadro") is not None:
            foto = fotos.retrato(origem, ler_tempo(f["quadro"]), trab / f"cartela-{k + 1}-foto.jpg", f.get("rosto", "maior"))
        elif f.get("arquivo"):
            foto = Path(f["arquivo"]).expanduser()
        out.append({**ca, "ini": round(t, 3), "fim": round(fim, 3), "foto_local": str(foto) if foto else None})
    # sem sobreposição, a seguinte espera a anterior sair
    for a, b in zip(out, out[1:]):
        if b["ini"] < a["fim"] + 0.3:
            desloc = a["fim"] + 0.3 - b["ini"]
            b["ini"], b["fim"] = round(b["ini"] + desloc, 3), round(min(b["fim"] + desloc, dur - 0.2), 3)
    return [x for x in out if x["fim"] - x["ini"] >= 2]


def renderizar_corte(ep, cfg, m, c, k, palavras, sem_thumb=False):
    t_ini = time.time()
    tempos = {}
    origem = video_origem(ep)
    pasta = pasta_do_corte(ep, k, c)
    trab, pub = pasta / "render", pasta / "publicar"
    trab.mkdir(parents=True, exist_ok=True)
    pub.mkdir(parents=True, exist_ok=True)
    short = c["formato"] == "short"
    fmt_leg = "short" if short else "horizontal"

    peds = pedacos(palavras, c["trechos"])
    mapa = Mapa(peds)
    dur = round(mapa.duracao, 3)
    pal = legendas.aplicar_mascara(mapa.palavras_no_corte(palavras), m)  # vale para a legenda e o SRT
    bruto = trab / "bruto.mkv"
    gerar_bruto(origem, peds, bruto)
    tempos["bruto"] = time.time()

    # rostos: enquadramento do Short e quadros da thumb dos dois formatos
    analise = rostos.analisar(bruto, fps=8 if short else 3)  # no horizontal serve só para a thumb
    gravar_json(trab / "analise.json", analise)
    tempos["rostos"] = time.time()
    if short:
        planos = rostos.planejar(analise, pal, dur)
        gravar_json(trab / "planos.json", planos)
        base = rostos.filtro(planos, "0:v", "vq")
    else:
        planos = []
        base = "[0:v]scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1[vq]"

    # artes
    artes_dir = trab / "artes"
    est = legendas.estados(pal, m["legenda"].get("palavras", 3), fmt_leg, m["legenda"].get("caixa_alta", True))
    unicos, arq_estado = {}, []
    for e in est:
        chave = (tuple(e["palavras"]), e["ativa"])
        if chave not in unicos:
            unicos[chave] = artes_dir / f"leg-{len(unicos):04d}.png"
        arq_estado.append(unicos[chave])
    itens = [{**A.legenda(m, list(p), a, fmt_leg), "saida": str(arq)} for (p, a), arq in unicos.items()]
    vazio = artes_dir / "leg-vazio.png"
    itens.append({"html": "", "largura": A.SHORT_W if short else A.HOR_W, "altura": 360 if short else 220, "saida": str(vazio)})

    regras = cfg.get("regras_do_podcast", {})
    credito = regras.get("credito") or f"Corte do {cfg['podcast']}"
    convidados = " e ".join(cfg.get("convidados", []))
    camadas = []  # (png, ini, fim, x, y, fade)
    g_dur = float(m["gancho"].get("duracao", 4.5))
    def topo_livre(ini, fim, altura_cartao):
        """Topo se o cartão não chega aos olhos, senão desce para o meio do Short."""
        olhos = rostos.olhos_no_short(analise, planos, ini, fim)
        if olhos is not None and A.TOPO_CARTAO + altura_cartao > olhos - 30:
            return A.MEIO_CARTAO
        return A.TOPO_CARTAO

    if short:
        itens.append({**A.gancho_short(m, c["gancho"], f"{credito}" + (f" · com {convidados}" if convidados else ""),
                                       topo_livre(0, g_dur, 300)),
                      "saida": str(artes_dir / "gancho.png")})
        camadas.append((artes_dir / "gancho.png", 0.0, min(g_dur, dur - 0.5), 0, 0, True))
    else:
        itens.append({**A.credito_horizontal(m, credito, convidados or cfg["podcast"], c.get("assunto") or c["titulos"][0].replace("*", "")),
                      "saida": str(artes_dir / "credito.png")})
        camadas.append((artes_dir / "credito.png", 0.4, min(6.0, dur - 0.5), 0, 0, True))
        md = A.marca_dagua(m, cfg.get("logo_canto", "direita"))  # episodio.yaml, logo_canto: esquerda
        if md:
            itens.append({**md, "saida": str(artes_dir / "logo.png")})
            camadas.append((artes_dir / "logo.png", 0.0, dur, 0, 0, False))

    cartelas = preparar_cartelas(c, mapa, origem, trab, dur, inicio_livre=(g_dur + 0.3) if short else 0.0)
    for j, ca in enumerate(cartelas):
        arq = artes_dir / f"cartela-{j + 1}.png"
        desenho = (A.cartela_short(m, ca, ca["foto_local"], topo_livre(ca["ini"], ca["fim"], 380)) if short
                   else A.cartela_horizontal(m, ca, ca["foto_local"]))
        itens.append({**desenho, "saida": str(arq)})
    A.desenhar(m, itens, artes_dir)
    tempos["artes"] = time.time()
    (trab / "legendas.ffconcat").write_text(legendas.concat_ffmpeg(est, arq_estado, vazio, dur), encoding="utf-8")

    # montagem final
    entradas = ["-hwaccel", "videotoolbox", "-i", str(bruto), "-f", "concat", "-safe", "0", "-i", str(trab / "legendas.ffconcat")]
    fc = [base]
    atual = "vq"
    if not short and cartelas:
        janelas = "+".join(f"between(t,{ca['ini']},{ca['fim']})" for ca in cartelas)
        fc.append(f"[{atual}]boxblur=24:2:enable='{janelas}'[vblur]")
        atual = "vblur"
    n_in = 2
    ordem = [(artes_dir / f"cartela-{j + 1}.png", ca["ini"], ca["fim"], 0, 0, True) for j, ca in enumerate(cartelas)]
    y_leg = int(A.SHORT_H * m["legenda"].get("altura", 0.64)) - 180 if short else A.HOR_H - 250

    def sobrepor(png, ini, fim, x, y, fade):
        """Camada parada (logo) entra como um quadro só. Camada com fade é lida só na sua janela
        de tempo e deslocada para o lugar, então o PNG não é decodificado a cada quadro do corte."""
        nonlocal n_in, atual
        if fade:
            d = fim - ini
            entradas.extend(["-loop", "1", "-framerate", str(FPS), "-t", f"{d:.3f}", "-i", str(png)])
            fc.append(f"[{n_in}:v]format=rgba,fade=t=in:st=0:d={FADE}:alpha=1,"
                      f"fade=t=out:st={max(d - FADE, 0):.3f}:d={FADE}:alpha=1,setpts=PTS+{ini:.3f}/TB[l{n_in}]")
            fc.append(f"[{atual}][l{n_in}]overlay={x}:{y}:eof_action=pass:enable='between(t,{ini:.3f},{fim:.3f})'[o{n_in}]")
        else:
            entradas.extend(["-i", str(png)])
            fc.append(f"[{n_in}:v]format=rgba[l{n_in}]")
            fc.append(f"[{atual}][l{n_in}]overlay={x}:{y}:eof_action=repeat[o{n_in}]")
        atual = f"o{n_in}"
        n_in += 1

    for cam in ordem:
        sobrepor(*cam)
    fc.append(f"[1:v]format=rgba[leg]")
    fc.append(f"[{atual}][leg]overlay=0:{y_leg}:eof_action=pass[oleg]")
    atual = "oleg"
    for cam in camadas:
        sobrepor(*cam)
    medida = medir_volume(bruto)
    tempos["volume"] = time.time()
    fc.append(f"[{atual}]format=yuv420p[vout]")
    fc.append(f"[0:a]aformat=channel_layouts=stereo|mono,{filtro_volume(medida)}[aout]")
    video = pub / "video.mp4"
    rodar([FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *entradas, "-filter_complex", ";".join(fc),
           "-map", "[vout]", "-map", "[aout]", "-t", f"{dur:.3f}", "-r", str(FPS),
           *codificador(final=True), "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", str(video)])

    tempos["final"] = time.time()
    # legenda do corte, thumbs e pacote do YouTube
    (pub / "legenda.srt").write_text(seo.srt_corte(pal), encoding="utf-8")
    thumbs = [] if sem_thumb else gerar_thumbs(m, c, analise, bruto, trab, pub, short)
    tempos["thumbs"] = time.time()
    pacote = seo.pacote(cfg, m, c, mapa, dur, cartelas, thumbs)
    gravar_json(pub / "pacote.json", pacote)
    (pub / "youtube.txt").write_text(seo.texto_studio(pacote), encoding="utf-8")
    gravar_json(trab / "resumo.json", {"duracao": dur, "pedacos": peds, "planos": planos, "cartelas": cartelas,
                                       "segundos_de_render": round(time.time() - t_ini, 1),
                                       "etapas": _etapas(t_ini, tempos)})
    return pasta, dur, round(time.time() - t_ini, 1)


def _etapas(t0, tempos):
    out, ant = {}, t0
    for k, t in tempos.items():
        out[k] = round(t - ant, 1)
        ant = t
    return out


def gerar_thumbs(m, c, analise, bruto, trab, pub, short):
    if not short:
        # padrão dos canais grandes (motor/thumbs.py, docs/thumbs/)
        from . import thumbs as T
        pessoas = T.escolher_pessoas(analise, bruto, trab / "thumb-pessoas")
        specs = T.lote_do_corte(m, c, pessoas, pub)
        if specs:
            T.desenhar(m, specs, trab / "artes-thumb")
            return [Path(s["saida"]).name for s in specs]
    n = 1 if short else 3
    quadros = rostos.melhores_quadros(analise, n)
    textos = c.get("thumb_textos") or [c.get("gancho", "")]
    itens, saidas = [], []
    for j in range(n):
        q = quadros[j] if j < len(quadros) else (quadros[0] if quadros else {"t": analise["duracao"] * 0.3, "rosto": None})
        img = fotos.quadro(bruto, q["t"], trab / f"thumb-{j + 1}-quadro.jpg")
        pref = "maior"
        if q.get("rosto"):
            pref = "esquerda" if q["rosto"]["cx"] < 0.4 else ("direita" if q["rosto"]["cx"] > 0.6 else "maior")
        recorte = fotos.recortar_pessoa(img, trab / f"thumb-{j + 1}-pessoa.png", pref)
        texto = textos[j % len(textos)]
        if short:
            saida = pub / "capa.jpg"
            itens.append({**A.capa_short(m, c.get("gancho", texto), recorte=recorte, quadro=None if recorte else img), "saida": str(saida)})
        else:
            saida = pub / f"thumb-{j + 1}.jpg"
            itens.append({**A.thumb_horizontal(m, texto, recorte=recorte, quadro=None if recorte else img), "saida": str(saida)})
        saidas.append(saida)
    A.desenhar(m, itens, trab / "artes-thumb")
    return [s.name for s in saidas]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("--so", default="")
    ap.add_argument("--sem-thumb", action="store_true")
    ap.add_argument("--so-thumbs", action="store_true", help="refaz só as thumbs dos cortes já renderizados")
    ap.add_argument("--so-pacote", action="store_true", help="refaz só pacote.json e youtube.txt, sem render")
    a = ap.parse_args()
    ep = pasta_episodio(a.episodio)
    cfg = ler_episodio(ep)
    m = M.carregar(cfg["canal"])
    erros_marca = M.validar(m)
    if erros_marca:
        raise SystemExit("marca com problema:\n- " + "\n- ".join(erros_marca))
    palavras = carregar_palavras(ep)
    dados = ler_json(ep / "cortes.json")
    erros = validar(dados, palavras, m)
    if erros:
        raise SystemExit("cortes.json com problema:\n- " + "\n- ".join(erros))
    so = {s.strip() for s in a.so.split(",") if s.strip()}
    for k, c in enumerate(dados["cortes"], 1):
        if so and c["id"] not in so:
            continue
        if a.so_pacote:
            pasta = pasta_do_corte(ep, k, c)
            pub = pasta / "publicar"
            resumo = ler_json(pasta / "render" / "resumo.json")
            thumbs = ler_json(pub / "pacote.json")["arquivos"]["thumbs"] if (pub / "pacote.json").exists() else []
            pacote = seo.pacote(cfg, m, c, Mapa(pedacos(palavras, c["trechos"])), resumo["duracao"], resumo["cartelas"], thumbs)
            gravar_json(pub / "pacote.json", pacote)
            (pub / "youtube.txt").write_text(seo.texto_studio(pacote), encoding="utf-8")
            print(f"{c['id']}  pacote refeito")
            continue
        if a.so_thumbs:
            pasta = pasta_do_corte(ep, k, c)
            trab, pub = pasta / "render", pasta / "publicar"
            analise = ler_json(trab / "analise.json")
            thumbs = gerar_thumbs(m, c, analise, trab / "bruto.mkv", trab, pub, c["formato"] == "short")
            print(f"{c['id']}  thumbs {', '.join(thumbs)}")
            continue
        pasta, dur, seg = renderizar_corte(ep, cfg, m, c, k, palavras, a.sem_thumb)
        print(f"{c['id']}  {dur:6.1f} s  render {seg:5.1f} s  {pasta.relative_to(ep)}")


if __name__ == "__main__":
    main()
