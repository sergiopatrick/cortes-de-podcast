"""Kit visual do canal no YouTube, gerado a partir da marca (cores, fontes) e de dois desenhos HTML
do logo (horizontal e símbolo quadrado), que cada canal define no seu onboarding.

Tamanhos do YouTube
  foto de perfil  800 x 800, aparece em círculo
  banner          2560 x 1440, só a área segura do meio (1546 x 423) aparece em todo aparelho
  marca d'água    150 x 150 ou maior, PNG transparente, no canto do vídeo
"""
from pathlib import Path

from . import artes as A

BANNER_W, BANNER_H = 2560, 1440
SEGURA_W, SEGURA_H = 1546, 423


def kit(m, logo_html, simbolo_html, slogan, linha2, pasta, fundo_banner="", escala_logo=0.58, escala_perfil=0.74):
    """Desenha logo.png, simbolo.png, perfil.png, banner.png e marca-dagua.png em pasta."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    c = m["cores"]
    itens = [
        {"html": f'<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center">{logo_html}</div>',
         "largura": 1800, "altura": 700, "saida": str(pasta / "logo.png")},
        {"html": f'<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center">{simbolo_html}</div>',
         "largura": 1024, "altura": 1024, "saida": str(pasta / "simbolo.png")},
        {"html": f'<div style="position:absolute;inset:0;background:{c["fundo"]};display:flex;align-items:center;justify-content:center">'
                 f'<div style="transform:scale({escala_perfil})">{simbolo_html}</div></div>',
         "largura": 1024, "altura": 1024, "saida": str(pasta / "perfil.png")},
        {"html": f'''<div style="position:absolute;inset:0;background:{c["fundo"]};{fundo_banner}"></div>
<div style="position:absolute;left:{(BANNER_W - SEGURA_W) // 2}px;top:{(BANNER_H - SEGURA_H) // 2}px;width:{SEGURA_W}px;height:{SEGURA_H}px;
display:flex;align-items:center;justify-content:space-between;gap:70px;padding:0 56px">
  <div style="flex:1;min-width:0;display:flex;align-items:center"><div style="transform:scale({escala_logo});transform-origin:left center;
white-space:nowrap">{logo_html}</div></div>
  <div style="text-align:right;flex:none;width:660px">
    <div class="tit" style="font-size:72px;color:{c["texto"]};line-height:1.04">{A._t(slogan)}</div>
    <div style="font-size:36px;color:{c["suave"]};margin-top:20px;font-weight:600;line-height:1.25">{A._t(linha2)}</div>
  </div>
</div>''', "largura": BANNER_W, "altura": BANNER_H, "saida": str(pasta / "banner.png")},
        {"html": f'<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;opacity:.92">'
                 f'<div style="transform:scale(.3)">{simbolo_html}</div></div>',
         "largura": 300, "altura": 300, "saida": str(pasta / "marca-dagua.png")},
    ]
    from .thumbs import css_fontes
    A.desenhar(m, itens, pasta / "lote", css_extra=css_fontes())
    # logo e símbolo sem borda transparente, senão ficam minúsculos onde entram com altura fixa
    from PIL import Image
    for nome in ("logo", "simbolo"):
        im = Image.open(pasta / f"{nome}.png")
        caixa = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        if caixa:
            im.crop(caixa).save(pasta / f"{nome}.png")
    return {k: pasta / f"{k}.png" for k in ("logo", "simbolo", "perfil", "banner", "marca-dagua")}
