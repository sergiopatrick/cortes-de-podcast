"""Cria a pasta de um episódio novo a partir da URL do YouTube (ou de um arquivo local) e baixa o vídeo.

uso: .venv/bin/python -m motor.novo <canal> <URL do YouTube ou arquivo>
        [--podcast "Nome"] [--titulo "Título"] [--convidado "Nome"]... [--apresentador "Nome"]...
        [--autorizacao "politica publica" | "por escrito" | "declarada" --comprovante "link, e-mail ou quem declarou"]
        [--so-teste]   corta no Mac sem liberação, mas nada vai para a agenda nem para o YouTube

Com URL, título, canal (vira o nome do podcast), link, data, descrição e capítulos do original
vêm do próprio YouTube. O podcast precisa estar liberado em canais/<canal>/podcasts.yaml. Se não
estiver, --autorizacao e --comprovante registram na hora.
Cria episodios/<canal>/NN - <Título>/ com episodio.yaml e origem/video.mp4.
"""
import argparse
from pathlib import Path

from . import baixar as B
from .comum import CANAIS, EPISODIOS, gravar_json, gravar_yaml, ler_yaml, nome_pasta, sondar

VALIDAS = ("por escrito", "politica publica", "declarada")  # declarada = o dono do canal confirmou, comprovante a guardar


def registro(canal):
    arq = CANAIS / canal / "podcasts.yaml"
    return arq, (ler_yaml(arq) if arq.exists() else {}).get("podcasts", [])


def checar_direitos(canal, podcast):
    """O podcast precisa estar em canais/<canal>/podcasts.yaml com autorização válida."""
    _, regs = registro(canal)
    reg = next((p for p in regs if p.get("nome", "").lower() == podcast.lower()), None)
    if not reg:
        return None, (f"o podcast '{podcast}' ainda não está liberado em canais/{canal}/podcasts.yaml. "
                      f"Se ele libera cortes, rode de novo com --autorizacao \"politica publica\" --comprovante \"<link da regra>\" "
                      f"ou --autorizacao \"por escrito\" --comprovante \"<onde está o OK>\".")
    if reg.get("autorizacao") not in VALIDAS:
        return reg, f"o podcast '{podcast}' está com autorização '{reg.get('autorizacao')}'. Só 'por escrito', 'politica publica' ou 'declarada' liberam o corte."
    return reg, None


def registrar_podcast(canal, podcast, autorizacao, comprovante):
    arq, regs = registro(canal)
    regs = [p for p in regs if p.get("nome", "").lower() != podcast.lower()]
    regs.append({"nome": podcast, "autorizacao": autorizacao, "comprovante": comprovante,
                 "credito": f"Corte do {podcast}", "link_obrigatorio": True, "divisao_de_receita": "nenhuma"})
    gravar_yaml(arq, {"podcasts": regs})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("canal")
    ap.add_argument("origem", help="URL do YouTube ou caminho do arquivo de vídeo")
    ap.add_argument("--podcast")
    ap.add_argument("--titulo")
    ap.add_argument("--convidado", action="append", default=[])
    ap.add_argument("--apresentador", action="append", default=[])
    ap.add_argument("--link", default="")
    ap.add_argument("--idioma", default="pt")
    ap.add_argument("--autorizacao", choices=VALIDAS)
    ap.add_argument("--comprovante", default="")
    ap.add_argument("--so-teste", action="store_true",
                    help="corta no Mac sem o podcast estar liberado. O lote não entra na agenda nem pode ser postado")
    a = ap.parse_args()

    if not (CANAIS / a.canal / "marca.yaml").exists():
        raise SystemExit(f"o canal '{a.canal}' não tem marca. Rode o /onboarding primeiro.")
    url = B.eh_url(a.origem)
    meta = B.info(a.origem) if url else {}
    podcast = a.podcast or meta.get("canal") or ""
    titulo = a.titulo or meta.get("titulo") or ""
    if not podcast or not titulo:
        raise SystemExit("informe --podcast e --titulo (com arquivo local eles não vêm sozinhos)")
    if a.autorizacao:
        if not a.comprovante:
            raise SystemExit("--autorizacao precisa de --comprovante (link da política ou onde está o OK por escrito)")
        registrar_podcast(a.canal, podcast, a.autorizacao, a.comprovante)
    reg, erro = checar_direitos(a.canal, podcast)
    if erro and not a.so_teste:
        raise SystemExit(erro)
    if erro:
        print(f"modo só teste. {erro}", flush=True)

    base = EPISODIOS / a.canal
    base.mkdir(parents=True, exist_ok=True)
    n = 1 + max([int(p.name[:2]) for p in base.iterdir() if p.is_dir() and p.name[:2].isdigit()] or [0])
    ep = base / f"{n:02d} - {nome_pasta(titulo)}"
    ep.mkdir()
    if url:
        print(f"{titulo}\n{podcast} · {meta['duracao'] // 60 if meta.get('duracao') else '?'} min", flush=True)
        gravar_json(ep / "origem" / "info.json", meta)
        video = B.baixar(a.origem, ep / "origem")
        arquivo = "origem/video.mp4"
    else:
        video = Path(a.origem).expanduser().resolve()
        arquivo = str(video)
    info = sondar(video)
    gravar_yaml(ep / "episodio.yaml", {
        "canal": a.canal, "podcast": podcast, "titulo": titulo, "convidados": a.convidado,
        "apresentadores": a.apresentador, "link_original": a.link or meta.get("url", ""), "idioma": a.idioma,
        "arquivo": arquivo, "duracao": round(info["duracao"], 2),
        "resolucao": f"{info['largura']}x{info['altura']}", "fps": round(info["fps"], 3),
        "publicado_em": meta.get("publicado_em", ""),
        "capitulos_originais": meta.get("capitulos", []),
        "regras_do_podcast": {k: v for k, v in (reg or {}).items() if k != "nome"},
        "termos": [],
        "so_teste": bool(erro),
    })
    print(ep)


if __name__ == "__main__":
    main()
