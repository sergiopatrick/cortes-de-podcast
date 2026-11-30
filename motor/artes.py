"""Modelos visuais em HTML. Cada função devolve um item para o desenhista (render/artes.mjs).

Regras de desenho, do documento aprovado: fundo escuro liso ou vídeo desfocado, uma cor de
destaque só, letra grande e forte, rótulo em caixa alta pequena, sem traço decorativo nem barra
lateral, mesmo layout em toda cartela. Texto entre *asteriscos* sai na cor de destaque.
"""
import html
import re
import tempfile
from pathlib import Path

from . import marca as M
from .comum import NODE, RAIZ, gravar_json, rodar

# Zonas seguras do Short (a interface do YouTube cobre o topo, a base e a coluna da direita)
SHORT_W, SHORT_H = 1080, 1920
HOR_W, HOR_H = 1920, 1080


def _t(texto):
    """Escapa e troca *trecho* por destaque."""
    t = html.escape(str(texto or ""))
    return re.sub(r"\*(.+?)\*", r'<em class="hl">\1</em>', t)


def _img(caminho):
    return Path(caminho).resolve().as_uri() if caminho else ""


def cor_legenda(m):
    """Legenda sempre clara sobre vídeo, mesmo quando a marca é de fundo claro."""
    return m["cores"]["texto"] if M._lum(m["cores"]["texto"]) > 0.6 else "#FFFFFF"


def css(m):
    leg = cor_legenda(m)
    caixa = "uppercase" if m["legenda"].get("caixa_alta", True) else "none"
    return M.css_base(m) + f"""
.hl{{font-style:normal;color:var(--destaque);}}
.rot{{font-family:var(--f-texto);font-weight:700;text-transform:uppercase;letter-spacing:.14em;color:var(--destaque);}}
.tit{{font-family:var(--f-titulo);font-weight:var(--p-titulo);line-height:1.04;letter-spacing:-.01em;}}
.cartao{{background:color-mix(in srgb,var(--fundo) 93%,transparent);border-radius:32px;}}
.suave{{color:var(--suave);}}
.foto{{object-fit:cover;border-radius:22px;display:block;background:color-mix(in srgb,var(--texto) 10%,transparent);}}
.logo{{display:block;object-fit:contain;}}
/* legenda */
.leg{{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;text-align:center;}}
.leg p{{font-family:var(--f-titulo);font-weight:var(--p-titulo);color:{leg};text-transform:{caixa};line-height:1.06;
letter-spacing:-.005em;text-shadow:0 4px 22px rgba(0,0,0,.55),0 1px 3px rgba(0,0,0,.65);
-webkit-text-stroke:2px rgba(0,0,0,.28);paint-order:stroke fill;}}
.leg .on{{color:var(--destaque);}}
"""


# ---------------------------------------------------------------- legenda

def legenda(m, palavras, ativa, formato="short"):
    """Um estado da legenda. palavras = lista de str, ativa = índice da palavra sendo dita."""
    tam = m["legenda"].get("tamanho", 78) if formato == "short" else 56
    w, h = (SHORT_W, 360) if formato == "short" else (HOR_W, 220)
    pad = 80 if formato == "short" else 260
    spans = " ".join(f'<span class="{"on" if i == ativa else ""}">{html.escape(p)}</span>' for i, p in enumerate(palavras))
    corpo = f'<div class="leg" style="padding:0 {pad}px"><p style="font-size:{tam}px">{spans}</p></div>'
    return {"html": corpo, "largura": w, "altura": h}


# ---------------------------------------------------------------- gancho e crédito

TOPO_CARTAO = 150    # cartão no topo, abaixo dos ícones do Short
MEIO_CARTAO = 700    # cartão descido, quando o rosto está alto no quadro


def gancho_short(m, gancho, credito, topo=TOPO_CARTAO):
    """Gancho grande e a linha de crédito do podcast nos primeiros segundos do Short."""
    logo = M.logo_abs(m)
    logo_html = f'<img class="logo" src="{_img(logo)}" style="height:54px;max-width:220px">' if logo else ""
    corpo = f"""
<div class="cartao" style="position:absolute;left:56px;right:56px;top:{topo}px;padding:40px 46px 36px">
  <div class="tit" data-caber="44" style="font-size:66px;max-height:210px;overflow:hidden">{_t(gancho)}</div>
  <div style="display:flex;align-items:center;gap:20px;margin-top:26px">
    {logo_html}<div class="suave" style="font-size:29px;line-height:1.25">{_t(credito)}</div>
  </div>
</div>"""
    return {"html": corpo, "largura": SHORT_W, "altura": topo + 560}


def credito_horizontal(m, podcast, convidado, assunto):
    """Terço inferior nos primeiros segundos do corte horizontal."""
    logo = M.logo_abs(m)
    logo_html = f'<img class="logo" src="{_img(logo)}" style="height:72px;max-width:240px">' if logo else ""
    corpo = f"""
<div class="cartao" style="position:absolute;left:80px;bottom:290px;max-width:1100px;padding:34px 44px;display:flex;gap:34px;align-items:center">
  {logo_html}
  <div>
    <div class="rot" style="font-size:24px">{_t(podcast)}</div>
    <div class="tit" style="font-size:54px;margin-top:8px">{_t(convidado)}</div>
    <div class="suave" style="font-size:30px;margin-top:10px">{_t(assunto)}</div>
  </div>
</div>"""
    return {"html": corpo, "largura": HOR_W, "altura": HOR_H}


def marca_dagua(m, canto="direita"):
    """Logo fixo no topo do horizontal. canto="esquerda" quando o original já ocupa o canto direito (QR, placar)."""
    logo = M.logo_abs(m)
    if not logo:
        return None
    lado = "left" if canto == "esquerda" else "right"
    corpo = f'<img class="logo" src="{_img(logo)}" style="position:absolute;{lado}:64px;top:52px;height:70px;max-width:260px;opacity:.88">'
    return {"html": corpo, "largura": HOR_W, "altura": HOR_H}


# ---------------------------------------------------------------- cartelas

ROTULOS = {"quem_e": "Quem é", "o_que_e": "O que é", "numero": "Em números", "contexto": "Contexto"}


TAMANHOS = {
    "horizontal": {"rot": 28, "tit": 96, "num": 150, "txt": 42, "fonte": 23, "tit_max": 210, "txt_max": 230},
    "short": {"rot": 24, "tit": 62, "num": 104, "txt": 36, "fonte": 22, "tit_max": 140, "txt_max": 200},
}


def _miolo_cartela(c, formato):
    """Conteúdo de texto comum às duas versões."""
    z = TAMANHOS[formato]
    tipo = c["tipo"]
    rot = c.get("rotulo") or ROTULOS.get(tipo, "")
    fonte = f'<div class="suave" style="font-size:{z["fonte"]}px;margin-top:{int(z["fonte"] * 1.1)}px">Fonte {_t(c["fonte"])}</div>' if c.get("fonte") else ""
    if tipo == "numero":
        return f"""<div class="rot" style="font-size:{z["rot"]}px">{_t(rot)}</div>
<div class="tit hl" data-caber="60" style="font-size:{z["num"]}px;margin-top:6px;white-space:nowrap;overflow:hidden">{_t(c["titulo"])}</div>
<div data-caber="24" style="font-size:{z["txt"]}px;line-height:1.3;margin-top:10px;max-height:{z["txt_max"]}px;overflow:hidden">{_t(c["texto"])}</div>{fonte}"""
    return f"""<div class="rot" style="font-size:{z["rot"]}px">{_t(rot)}</div>
<div class="tit" data-caber="40" style="font-size:{z["tit"]}px;margin-top:10px;max-height:{z["tit_max"]}px;overflow:hidden">{_t(c["titulo"])}</div>
<div data-caber="24" style="font-size:{z["txt"]}px;line-height:1.3;margin-top:16px;max-height:{z["txt_max"]}px;overflow:hidden">{_t(c["texto"])}</div>{fonte}"""


def cartela_horizontal(m, c, foto=None):
    """Tela cheia sobre o vídeo desfocado (o desfoque é do ffmpeg). Fundo da marca translúcido."""
    foto_html = f'<img class="foto" src="{_img(foto)}" style="width:440px;height:550px;flex:none">' if foto else ""
    corpo = f"""
<div style="position:absolute;inset:0;background:color-mix(in srgb,var(--fundo) 62%,transparent)"></div>
<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:80px;padding:0 180px">
  {foto_html}
  <div style="flex:1;max-width:{900 if foto else 1300}px">{_miolo_cartela(c, "horizontal")}</div>
</div>"""
    return {"html": corpo, "largura": HOR_W, "altura": HOR_H}


def cartela_short(m, c, foto=None, topo=TOPO_CARTAO):
    """Cartão no Short, no topo ou descido para o meio, sem cobrir os olhos nem a legenda."""
    foto_html = f'<img class="foto" src="{_img(foto)}" style="width:230px;height:290px;flex:none">' if foto else ""
    corpo = f"""
<div class="cartao" style="position:absolute;left:56px;right:56px;top:{topo}px;padding:40px;display:flex;gap:36px;align-items:flex-start">
  {foto_html}
  <div style="flex:1;min-width:0">{_miolo_cartela(c, "short")}</div>
</div>"""
    return {"html": corpo, "largura": SHORT_W, "altura": topo + 620}


# ---------------------------------------------------------------- thumbs

def thumb_horizontal(m, texto, recorte=None, quadro=None):
    """1280x720. Pessoa recortada à direita sobre o fundo da marca, 2 a 4 palavras à esquerda."""
    logo = M.logo_abs(m)
    logo_html = f'<img class="logo" src="{_img(logo)}" style="position:absolute;left:64px;bottom:48px;height:56px;max-width:220px">' if logo else ""
    if recorte:
        pessoa = f'<img src="{_img(recorte)}" style="position:absolute;right:-10px;bottom:0;height:100%;max-width:56%;object-fit:contain;object-position:bottom right">'
        fundo = 'background:var(--fundo)'
    elif quadro:
        pessoa = ""
        fundo = (f"background:linear-gradient(90deg,var(--fundo) 0%,var(--fundo) 38%,"
                 f"color-mix(in srgb,var(--fundo) 0%,transparent) 70%),url('{_img(quadro)}') right center/cover")
    else:
        pessoa, fundo = "", "background:var(--fundo)"
    sombra = "none" if M._lum(m["cores"]["fundo"]) > 0.5 else "0 4px 30px rgba(0,0,0,.35)"
    brilho = ('<div style="position:absolute;right:120px;top:90px;width:560px;height:560px;border-radius:50%;'
              'background:var(--destaque);opacity:.16;filter:blur(40px)"></div>') if recorte else ""
    corpo = f"""
<div style="position:absolute;inset:0;{fundo}"></div>{brilho}{pessoa}
<div style="position:absolute;left:64px;top:70px;width:{560 if recorte else 640}px;height:470px;display:flex;align-items:center">
<div class="tit" data-caber="60" style="width:100%;max-height:470px;overflow:hidden;font-size:118px;text-transform:uppercase;line-height:.98;
text-shadow:{sombra}">{_t(texto)}</div></div>{logo_html}"""
    return {"html": corpo, "largura": 1280, "altura": 720}


def capa_short(m, gancho, recorte=None, quadro=None):
    """1080x1920, para quando o canal puder subir capa de Short."""
    img = (f'<img src="{_img(recorte)}" style="position:absolute;left:50%;transform:translateX(-50%);bottom:520px;height:1080px;object-fit:contain">'
           if recorte else (f'<img src="{_img(quadro)}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:.9">' if quadro else ""))
    corpo = f"""
<div style="position:absolute;inset:0;background:var(--fundo)"></div>{img}
<div style="position:absolute;left:70px;right:70px;bottom:520px;height:330px;display:flex;align-items:flex-end">
<div class="tit" data-caber="60" style="width:100%;max-height:330px;overflow:hidden;font-size:104px;text-transform:uppercase;
text-shadow:0 6px 30px rgba(0,0,0,.5)">{_t(gancho)}</div></div>"""
    return {"html": corpo, "largura": SHORT_W, "altura": SHORT_H}


# ---------------------------------------------------------------- desenhista

ALTURA_TIRA = 15000  # limite de altura de uma foto de tela do Chrome, com folga


def desenhar(m, itens, pasta_trabalho=None, css_extra=""):
    """Desenha a lista de itens (cada um com 'saida') numa chamada só ao Chrome.

    PNGs do mesmo tamanho (os quadros de legenda) saem em tiras, dezenas empilhadas numa foto de
    tela só, e são recortados depois. Cada foto de tela custa uns 50 ms, então isso é o que deixa
    um corte de 10 minutos, com mais de mil quadros de legenda, desenhar em segundos."""
    from PIL import Image
    itens = [i for i in itens if i]
    if not itens:
        return
    pasta = Path(pasta_trabalho or tempfile.mkdtemp(prefix="artes-"))
    pasta.mkdir(parents=True, exist_ok=True)
    grupos, avulsos = {}, []
    for i in itens:
        if str(i["saida"]).lower().endswith(".png"):
            grupos.setdefault((i["largura"], i["altura"]), []).append(i)
        else:
            avulsos.append(i)
    lote, tiras = [], []
    for (w, h), grupo in grupos.items():
        if len(grupo) < 4:
            avulsos += grupo
            continue
        por_tira = max(1, ALTURA_TIRA // h)
        for k in range(0, len(grupo), por_tira):
            parte = grupo[k:k + por_tira]
            arq = pasta / f"tira-{w}x{h}-{k // por_tira:03d}.png"
            html = "".join(f'<div style="position:relative;width:{w}px;height:{h}px;overflow:hidden">{i["html"]}</div>' for i in parte)
            lote.append({"html": html, "largura": w, "altura": h * len(parte), "saida": str(arq)})
            tiras.append((arq, h, parte))
    lote += [{**i, "saida": str(Path(i["saida"]).resolve())} for i in avulsos]
    arq_lote = pasta / "lote-artes.json"
    gravar_json(arq_lote, {"css": css(m) + css_extra, "fontes": M.fontes_para_render(m), "itens": lote})
    rodar([NODE, str(RAIZ / "render" / "artes.mjs"), str(arq_lote)])
    for arq, h, parte in tiras:
        tira = Image.open(arq)
        for j, i in enumerate(parte):
            Path(i["saida"]).parent.mkdir(parents=True, exist_ok=True)
            tira.crop((0, j * h, tira.width, (j + 1) * h)).save(i["saida"], compress_level=1)
        arq.unlink()
