"""Identidade visual de um canal novo, em três direções A, B e C numa folha só.

Lê canais/<canal>/onboarding/direcoes.yaml, o mesmo arquivo do `motor.onboarding previa`, com quatro
campos a mais em cada direção
  logo_html     HTML do logotipo horizontal (usa as fontes da própria direção)
  simbolo_html  HTML do símbolo quadrado (perfil e marca d'água)
  slogan    frase grande do banner, com *destaque*
  linha2    frase menor do banner

Para cada direção desenha o kit do YouTube (logo, símbolo, perfil, banner, marca d'água) e a prévia
aplicada (Short com gancho e legenda, Short com cartela, thumb), e junta tudo em onboarding/identidade.jpg.
Com `--kit <letra>` copia o kit da direção escolhida para a pasta do canal.

uso
  .venv/bin/python -m ferramentas.identidade <canal> [--quadro quadro.jpg]
  .venv/bin/python -m ferramentas.identidade <canal> --kit B
"""
import argparse
import shutil

from PIL import Image, ImageDraw, ImageFont

from motor import kit as K
from motor import marca as M
from motor import onboarding as O
from motor.comum import CANAIS, ler_yaml


def _fonte(tam):
    return ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", tam)


def _instalar(direcao):
    for papel in ("titulo", "texto"):
        fam = direcao.get("fontes", {}).get(papel, {}).get("familia")
        if fam and not M.arquivos_fonte(fam, 400) and not M.arquivos_fonte(fam, direcao["fontes"][papel].get("peso", 400)):
            M.instalar_fonte(fam)


def painel(canal, letra, base, d, previa_jpg):
    pasta = CANAIS / canal / "onboarding" / letra
    m = O._marca_da_direcao(canal, base, {k: v for k, v in d.items() if not k.endswith("_html")})
    arqs = K.kit(m, d["logo_html"], d["simbolo_html"], d["slogan"], d["linha2"], pasta,
                 escala_perfil=d.get("escala_perfil", 0.74), escala_logo=d.get("escala_logo", 0.58))
    problemas = M.validar(m)
    W = 2400
    f = Image.new("RGB", (W, 1240), "#FFFFFF")
    dr = ImageDraw.Draw(f)
    dr.text((40, 26), f"{letra}  {d['nome']}", fill="#111", font=_fonte(64))
    dr.text((40, 104), d.get("ideia", ""), fill="#555", font=_fonte(30))
    if problemas:
        dr.text((1100, 40), "Ajustar " + "; ".join(problemas)[:110], fill="#A23B3B", font=_fonte(26))
    perfil = Image.open(arqs["perfil"]).convert("RGBA").resize((300, 300))
    masc = Image.new("L", (300, 300), 0)
    ImageDraw.Draw(masc).ellipse((0, 0, 300, 300), fill=255)
    f.paste(perfil, (40, 170), masc)
    f.paste(perfil.resize((88, 88)), (146, 490), masc.resize((88, 88)))
    dr.text((40, 600), "perfil, grande e no tamanho real", fill="#777", font=_fonte(22))
    f.paste(Image.open(arqs["banner"]).convert("RGB").resize((1024, 576)), (380, 170))
    dr.text((380, 756), "banner (área segura no meio)", fill="#777", font=_fonte(22))
    logo = Image.open(arqs["logo"]).convert("RGBA")
    caixa = Image.new("RGBA", (900, 350), d["cores"]["fundo"])
    logo.thumbnail((860, 330))
    caixa.alpha_composite(logo, ((900 - logo.width) // 2, (350 - logo.height) // 2))
    f.paste(caixa.convert("RGB"), (1440, 170))
    dr.text((1440, 530), "logo", fill="#777", font=_fonte(22))
    for k, nome in enumerate(("fundo", "texto", "destaque", "suave")):
        cor = d["cores"][nome]
        dr.rectangle((1440 + k * 220, 580, 1640 + k * 220, 680), fill=cor, outline="#ccc")
        dr.text((1440 + k * 220, 690), f"{nome} {cor}", fill="#555", font=_fonte(20))
    dr.text((1440, 730), f"fontes  {d['fontes']['titulo']['familia']} + {d['fontes']['texto']['familia']}",
            fill="#333", font=_fonte(26))
    p = Image.open(previa_jpg).convert("RGB")
    p = p.crop((0, int(p.height * 0.08), p.width, p.height))
    p.thumbnail((W - 80, 440))
    f.paste(p, (40, 790))
    out = pasta / "painel.jpg"
    f.save(out, quality=86)
    return out


def identidade(canal, quadro=None):
    arq = CANAIS / canal / "onboarding" / "direcoes.yaml"
    cfg = ler_yaml(arq)
    for d in cfg["direcoes"].values():
        _instalar(d)
    _, previas = O.previa(canal, arq, quadro)
    paineis = [Image.open(painel(canal, letra, cfg["base"], d, prev))
               for (letra, d), prev in zip(cfg["direcoes"].items(), previas)]
    folha = Image.new("RGB", (2400, sum(p.height for p in paineis) + 40 * len(paineis)), "#EEE")
    y = 0
    for p in paineis:
        folha.paste(p, (0, y))
        y += p.height + 40
    folha.thumbnail((2400, 4000))
    out = CANAIS / canal / "onboarding" / "identidade.jpg"
    folha.save(out, quality=86)
    return out


def copiar_kit(canal, letra):
    origem = CANAIS / canal / "onboarding" / letra
    for nome in ("logo", "simbolo", "perfil", "banner", "marca-dagua"):
        shutil.copy(origem / f"{nome}.png", CANAIS / canal / f"{nome}.png")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("canal")
    ap.add_argument("--quadro")
    ap.add_argument("--kit")
    a = ap.parse_args()
    if a.kit:
        copiar_kit(a.canal, a.kit)
        print("kit copiado")
    else:
        print(identidade(a.canal, a.quadro))
