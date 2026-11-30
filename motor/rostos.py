"""Rostos e enquadramento vertical.

1. analisar(): passa o vídeo do corte a 8 quadros por segundo pelo FaceLandmarker do MediaPipe,
   no Mac. Guarda de cada rosto a caixa, a abertura da boca (jawOpen) e a expressão, e marca as
   trocas de câmera pela diferença entre quadros.
2. planejar(): divide o corte em planos. Em cada plano escolhe o modo
   - "um": recorte 9:16 em quem está falando (quem mexe a boca enquanto há fala)
   - "dois": tela dividida, um rosto em cima e outro embaixo, quando a conversa troca rápido
   - "inteiro": quadro inteiro sobre o próprio vídeo desfocado, quando não há rosto
3. filtro(): o trecho de filter_complex do ffmpeg que monta os planos em 1080x1920.
"""
import subprocess

import numpy as np

from .comum import FFMPEG, MODELOS, sondar

FPS_ANALISE = 8
LARG_ANALISE = 640
ROSTO_MIN = 0.07        # altura mínima do rosto (fração do quadro) para contar
PRESENCA_MIN = 0.35     # fração das amostras do plano em que o rosto aparece
TROCA_CAMERA = 28.0     # diferença média de cinza (0 a 255) que marca corte de câmera
PLANO_MIN = 1.1         # segundos. Trocas de falante mais curtas que isso são absorvidas
TROCAS_PARA_DIVIDIR = 0.42  # trocas por segundo acima disso viram tela dividida
OUT_W, OUT_H = 1080, 1920


def _bs(blend, nome):
    return next((c.score for c in blend if c.category_name == nome), 0.0)


def analisar(video, fps=FPS_ANALISE):
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python import vision

    info = sondar(video)
    w = LARG_ANALISE
    h = int(round(info["altura"] * w / info["largura"] / 2) * 2)
    opts = vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODELOS / "face_landmarker.task")),
        running_mode=vision.RunningMode.VIDEO, num_faces=4,
        output_face_blendshapes=True, min_face_detection_confidence=0.5, min_tracking_confidence=0.5)
    proc = subprocess.Popen([FFMPEG, "-loglevel", "error", "-i", str(video), "-vf",
                             f"fps={fps},scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                            stdout=subprocess.PIPE)
    amostras, cortes, anterior = [], [], None
    tam = w * h * 3
    with vision.FaceLandmarker.create_from_options(opts) as det:
        k = 0
        while True:
            buf = proc.stdout.read(tam)
            if len(buf) < tam:
                break
            quadro = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
            t = k / fps
            cinza = quadro[::10, ::10].mean(axis=2)
            if anterior is not None and np.abs(cinza - anterior).mean() > TROCA_CAMERA:
                cortes.append(round(t - 0.5 / fps, 3))
            anterior = cinza
            r = det.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(quadro)),
                                     int(t * 1000))
            rostos = []
            for lm, bl in zip(r.face_landmarks, r.face_blendshapes or [[]] * len(r.face_landmarks)):
                xs = [p.x for p in lm]
                ys = [p.y for p in lm]
                x0, x1, y0, y1 = max(min(xs), 0), min(max(xs), 1), max(min(ys), 0), min(max(ys), 1)
                if y1 - y0 < ROSTO_MIN:
                    continue
                rostos.append({
                    "cx": round((x0 + x1) / 2, 4), "cy": round((y0 + y1) / 2, 4),
                    "w": round(x1 - x0, 4), "h": round(y1 - y0, 4),
                    "boca": round(_bs(bl, "jawOpen"), 4),
                    "expr": round(_bs(bl, "jawOpen") * 0.6 + _bs(bl, "browInnerUp")
                                  + (_bs(bl, "eyeWideLeft") + _bs(bl, "eyeWideRight")) / 2
                                  + (_bs(bl, "mouthSmileLeft") + _bs(bl, "mouthSmileRight")) / 2, 4),
                    "piscando": (_bs(bl, "eyeBlinkLeft") + _bs(bl, "eyeBlinkRight")) / 2 > 0.45,
                })
            amostras.append({"t": round(t, 3), "rostos": rostos})
            k += 1
    proc.wait()
    return {"fps": fps, "largura": info["largura"], "altura": info["altura"],
            "duracao": info["duracao"], "amostras": amostras, "cortes_camera": cortes}


# ------------------------------------------------------------------ planejamento

def _trilhas(amostras):
    """Agrupa os rostos de um plano em trilhas pela posição horizontal (câmera parada no plano)."""
    trilhas = []
    for a in amostras:
        for r in a["rostos"]:
            alvo = min(trilhas, key=lambda tr: abs(tr["cx"] - r["cx"]), default=None)
            if alvo and abs(alvo["cx"] - r["cx"]) < max(0.08, alvo["w"] * 0.6):
                alvo["pontos"].append((a["t"], r))
                n = len(alvo["pontos"])
                alvo["cx"] += (r["cx"] - alvo["cx"]) / n
                alvo["w"] += (r["w"] - alvo["w"]) / n
            else:
                trilhas.append({"cx": r["cx"], "w": r["w"], "pontos": [(a["t"], r)]})
    n = max(len(amostras), 1)
    boas = [t for t in trilhas if len(t["pontos"]) / n >= PRESENCA_MIN]
    for t in boas:
        rs = [r for _, r in t["pontos"]]
        t.update({k: float(np.median([r[k] for r in rs])) for k in ("cx", "cy", "w", "h")})
    return sorted(boas, key=lambda t: t["cx"])


def _atividade(trilha, t0, t1):
    bocas = [r["boca"] for t, r in trilha["pontos"] if t0 <= t <= t1]
    if len(bocas) < 3:
        return 0.0
    b = np.array(bocas)
    return float(b.std() + np.abs(np.diff(b)).mean())


def _falando(palavras, t0, t1):
    return any(w["ini"] < t1 and w["fim"] > t0 for w in palavras)


def _segmentos_falante(trilhas, ini, fim, palavras):
    """Quem fala em cada janela de 0,5 s, suavizado. Lista de (ini, fim, índice da trilha)."""
    passo, meia = 0.5, 0.45
    janelas = []
    atual = 0
    t = ini
    while t < fim - 1e-6:
        t1 = min(t + passo, fim)
        if _falando(palavras, t, t1):
            ativ = [_atividade(tr, t - meia, t1 + meia) for tr in trilhas]
            ordem = np.argsort(ativ)[::-1]
            if ativ[ordem[0]] > 0.015 and (len(ativ) == 1 or ativ[ordem[0]] > 1.25 * ativ[ordem[1]]):
                atual = int(ordem[0])
        janelas.append([t, t1, atual])
        t = t1
    # junta janelas iguais
    segs = []
    for a, b, k in janelas:
        if segs and segs[-1][2] == k:
            segs[-1][1] = b
        else:
            segs.append([a, b, k])
    # absorve segmentos curtos no vizinho anterior (ou no seguinte, se for o primeiro)
    mudou = True
    while mudou and len(segs) > 1:
        mudou = False
        for i, s in enumerate(segs):
            if s[1] - s[0] < PLANO_MIN:
                viz = i - 1 if i > 0 else i + 1
                segs[viz][0] = min(segs[viz][0], s[0])
                segs[viz][1] = max(segs[viz][1], s[1])
                segs.pop(i)
                mudou = True
                break
        segs2 = []
        for s in segs:
            if segs2 and segs2[-1][2] == s[2]:
                segs2[-1][1] = s[1]
            else:
                segs2.append(s)
        segs = segs2
    return [tuple(s) for s in segs]


def _par(v):
    return int(round(v / 2) * 2)


def geometria_um(tr, W, H):
    ch = min(max(tr["h"] * H * 4.2, 0.72 * H), H)
    cw = ch * 9 / 16
    if cw > W:
        cw, ch = W, W * 16 / 9
    x = min(max(tr["cx"] * W - cw / 2, 0), W - cw)
    y = min(max(tr["cy"] * H - 0.36 * ch, 0), H - ch)
    return {"w": _par(cw), "h": _par(ch), "x": _par(x), "y": _par(y)}


def geometria_metade(tr, W, H):
    ch = min(max(tr["h"] * H * 3.0, 0.42 * H), 0.9 * H)
    cw = min(ch * 1.125, W)
    ch = cw / 1.125
    x = min(max(tr["cx"] * W - cw / 2, 0), W - cw)
    y = min(max(tr["cy"] * H - 0.42 * ch, 0), H - ch)
    return {"w": _par(cw), "h": _par(ch), "x": _par(x), "y": _par(y)}


SEGUIR_A_PARTIR = 0.05   # o rosto anda mais que 5% da largura no plano, o recorte acompanha
VELOCIDADE_MAX = 0.12    # fração da largura por segundo, para o movimento não parecer tremido
PASSO_TRILHA = 0.1


def _trilha_x(trilha, ini, fim, W, cw):
    """Posição x do recorte ao longo do plano, suavizada e com velocidade limitada.
    Devolve None quando o rosto quase não sai do lugar (recorte parado)."""
    pts = sorted((t, r["cx"]) for t, r in trilha["pontos"] if ini <= t < fim)
    if len(pts) < 4:
        return None
    ts = np.array([t for t, _ in pts])
    xs = np.array([x for _, x in pts])
    if xs.max() - xs.min() < SEGUIR_A_PARTIR:
        return None
    out, atual = [], None
    for t in np.arange(ini, fim, PASSO_TRILHA):
        janela = np.abs(ts - t) <= 0.75
        alvo = float(np.median(xs[janela])) if janela.any() else (atual if atual is not None else float(np.median(xs)))
        if atual is None:
            atual = alvo
        else:
            passo = VELOCIDADE_MAX * PASSO_TRILHA
            atual += max(-passo, min(passo, alvo - atual))
        x = min(max(atual * W - cw / 2, 0), W - cw)
        out.append([round(t - ini, 2), _par(x)])
    return out


def planejar(analise, palavras, duracao=None):
    """Lista de planos {ini, fim, modo, recortes:[{x,y,w,h}]} em pixels do vídeo do corte."""
    W, H = analise["largura"], analise["altura"]
    dur = duracao or analise["duracao"]
    marcos = [0.0] + [c for c in analise["cortes_camera"] if 0.3 < c < dur - 0.3] + [dur]
    planos = []
    for ini, fim in zip(marcos, marcos[1:]):
        if fim - ini < 0.05:
            continue
        am = [a for a in analise["amostras"] if ini <= a["t"] < fim]
        trs = _trilhas(am)
        if not trs:
            planos.append({"ini": ini, "fim": fim, "modo": "inteiro", "recortes": []})
            continue
        if len(trs) == 1:
            r = geometria_um(trs[0], W, H)
            trilha = _trilha_x(trs[0], ini, fim, W, r["w"])
            if trilha:
                r["trilha"] = trilha
            planos.append({"ini": ini, "fim": fim, "modo": "um", "recortes": [r]})
            continue
        trs = sorted(trs, key=lambda t: -t["h"])[:2]
        trs = sorted(trs, key=lambda t: t["cx"])
        segs = _segmentos_falante(trs, ini, fim, palavras)
        trocas = len(segs) - 1
        if trocas / max(fim - ini, 0.1) > TROCAS_PARA_DIVIDIR:
            planos.append({"ini": ini, "fim": fim, "modo": "dois",
                           "recortes": [geometria_metade(t, W, H) for t in trs]})
        else:
            for a, b, k in segs:
                planos.append({"ini": a, "fim": b, "modo": "um", "recortes": [geometria_um(trs[k], W, H)]})
    # planos curtos demais (troca de câmera rápida) entram no anterior, e planos vizinhos
    # com o mesmo enquadramento viram um só
    limpos = []
    for p in planos:
        if limpos and (p["fim"] - p["ini"] < 0.4 or _mesmo_quadro(limpos[-1], p)):
            limpos[-1]["fim"] = p["fim"]
        else:
            limpos.append(p)
    for p in limpos:
        p["ini"], p["fim"] = round(p["ini"], 3), round(p["fim"], 3)
    return limpos


def _mesmo_quadro(a, b, tol=24):
    if a["modo"] != b["modo"] or len(a["recortes"]) != len(b["recortes"]):
        return False
    if any(r.get("trilha") for r in a["recortes"] + b["recortes"]):
        return False
    return all(abs(ra[k] - rb[k]) <= tol for ra, rb in zip(a["recortes"], b["recortes"]) for k in ("x", "y", "w", "h"))


def filtro(planos, entrada="0:v", saida="vq"):
    """filter_complex que monta os planos em 1080x1920, colados na ordem."""
    n = len(planos)
    partes = [f"[{entrada}]split={n}" + "".join(f"[s{k}]" for k in range(n))] if n > 1 else []
    rotulos = []
    for k, p in enumerate(planos):
        src = f"s{k}" if n > 1 else entrada
        base = f"[{src}]trim=start={p['ini']}:end={p['fim']},setpts=PTS-STARTPTS"
        if p["modo"] == "um":
            r = p["recortes"][0]
            mover = ""
            if r.get("trilha"):
                # o crop aceita trocar x durante o vídeo, comando a comando
                cmds = ";".join(f"{t} crop@c{k} x {x}" for t, x in r["trilha"])
                mover = f",sendcmd=c='{cmds}'"
                x0 = r["trilha"][0][1]
            else:
                x0 = r["x"]
            partes.append(f"{base}{mover},crop@c{k}={r['w']}:{r['h']}:{x0}:{r['y']},scale={OUT_W}:{OUT_H}:flags=lanczos,setsar=1[p{k}]")
        elif p["modo"] == "dois":
            a, b = p["recortes"]
            partes.append(f"{base},split=2[a{k}][b{k}]")
            partes.append(f"[a{k}]crop={a['w']}:{a['h']}:{a['x']}:{a['y']},scale={OUT_W}:{OUT_H // 2}:flags=lanczos[at{k}]")
            partes.append(f"[b{k}]crop={b['w']}:{b['h']}:{b['x']}:{b['y']},scale={OUT_W}:{OUT_H // 2}:flags=lanczos[bt{k}]")
            partes.append(f"[at{k}][bt{k}]vstack=2,setsar=1[p{k}]")
        else:
            partes.append(f"{base},split=2[a{k}][b{k}]")
            partes.append(f"[a{k}]scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=increase,crop={OUT_W}:{OUT_H},"
                          f"boxblur=28:2,eq=brightness=-0.10:saturation=0.85[bg{k}]")
            partes.append(f"[b{k}]scale={OUT_W}:-2:flags=lanczos[fg{k}]")
            partes.append(f"[bg{k}][fg{k}]overlay=0:(H-h)/2,setsar=1[p{k}]")
        rotulos.append(f"[p{k}]")
    if n > 1:
        partes.append("".join(rotulos) + f"concat=n={n}:v=1:a=0[{saida}]")
    else:
        partes[-1] = partes[-1].rsplit("[", 1)[0] + f"[{saida}]"
    return ";".join(partes)


def melhores_quadros(analise, n=3, distancia_min=None):
    """Instantes com a expressão mais forte para a thumb, espalhados pelo corte."""
    dur = analise["duracao"]
    dmin = distancia_min if distancia_min is not None else max(dur / (n * 2.5), 2.0)
    cands = []
    for a in analise["amostras"]:
        for r in a["rostos"]:
            if r["piscando"] or r["h"] < 0.12:
                continue
            cands.append((r["expr"] * (0.6 + r["h"]), a["t"], r))
    cands.sort(key=lambda c: -c[0])
    out = []
    for nota, t, r in cands:
        if all(abs(t - o["t"]) >= dmin for o in out):
            out.append({"t": t, "rosto": r, "nota": round(nota, 3)})
        if len(out) == n:
            break
    return out


def olhos_no_short(analise, planos, ini, fim):
    """Altura mais alta (menor y, em pixels do Short) em que aparecem olhos entre ini e fim.
    None quando não há rosto. Serve para decidir se o cartão do topo cobre o rosto."""
    W, H = analise["largura"], analise["altura"]
    menor = None
    for a in analise["amostras"]:
        if not ini <= a["t"] <= fim:
            continue
        p = next((p for p in planos if p["ini"] <= a["t"] < p["fim"]), None)
        if not p or p["modo"] == "inteiro":
            continue
        for r in a["rostos"]:
            olho_src = (r["cy"] - r["h"] * 0.12) * H   # olhos um pouco acima do centro do rosto
            if p["modo"] == "um":
                c = p["recortes"][0]
                y = (olho_src - c["y"]) * OUT_H / c["h"]
            else:
                c = p["recortes"][0] if r["cx"] < 0.5 else p["recortes"][1]
                metade = 0 if c is p["recortes"][0] else OUT_H // 2
                y = metade + (olho_src - c["y"]) * (OUT_H // 2) / c["h"]
            if 0 <= y <= OUT_H:
                menor = y if menor is None else min(menor, y)
    if any(p["modo"] == "dois" and p["ini"] < fim and p["fim"] > ini for p in planos):
        return 0  # tela dividida tem rosto em cima, cartão sempre no meio
    return menor
