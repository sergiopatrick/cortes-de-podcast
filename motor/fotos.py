"""Quadros do vídeo, retrato para a cartela Quem é e pessoa recortada do fundo para a thumb."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from .comum import MODELOS, ffmpeg


def quadro(video, t, saida):
    ffmpeg("-ss", f"{max(t, 0):.3f}", "-i", video, "-frames:v", "1", "-q:v", "2", saida)
    return Path(saida)


def rostos_na_imagem(img):
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python import vision
    opts = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=str(MODELOS / "face_landmarker.task")),
                                        running_mode=vision.RunningMode.IMAGE, num_faces=4)
    arr = np.ascontiguousarray(np.asarray(img.convert("RGB")))
    with vision.FaceLandmarker.create_from_options(opts) as det:
        r = det.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=arr))
    out = []
    for lm in r.face_landmarks:
        xs, ys = [p.x for p in lm], [p.y for p in lm]
        out.append({"x0": min(xs), "x1": max(xs), "y0": min(ys), "y1": max(ys),
                    "cx": (min(xs) + max(xs)) / 2, "h": max(ys) - min(ys)})
    return out


def escolher_rosto(rostos, preferencia="maior"):
    if not rostos:
        return None
    if preferencia == "esquerda":
        return min(rostos, key=lambda r: r["cx"])
    if preferencia == "direita":
        return max(rostos, key=lambda r: r["cx"])
    return max(rostos, key=lambda r: r["h"])


def retrato(video, t, saida, preferencia="maior"):
    """Recorte 4:5 em volta do rosto escolhido, para a foto da cartela Quem é."""
    tmp = Path(saida).with_suffix(".quadro.jpg")
    quadro(video, t, tmp)
    img = Image.open(tmp)
    W, H = img.size
    r = escolher_rosto(rostos_na_imagem(img), preferencia)
    if not r:
        img.save(saida, quality=92)
        return Path(saida)
    fh = (r["y1"] - r["y0"]) * H
    ch = min(fh * 2.6, H)
    cw = ch * 0.8
    cx, cy = r["cx"] * W, (r["y0"] + r["y1"]) / 2 * H
    x0 = min(max(cx - cw / 2, 0), W - cw)
    y0 = min(max(cy - ch * 0.42, 0), H - ch)
    img.crop((int(x0), int(y0), int(x0 + cw), int(y0 + ch))).save(saida, quality=92)
    tmp.unlink(missing_ok=True)
    return Path(saida)


def recortar_pessoa(imagem, saida, preferencia="maior"):
    """Pessoa sem fundo (PNG transparente) em volta do rosto escolhido. None se não achar rosto."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python import vision
    img = Image.open(imagem).convert("RGB")
    W, H = img.size
    r = escolher_rosto(rostos_na_imagem(img), preferencia)
    if not r:
        return None
    fw, fh = (r["x1"] - r["x0"]) * W, (r["y1"] - r["y0"]) * H
    cw = min(fw * 6.0, W)  # largo o bastante para o corpo e os braços não baterem na borda do recorte
    x0 = int(min(max(r["cx"] * W - cw / 2, 0), W - cw))
    y0 = int(max(r["y0"] * H - fh * 0.75, 0))
    parte = img.crop((x0, y0, x0 + int(cw), H))
    opts = vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=str(MODELOS / "selfie_multiclass.tflite")),
                                        output_category_mask=True)
    arr = np.ascontiguousarray(np.asarray(parte))
    with vision.ImageSegmenter.create_from_options(opts) as seg:
        res = seg.segment(mp.Image(image_format=mp.ImageFormat.SRGB, data=arr))
    cat = res.category_mask.numpy_view()
    if cat.ndim == 3:
        cat = cat[..., 0]
    bruta = (cat > 0).astype(np.uint8)
    # O segmentador tira o microfone e o que está na frente do corpo, e o fundo aparece no buraco.
    # Abaixo do queixo, cada linha vira sólida entre a primeira e a última parte da pessoa.
    import cv2
    queixo = int(min(max((r["y1"] * H - y0) / parte.height, 0), 1) * bruta.shape[0])
    k = max(9, int(bruta.shape[1] * 0.09) | 1)  # um pouco mais largo que o microfone
    fechada = cv2.morphologyEx(bruta, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    bruta[queixo:] = np.maximum(bruta[queixo:], fechada[queixo:])
    # buracos totalmente cercados pela pessoa também entram. A máscara ganha uma moldura de fundo
    # de 1 px antes do preenchimento, para o fundo de fora ser sempre alcançado pela borda
    inv = np.pad((1 - bruta).astype(np.uint8), 1, constant_values=1)
    cv2.floodFill(inv, None, (0, 0), 0)
    buracos = inv[1:-1, 1:-1]
    bruta = np.maximum(bruta, buracos)
    # só a maior parte conectada fica (sobras de fundo e de outras pessoas saem)
    n, rotulos, stats, _ = cv2.connectedComponentsWithStats(bruta, connectivity=8)
    if n > 2:
        maior = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
        bruta = (rotulos == maior).astype(np.uint8)
    mascara = Image.fromarray(bruta * 255).resize(parte.size).filter(ImageFilter.GaussianBlur(1.5))
    rgba = parte.convert("RGBA")
    rgba.putalpha(mascara)
    caixa = mascara.point(lambda v: 255 if v > 40 else 0).getbbox()
    if not caixa:
        return None
    rgba.crop(caixa).save(saida)
    # onde está o rosto dentro do recorte, para as thumbs ancorarem pelo rosto e não pela borda
    import json
    cx = (r["cx"] * W - x0) * parte.width / parte.width - caixa[0]
    cy = ((r["y0"] + r["y1"]) / 2 * H - y0) - caixa[1]
    cw_, ch_ = caixa[2] - caixa[0], caixa[3] - caixa[1]
    Path(saida).with_suffix(".json").write_text(json.dumps(
        {"rx": round(cx / cw_, 4), "ry": round(cy / ch_, 4), "rh": round(fh / ch_, 4), "w": cw_, "h": ch_}))
    return Path(saida)
