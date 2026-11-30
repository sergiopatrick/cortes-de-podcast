"""Marca do canal, lida de canais/<canal>/marca.yaml.

Tudo que o sistema desenha (legenda, gancho, cartela, thumb) sai daqui, então a marca é
validada antes de qualquer render. Contraste mínimo de leitura em celular, fontes instaladas,
logo existente.
"""
import subprocess
from copy import deepcopy
from pathlib import Path

from .comum import CANAIS, RAIZ, ler_yaml

PADRAO = {
    "canal": {"nome": "Canal sem nome", "arroba": "", "idioma": "pt-BR", "nicho": ""},
    "logo": None,
    "cores": {"fundo": "#101014", "texto": "#F6F4EF", "destaque": "#E8B04A", "suave": "#B8B4AC"},
    "fontes": {"titulo": {"familia": "Inter", "peso": 800}, "texto": {"familia": "Inter", "peso": 500}},
    "legenda": {"altura": 0.64, "palavras": 3, "caixa_alta": True, "tamanho": 78,
                "mascarar_palavroes": True, "palavroes_extra": []},
    "gancho": {"duracao": 4.5},
    "tom": {"descricao": "", "palavras_proibidas": []},
    "direcao": "A",
}


# Fontes de exibição que só existem no peso 400 e já são pesadas no desenho
FONTES_PESADAS = {"Anton", "Archivo Black", "Bebas Neue"}


def _mesclar(base, extra):
    out = deepcopy(base)
    for k, v in (extra or {}).items():
        out[k] = _mesclar(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def pasta_canal(canal):
    return CANAIS / canal


def carregar(canal):
    arq = pasta_canal(canal) / "marca.yaml"
    if not arq.exists():
        raise SystemExit(f"o canal '{canal}' ainda não tem marca. Rode o onboarding (/onboarding).")
    m = _mesclar(PADRAO, ler_yaml(arq))
    m["_pasta"] = str(pasta_canal(canal))
    return m


def _lum(hexcor):
    h = hexcor.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contraste(a, b):
    la, lb = sorted([_lum(a), _lum(b)], reverse=True)
    return (la + 0.05) / (lb + 0.05)


def validar(m):
    """Lista de problemas. Vazia quando a marca está pronta para render."""
    erros = []
    c = m["cores"]
    for nome in ("fundo", "texto", "destaque", "suave"):
        v = str(c.get(nome, ""))
        if not (v.startswith("#") and len(v) == 7):
            erros.append(f"cor '{nome}' precisa ser hexadecimal de 6 dígitos, ex. #E8B04A")
    if erros:
        return erros
    if contraste(c["texto"], c["fundo"]) < 7:
        erros.append(f"texto sobre fundo com contraste {contraste(c['texto'], c['fundo']):.1f}, mínimo 7")
    if contraste(c["destaque"], c["fundo"]) < 3:
        erros.append(f"destaque sobre fundo com contraste {contraste(c['destaque'], c['fundo']):.1f}, mínimo 3")
    if contraste(c["destaque"], "#000000") < 4.5:
        erros.append(f"destaque some na legenda sobre vídeo escuro (contraste {contraste(c['destaque'], '#000000'):.1f} contra preto, mínimo 4,5)")
    if contraste(c["suave"], c["fundo"]) < 4.5:
        erros.append(f"texto suave sobre fundo com contraste {contraste(c['suave'], c['fundo']):.1f}, mínimo 4,5")
    for papel in ("titulo", "texto"):
        f = m["fontes"][papel]
        if int(f["peso"]) < 500 and f["familia"] not in FONTES_PESADAS:
            erros.append(f"fonte de {papel} com peso {f['peso']}, mínimo 500 (nada fino)")
        if not arquivos_fonte(f["familia"], f["peso"]):
            erros.append(f"fonte {f['familia']} {f['peso']} não instalada. Rode: npm install @fontsource/{_slug_fonte(f['familia'])}")
    if m.get("logo") and not (Path(m["_pasta"]) / m["logo"]).exists():
        erros.append(f"logo {m['logo']} não encontrado na pasta do canal")
    return erros


def _slug_fonte(familia):
    return familia.lower().replace(" ", "-")


def arquivos_fonte(familia, peso):
    s = _slug_fonte(familia)
    pasta = RAIZ / "node_modules" / "@fontsource" / s / "files"
    return [p for sub in ("latin", "latin-ext") if (p := pasta / f"{s}-{sub}-{peso}-normal.woff2").exists()]


def instalar_fonte(familia):
    subprocess.run(["npm", "install", "--silent", f"@fontsource/{_slug_fonte(familia)}"], cwd=RAIZ, check=True)


def fontes_para_render(m):
    """Lista de @font-face que o desenhista carrega, com caminho absoluto de cada arquivo."""
    out, vistos = [], set()
    for papel in ("titulo", "texto"):
        f = m["fontes"][papel]
        for peso in sorted({int(f["peso"]), 400, 700}):
            for arq in arquivos_fonte(f["familia"], peso):
                if arq not in vistos:
                    vistos.add(arq)
                    out.append({"familia": f["familia"], "peso": peso, "arquivo": str(arq)})
    return out


def css_base(m):
    c, f = m["cores"], m["fontes"]
    return f"""
:root{{--fundo:{c['fundo']};--texto:{c['texto']};--destaque:{c['destaque']};--suave:{c['suave']};
--f-titulo:"{f['titulo']['familia']}",sans-serif;--p-titulo:{f['titulo']['peso']};
--f-texto:"{f['texto']['familia']}",sans-serif;--p-texto:{f['texto']['peso']};}}
*{{box-sizing:border-box;margin:0;padding:0;}}
body{{background:transparent;}}
#raiz{{position:relative;overflow:hidden;font-family:var(--f-texto);font-weight:var(--p-texto);color:var(--texto);
-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision;}}
"""


def logo_abs(m):
    return str(Path(m["_pasta"]) / m["logo"]) if m.get("logo") else None
