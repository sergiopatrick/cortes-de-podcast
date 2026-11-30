"""Onboarding da identidade visual. Roda uma vez por canal, conduzido pelo comando /onboarding.

  paleta <imagem>                       cores dominantes de um logo ou print de referência
  previa <canal> <direcoes.yaml> [--quadro img.jpg]
                                        desenha as direções A, B e C aplicadas a um Short, a uma
                                        cartela, a uma legenda e a uma thumb, lado a lado
  aplicar <canal> <direcoes.yaml> <letra>
                                        grava canais/<canal>/marca.yaml com a direção escolhida

direcoes.yaml
  base:      canal, logo, tom (o que não muda entre as direções)
  direcoes:  A, B e C, cada uma com nome, cores, fontes e legenda
"""
import argparse
from copy import deepcopy
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from . import artes as A
from . import marca as M
from .comum import CANAIS, gravar_yaml, ler_yaml


def paleta(imagem, n=6):
    img = Image.open(imagem).convert("RGBA")
    img.thumbnail((300, 300))
    px = [p[:3] for p in img.getdata() if p[3] > 200]
    if not px:
        return []
    base = Image.new("RGB", (len(px), 1))
    base.putdata(px)
    q = base.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[: n * 3]
    contagem = sorted(q.getcolors(), reverse=True)
    out = []
    for qtd, idx in contagem:
        r, g, b = pal[idx * 3: idx * 3 + 3]
        out.append({"hex": f"#{r:02X}{g:02X}{b:02X}", "fatia": round(qtd / len(px), 3),
                    "contraste_branco": round(M.contraste(f"#{r:02X}{g:02X}{b:02X}", "#FFFFFF"), 1),
                    "contraste_preto": round(M.contraste(f"#{r:02X}{g:02X}{b:02X}", "#000000"), 1)})
    return out


def _quadro_neutro(destino):
    """Sem quadro do podcast ainda, a prévia usa um fundo neutro com duas silhuetas."""
    img = Image.new("RGB", (1920, 1080), "#2A2B30")
    d = ImageDraw.Draw(img)
    for cx in (620, 1300):
        d.ellipse((cx - 120, 250, cx + 120, 530), fill="#5A5C63")
        d.rounded_rectangle((cx - 260, 560, cx + 260, 1080), radius=120, fill="#45474E")
    img = img.filter(ImageFilter.GaussianBlur(3))
    img.save(destino, quality=90)
    return destino


def _marca_da_direcao(canal, base, direcao):
    m = M._mesclar(M.PADRAO, deepcopy(base))
    m = M._mesclar(m, {k: v for k, v in direcao.items() if k != "nome"})
    m["_pasta"] = str(CANAIS / canal)
    return m


def previa(canal, arq_direcoes, quadro=None):
    d = ler_yaml(arq_direcoes)
    pasta = CANAIS / canal / "onboarding"
    pasta.mkdir(parents=True, exist_ok=True)
    quadro = Path(quadro) if quadro else _quadro_neutro(pasta / "quadro-neutro.jpg")
    nome_canal = d["base"].get("canal", {}).get("nome", canal)
    paineis = []
    for letra, direcao in d["direcoes"].items():
        for papel in ("titulo", "texto"):
            fam = direcao.get("fontes", {}).get(papel, {}).get("familia")
            if fam and not M.arquivos_fonte(fam, 400):
                M.instalar_fonte(fam)
        m = _marca_da_direcao(canal, d["base"], direcao)
        problemas = M.validar(m)
        sub = pasta / f"direcao-{letra}"
        cart = {"tipo": "quem_e", "titulo": "Nome do Convidado", "fonte": "fonte da informação",
                "texto": "Uma linha sobre quem é e por que importa para esta conversa."}
        A.desenhar(m, [
            {**A.gancho_short(m, "O gancho do corte com *uma palavra* em destaque", f"Corte do {nome_canal}"), "saida": f"{sub}/gancho.png"},
            {**A.legenda(m, ["A", "LEGENDA", "ASSIM"], 1), "saida": f"{sub}/leg.png"},
            {**A.cartela_short(m, cart, quadro), "saida": f"{sub}/cartela.png"},
            {**A.thumb_horizontal(m, "Três palavras *fortes*", quadro=quadro), "saida": f"{sub}/thumb.jpg"},
        ], sub)
        q = Image.open(quadro).convert("RGBA").resize((1920, 1080))
        w = int(1080 * 9 / 16)
        x = (1920 - w) // 2
        s = q.crop((x, 0, x + w, 1080)).resize((1080, 1920))
        yleg = int(1920 * m["legenda"]["altura"]) - 180
        s1 = s.copy()
        s1.alpha_composite(Image.open(f"{sub}/gancho.png"), (0, 0))
        s1.alpha_composite(Image.open(f"{sub}/leg.png"), (0, yleg))
        s2 = s.copy()
        s2.alpha_composite(Image.open(f"{sub}/cartela.png"), (0, 0))
        s2.alpha_composite(Image.open(f"{sub}/leg.png"), (0, yleg))
        painel = Image.new("RGB", (1080 * 2 + 1920 + 120, 1920 + 200), "#FFFFFF")
        painel.paste(s1, (0, 200))
        painel.paste(s2, (1120, 200))
        painel.paste(Image.open(f"{sub}/thumb.jpg").resize((1920, 1080)), (2240, 200))
        dr = ImageDraw.Draw(painel)
        fonte = _fonte_rotulo(110)
        dr.text((0, 30), f"{letra}  {direcao.get('nome', '')}", fill="#16161A", font=fonte)
        if problemas:
            dr.text((2240, 1340), "Ajustar antes de usar", fill="#A23B3B", font=_fonte_rotulo(60))
            for i, p in enumerate(problemas[:6]):
                dr.text((2240, 1430 + i * 70), p[:70], fill="#55555C", font=_fonte_rotulo(44))
        painel.thumbnail((2600, 2600))
        painel.save(pasta / f"direcao-{letra}.jpg", quality=88)
        paineis.append(pasta / f"direcao-{letra}.jpg")
    # folha única com as três, uma embaixo da outra
    imgs = [Image.open(p) for p in paineis]
    folha = Image.new("RGB", (max(i.width for i in imgs), sum(i.height for i in imgs) + 60 * len(imgs)), "#FFFFFF")
    y = 0
    for i in imgs:
        folha.paste(i, (0, y))
        y += i.height + 60
    folha.thumbnail((2000, 4000))
    folha.save(pasta / "direcoes.jpg", quality=86)
    return pasta / "direcoes.jpg", paineis


def _fonte_rotulo(tam):
    from PIL import ImageFont
    for cand in ("/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/System/Library/Fonts/Helvetica.ttc"):
        if Path(cand).exists():
            return ImageFont.truetype(cand, tam)
    return ImageFont.load_default()


def aplicar(canal, arq_direcoes, letra):
    d = ler_yaml(arq_direcoes)
    direcao = d["direcoes"][letra]
    marca = deepcopy(d["base"])
    for k in ("cores", "fontes", "legenda", "gancho"):
        if k in direcao:
            marca[k] = direcao[k]
    marca["direcao"] = f"{letra} {direcao.get('nome', '')}".strip()
    gravar_yaml(CANAIS / canal / "marca.yaml", marca)
    m = M.carregar(canal)
    return M.validar(m)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p1 = sub.add_parser("paleta")
    p1.add_argument("imagem")
    p2 = sub.add_parser("previa")
    p2.add_argument("canal")
    p2.add_argument("direcoes")
    p2.add_argument("--quadro")
    p3 = sub.add_parser("aplicar")
    p3.add_argument("canal")
    p3.add_argument("direcoes")
    p3.add_argument("letra")
    a = ap.parse_args()
    if a.cmd == "paleta":
        for c in paleta(a.imagem):
            print(c)
    elif a.cmd == "previa":
        folha, _ = previa(a.canal, a.direcoes, a.quadro)
        print(folha)
    else:
        erros = aplicar(a.canal, a.direcoes, a.letra)
        print("marca gravada" + ("" if not erros else "\nproblemas:\n- " + "\n- ".join(erros)))


if __name__ == "__main__":
    main()
