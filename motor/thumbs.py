"""Thumbs no padrão dos canais grandes (benchmark de 29/11/2026, .trabalho/bench/painel.jpg).

O que o benchmark mostrou e virou regra aqui:
- cena cheia do próprio episódio no fundo, saturada, nunca fundo liso
- rosto grande, recortado, com contorno branco de figurinha e sombra
- texto de 2 a 4 palavras em letra condensada pesada, palavra-chave em caixa de cor
- um elemento de contexto (logo, ícone, emoji ou número) numa moldura colorida
- marca pequena sempre no mesmo canto

Três estilos, escolhidos por corte em cortes.json no campo thumb.estilo:
  manchete  rosto à direita sobre a cena, texto grande embaixo à esquerda, elemento no topo
  prova     dois rostos nas laterais e o cartão de prova no meio, texto no topo
  numero    número gigante com emoji de reação e seta apontando para o rosto
"""
import html
import re
from pathlib import Path

from . import marca as M
from .comum import RAIZ

FS = RAIZ / "node_modules" / "@fontsource"
AMARELO, VERMELHO = "#FFD400", "#E8322B"


def css_fontes():
    """@font-face das fontes de thumb, a partir do CSS do fontsource com caminho absoluto."""
    out = []
    for fam in ("anton", "archivo-black", "bebas-neue", "noto-color-emoji"):
        arq = FS / fam / "index.css"
        if arq.exists():
            css = arq.read_text()
            out.append(re.sub(r"url\(\./files/", f"url({(FS / fam / 'files').resolve().as_uri()}/", css))
    return "\n".join(out)


def _t(texto, cls="hl"):
    t = html.escape(str(texto or ""))
    t = re.sub(r"\*(.+?)\*", rf'<span class="{cls}">\1</span>', t)
    # pontuação depois do destaque não pode cair sozinha na linha de baixo
    return re.sub(rf'(<span class="{cls}">[^<]+</span>)([?!.,…]+)', r'<span class="nw">\1\2</span>', t)


def _uri(p):
    return Path(p).resolve().as_uri() if p else ""


def svg_logo(nome, cor="#111"):
    arq = RAIZ / "node_modules" / "simple-icons" / "icons" / f"{nome}.svg"
    s = arq.read_text()
    return s.replace("<svg ", f'<svg fill="{cor}" style="width:100%;height:100%" ', 1)


def svg_icone(nome, cor="#111", traco=2.2):
    arq = RAIZ / "node_modules" / "@tabler" / "icons" / "icons" / "outline" / f"{nome}.svg"
    s = arq.read_text()
    s = re.sub(r'width="\d+"\s+height="\d+"', 'style="width:100%;height:100%"', s, count=1)
    return s.replace('stroke="currentColor"', f'stroke="{cor}"').replace('stroke-width="2"', f'stroke-width="{traco}"')


_NOTO = None


def svg_emoji(nome_ou_char):
    """Emoji do Google (Noto, Apache 2.0) em SVG. Aceita o nome (exploding-head) ou o caractere."""
    import json
    global _NOTO
    if _NOTO is None:
        base = RAIZ / "node_modules" / "@iconify-json" / "noto"
        _NOTO = (json.loads((base / "icons.json").read_text()), json.loads((base / "chars.json").read_text()))
    icones, chars = _NOTO
    nome = nome_ou_char
    if nome not in icones["icons"] and nome not in icones.get("aliases", {}):
        cod = "-".join(f"{ord(c):x}" for c in nome_ou_char if ord(c) not in (0xFE0F, 0x200D))
        nome = chars.get(cod) or chars.get(cod.split("-")[0])
    if nome in icones.get("aliases", {}):
        nome = icones["aliases"][nome]["parent"]
    corpo = icones["icons"][nome]["body"]
    w, h = icones.get("width", 128), icones.get("height", 128)
    return f'<svg viewBox="0 0 {w} {h}" style="width:100%;height:100%">{corpo}</svg>'


def elemento_html(el, tam=230):
    """Conteúdo do cartão de prova. el = {tipo: logo|icone|emoji|texto, valor, cor?}"""
    if not el:
        return ""
    tipo, v = el.get("tipo"), el.get("valor", "")
    cor = el.get("cor", "#111")
    if tipo == "logo":
        return f'<div style="width:{int(tam * .62)}px;height:{int(tam * .62)}px">{svg_logo(v, cor)}</div>'
    if tipo == "icone":
        return f'<div style="width:{int(tam * .66)}px;height:{int(tam * .66)}px">{svg_icone(v, cor)}</div>'
    if tipo == "emoji":
        return f'<div style="width:{int(tam * .72)}px;height:{int(tam * .72)}px">{svg_emoji(v)}</div>'
    return f'<div class="num" style="font-size:{int(tam * .34)}px">{html.escape(v)}</div>'


CSS = """
.th{position:absolute;inset:0;overflow:hidden;background:#000;}
.bg{position:absolute;inset:-30px;background-size:cover;background-position:center;}
.bg.desfoque{filter:blur(7px) saturate(1.35) brightness(.62) contrast(1.08);}
.bg.nitido{filter:saturate(1.3) contrast(1.1) brightness(.85);}
.vinheta{position:absolute;inset:0;background:radial-gradient(ellipse at 65% 45%,rgba(0,0,0,0) 35%,rgba(0,0,0,.65) 100%);}
.escurece-esq{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.78) 0%,rgba(0,0,0,.45) 42%,rgba(0,0,0,0) 70%);}
.escurece-baixo{position:absolute;inset:0;background:linear-gradient(0deg,rgba(0,0,0,.8) 0%,rgba(0,0,0,0) 55%);}
.figurinha{position:absolute;object-fit:contain;
  filter:drop-shadow(6px 0 0 #fff) drop-shadow(-6px 0 0 #fff) drop-shadow(0 6px 0 #fff) drop-shadow(0 -6px 0 #fff)
         drop-shadow(0 22px 34px rgba(0,0,0,.55));}
.manch{font-family:var(--th-fonte),"Anton",sans-serif;text-transform:uppercase;color:#fff;line-height:1.1;letter-spacing:.005em;
  -webkit-text-stroke:3px #000;paint-order:stroke fill;text-shadow:0 7px 0 rgba(0,0,0,.45),0 0 28px rgba(0,0,0,.5);}
.manch .hl{background:var(--th-destaque);color:#0b0b0b;-webkit-text-stroke:0;text-shadow:none;padding:.04em .14em 0;
  display:inline-block;line-height:1;border-radius:6px;transform:rotate(-1.5deg);}
.manch .al{background:var(--th-alerta);color:#fff;-webkit-text-stroke:0;text-shadow:none;padding:0 .14em;
  box-decoration-break:clone;-webkit-box-decoration-break:clone;border-radius:6px;}
.prova{position:absolute;display:flex;align-items:center;justify-content:center;background:#fff;border-radius:28px;
  border:10px solid var(--th-destaque);box-shadow:0 18px 40px rgba(0,0,0,.55);}
.emoji{font-family:"Noto Color Emoji",sans-serif;}
.num{font-family:"Anton",sans-serif;color:#111;}
.tag{position:absolute;left:26px;top:22px;padding:8px 16px;border-radius:10px;background:rgba(0,0,0,.72);color:#fff;
  font:700 22px "Inter",sans-serif;letter-spacing:.06em;text-transform:uppercase;display:flex;gap:10px;align-items:center;}
.tag img{height:30px;}
.tag.logo-so{background:rgba(0,0,0,.55);padding:10px 14px;}
.tag.logo-so img{height:46px;display:block;}
.tag.embaixo{top:auto;bottom:22px;}
.nw{white-space:nowrap;}
.numgig{font-family:"Anton",sans-serif;text-transform:uppercase;color:var(--th-destaque);-webkit-text-stroke:9px #000;paint-order:stroke fill;
  text-shadow:0 10px 0 rgba(0,0,0,.5);line-height:.9;white-space:nowrap;}
"""


def figurinha(png, x, y, altura_rosto, extra=""):
    """<img> da pessoa recortada com o centro do rosto em (x, y) da thumb 1280x720, em fração,
    e o rosto com altura_rosto da altura da thumb. Sem o .json do recorte, cai num encaixe padrão."""
    import json
    meta = Path(png).with_suffix(".json")
    if not meta.exists():
        return f'<img class="figurinha" src="{_uri(png)}" style="right:-30px;bottom:-6px;height:100%{extra}">'
    d = json.loads(meta.read_text())
    alt = altura_rosto * 720 / d["rh"]
    larg = alt * d["w"] / d["h"]
    left = x * 1280 - d["rx"] * larg
    top = y * 720 - d["ry"] * alt
    return (f'<img class="figurinha" src="{_uri(png)}" style="left:{left:.0f}px;top:{top:.0f}px;'
            f'width:{larg:.0f}px;height:{alt:.0f}px;max-width:none{extra}">')


def _base(m, fundo, modo="desfoque"):
    cores = m.get("thumb", {})
    estilo = (f"--th-destaque:{cores.get('destaque', AMARELO)};--th-alerta:{cores.get('alerta', VERMELHO)};"
              f"--th-fonte:'{cores.get('fonte', 'Anton')}';")
    tag = m["canal"]["nome"]
    logo = M.logo_abs(m)
    tag_html = (f'<div class="tag logo-so"><img src="{_uri(logo)}"></div>' if logo
                else f'<div class="tag">{html.escape(tag)}</div>')
    return estilo, f'<div class="bg {modo}" style="background-image:url(\'{_uri(fundo)}\')"></div>', tag_html


def manchete(m, s):
    """s = {texto, pessoa, fundo, elemento?}"""
    estilo, bg, tag = _base(m, s["fundo"], "nitido" if s.get("fundo_nitido") else "desfoque")
    el = elemento_html(s.get("elemento"), 210)
    prova = (f'<div class="prova" style="left:40px;top:96px;width:210px;height:210px;transform:rotate(-5deg)">{el}</div>'
             if el else "")
    corpo = f"""<div class="th" style="{estilo}">{bg}<div class="escurece-esq"></div><div class="escurece-baixo"></div>
{figurinha(s['pessoa'], .74, .36, .40)}
{prova}{tag}
<div class="manch" data-caber="70" style="position:absolute;left:44px;bottom:38px;width:700px;max-height:{320 if el else 420}px;font-size:128px">{_t(s['texto'])}</div>
</div>"""
    return {"html": corpo, "largura": 1280, "altura": 720}


def prova(m, s):
    """s = {texto, pessoa, pessoa2?, fundo, elemento}"""
    estilo, bg, tag = _base(m, s["fundo"])
    el = elemento_html(s.get("elemento"), 300)
    p2 = figurinha(s["pessoa2"], .82, .52, .34) if s.get("pessoa2") else ""
    corpo = f"""<div class="th" style="{estilo}">{bg}<div class="vinheta"></div>
{figurinha(s['pessoa'], .19, .52, .34)}{p2}
<div class="prova" style="left:50%;top:330px;width:300px;height:300px;margin-left:-150px;transform:rotate(3deg)">{el}</div>
{tag.replace('class="tag', 'class="tag embaixo', 1)}
<div class="manch" data-caber="60" style="position:absolute;left:0;right:0;top:40px;text-align:center;font-size:112px;padding:0 120px">{_t(s['texto'])}</div>
</div>"""
    return {"html": corpo, "largura": 1280, "altura": 720}


SETA = """<svg viewBox="0 0 220 140" style="position:absolute;{pos};width:220px;height:140px;overflow:visible">
<path d="M10 20 C 90 0, 170 30, 190 110" fill="none" stroke="{cor}" stroke-width="16" stroke-linecap="round"/>
<path d="M150 98 L192 122 L205 74" fill="none" stroke="{cor}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/></svg>"""


def numero(m, s):
    """s = {numero, texto, pessoa, fundo, emoji?, elemento?}"""
    estilo, bg, tag = _base(m, s["fundo"])
    emoji = (f'<div style="position:absolute;left:560px;top:70px;width:150px;height:150px;transform:rotate(10deg);'
             f'filter:drop-shadow(0 10px 16px rgba(0,0,0,.5))">{svg_emoji(s["emoji"])}</div>') if s.get("emoji") else ""
    el = elemento_html(s.get("elemento"), 170)
    chip = f'<div class="prova" style="left:44px;top:84px;width:170px;height:170px;transform:rotate(-6deg)">{el}</div>' if el else ""
    seta = SETA.format(pos="left:520px;top:440px", cor=m.get("thumb", {}).get("destaque", AMARELO))
    corpo = f"""<div class="th" style="{estilo}">{bg}<div class="escurece-esq"></div>
{figurinha(s['pessoa'], .75, .38, .40)}
{chip}{tag}
<div class="numgig" data-caber="120" style="position:absolute;left:40px;top:250px;width:640px;font-size:230px;transform:rotate(-4deg)">{html.escape(s['numero'])}</div>
<div class="manch" style="position:absolute;left:44px;bottom:40px;width:620px;font-size:78px">{_t(s['texto'])}</div>
{emoji}{seta}
</div>"""
    return {"html": corpo, "largura": 1280, "altura": 720}


ESTILOS = {"manchete": manchete, "prova": prova, "numero": numero}


def desenhar(m, specs, pasta):
    """specs = [{estilo, saida, ...}]. Desenha todas numa chamada ao Chrome."""
    specs = [{k: v for k, v in s.items() if v is not None} for s in specs]
    from . import artes as A
    itens = [{**ESTILOS[s["estilo"]](m, s), "saida": s["saida"]} for s in specs]
    A.desenhar(m, itens, pasta, css_extra=css_fontes() + CSS)


# ------------------------------------------------------------------ pessoas e lote automático

_RECONHECE = None


def _assinatura_do_rosto(jpg):
    """Assinatura (embedding) do maior rosto da imagem, com os modelos oficiais do OpenCV
    (YuNet para achar, SFace para reconhecer). None quando não acha rosto."""
    import cv2
    from .comum import MODELOS
    global _RECONHECE
    if _RECONHECE is None:
        _RECONHECE = (cv2.FaceDetectorYN.create(str(MODELOS / "face_detection_yunet_2023mar.onnx"), "", (320, 320), 0.8),
                      cv2.FaceRecognizerSF.create(str(MODELOS / "face_recognition_sface_2021dec.onnx"), ""))
    det, rec = _RECONHECE
    img = cv2.imread(str(jpg))
    h, w = img.shape[:2]
    det.setInputSize((w, h))
    _, faces = det.detect(img)
    if faces is None or not len(faces):
        return None
    face = max(faces, key=lambda f: f[2] * f[3])
    return rec.feature(rec.alignCrop(img, face)).flatten()


MESMA_PESSOA = 0.363  # limiar de cosseno recomendado para o SFace


def escolher_pessoas(analise, video, pasta, amostras=36):
    """Melhor quadro de cada pessoa do corte, separando as pessoas pelo rosto (SFace).

    Olha o corte inteiro (amostras espalhadas no tempo, não só as mais expressivas, porque o
    apresentador fala menos e quase nunca está entre as mais expressivas). Em cada pessoa fica o
    quadro de expressão mais forte. Pessoa principal é a que mais aparece.
    Devolve [(recorte_png, quadro_jpg)], uma ou duas entradas."""
    import numpy as np
    from . import fotos
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    validas = [(a["t"], r) for a in analise["amostras"] for r in a["rostos"][:1]
               if r["h"] >= 0.12 and not r["piscando"]]
    if not validas:
        return []
    passo = max(1, len(validas) // amostras)
    grupos = []  # [{"centro": vetor, "itens": [...]}]
    for k, (t, r) in enumerate(validas[::passo][:amostras]):
        jpg = fotos.quadro(video, t, pasta / f"cand-{k:02d}.jpg")
        v = _assinatura_do_rosto(jpg)
        if v is None:
            continue
        v = v / (np.linalg.norm(v) + 1e-9)
        item = {"jpg": jpg, "nota": r["expr"] * (0.6 + r["h"]), "t": t}
        sims = [float(g["centro"] @ v) for g in grupos]
        if sims and max(sims) >= MESMA_PESSOA:
            g = grupos[int(np.argmax(sims))]
            g["itens"].append(item)
            c = g["centro"] * (len(g["itens"]) - 1) + v
            g["centro"] = c / (np.linalg.norm(c) + 1e-9)
        else:
            grupos.append({"centro": v, "itens": [item]})
    grupos = sorted([g["itens"] for g in grupos if len(g["itens"]) >= 2], key=lambda g: -len(g))
    out = []
    for i, g in enumerate(grupos[:2]):
        for melhor in sorted(g, key=lambda c: -c["nota"])[:3]:
            png = fotos.recortar_pessoa(melhor["jpg"], pasta / f"pessoa-{i + 1}.png", "maior")
            if png:
                out.append((png, melhor["jpg"]))
                break
    return out


def lote_do_corte(m, c, pessoas, pub, n=3):
    """Specs das thumbs do corte. Usa c["thumbs"] quando existe, senão monta a partir de thumb_textos
    no estilo padrão do canal. Prova sem segunda pessoa vira manchete."""
    if not pessoas:
        return []
    (p1, q1), seg = pessoas[0], (pessoas[1] if len(pessoas) > 1 else None)
    padrao = m.get("thumb", {}).get("estilo", "manchete")
    specs = c.get("thumbs") or [{"estilo": padrao, "texto": t} for t in (c.get("thumb_textos") or [c.get("gancho", "")])]
    out = []
    for k, sp in enumerate(specs[:n]):
        estilo = sp.get("estilo", padrao)
        if estilo == "prova" and not seg:
            estilo = "manchete"
        out.append({**sp, "estilo": estilo, "pessoa": str(p1), "fundo": str(q1),
                    "pessoa2": str(seg[0]) if (seg and estilo == "prova") else None,
                    "saida": str(Path(pub) / f"thumb-{k + 1}.jpg")})
    return out
