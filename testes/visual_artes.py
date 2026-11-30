"""Folha de conferência visual de todas as artes de um canal, sobre um quadro de vídeo.

uso: .venv/bin/python -m testes.visual_artes <canal> <quadro.jpg> [saida.jpg]
Não é teste automático. Serve para olhar o desenho depois de mexer em artes.py ou na marca.
"""
import sys
from pathlib import Path

from PIL import Image, ImageFilter

from motor import artes as A
from motor import marca as M


def main():
    canal, quadro = sys.argv[1], sys.argv[2]
    saida = Path(sys.argv[3] if len(sys.argv) > 3 else f".trabalho/folha-{canal}.jpg")
    d = saida.parent / f"artes-{canal}"
    m = M.carregar(canal)
    c1 = {"tipo": "quem_e", "titulo": "Nome da Pessoa", "fonte": "fonte da informação",
          "texto": "Uma linha sobre quem é e por que importa para esta conversa, com no máximo duas frases curtas."}
    c2 = {"tipo": "numero", "titulo": "28 anos", "fonte": "fonte do número",
          "texto": "é o tempo que a comparação leva, de *1961* a 1989."}
    A.desenhar(m, [
        {**A.legenda(m, ["UMA", "LEGENDA", "AQUI"], 1), "saida": f"{d}/leg.png"},
        {**A.legenda(m, ["UMA", "LEGENDA", "AQUI"], 1, "horizontal"), "saida": f"{d}/leg-h.png"},
        {**A.gancho_short(m, "O gancho do corte com *uma palavra* em destaque", "Corte do Podcast Exemplo · com Nome da Pessoa"), "saida": f"{d}/gancho.png"},
        {**A.cartela_short(m, c1, quadro), "saida": f"{d}/cartela-short.png"},
        {**A.cartela_horizontal(m, c1, quadro), "saida": f"{d}/cartela-h.png"},
        {**A.cartela_horizontal(m, c2), "saida": f"{d}/cartela-num.png"},
        {**A.credito_horizontal(m, "Podcast Exemplo", "Nome da Pessoa", "O assunto do corte"), "saida": f"{d}/credito.png"},
        {**A.thumb_horizontal(m, "Três palavras *fortes*", quadro=quadro), "saida": f"{d}/thumb.jpg"},
    ], d)
    q = Image.open(quadro).convert("RGBA").resize((1920, 1080))
    hb = q.filter(ImageFilter.GaussianBlur(18))
    h1 = Image.alpha_composite(hb, Image.open(f"{d}/cartela-h.png"))
    h2 = Image.alpha_composite(q, Image.open(f"{d}/credito.png"))
    h2.alpha_composite(Image.open(f"{d}/leg-h.png"), (0, 1080 - 260))
    h3 = Image.alpha_composite(hb, Image.open(f"{d}/cartela-num.png"))
    w = int(1080 * 9 / 16)
    x = (1920 - w) // 2
    s = q.crop((x, 0, x + w, 1080)).resize((1080, 1920))
    yleg = int(1920 * m["legenda"]["altura"]) - 180
    s1 = s.copy()
    s1.alpha_composite(Image.open(f"{d}/gancho.png"), (0, 0))
    s1.alpha_composite(Image.open(f"{d}/leg.png"), (0, yleg))
    s2 = s.copy()
    s2.alpha_composite(Image.open(f"{d}/cartela-short.png"), (0, 0))
    s2.alpha_composite(Image.open(f"{d}/leg.png"), (0, yleg))
    folha = Image.new("RGB", (3900, 2220 + 1920), "white")
    for img, pos in ((h1, (0, 0)), (h2, (1980, 0)), (h3, (0, 1140)),
                     (Image.open(f"{d}/thumb.jpg").resize((1920, 1080)), (1980, 1140)),
                     (s1, (0, 2220)), (s2, (1140, 2220))):
        folha.paste(img, pos)
    folha.thumbnail((2000, 2000))
    folha.save(saida, quality=85)
    print(saida)


if __name__ == "__main__":
    main()
