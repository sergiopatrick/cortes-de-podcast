"""Apoio ao /postar. Lista o que está aprovado e ainda não foi agendado, e registra o resultado.

  lista <canal>                         aprovados sem agendamento, com arquivos e campos prontos
  marcar <canal> <chave> <status> [url] status agendado, publicado, falhou ou comentario_fixado
"""
import argparse
import json

from . import agenda
from .comum import EPISODIOS, ler_json, ler_yaml


def pendentes(canal):
    out = []
    for l in agenda.ler(canal):
        if l["status"] != "aprovado":
            continue
        ep = EPISODIOS / canal / l["episodio"]
        if ler_yaml(ep / "episodio.yaml").get("so_teste"):
            continue  # podcast não liberado, nunca posta
        aprov = ler_json(ep / "aprovacao.json")["cortes"].get(l["corte"], {})
        pacote_arq = next((ep / "cortes").glob(f"*/publicar/pacote.json"), None)
        pacote = None
        for p in (ep / "cortes").glob("*/publicar/pacote.json"):
            d = ler_json(p)
            if d["id"] == l["corte"]:
                pacote, pacote_arq = d, p
                break
        if not pacote:
            continue
        pub = pacote_arq.parent
        tags = [t.strip() for t in aprov.get("tags", ", ".join(pacote["tags"])).split(",") if t.strip()]
        out.append({
            "chave": l["chave"], "formato": pacote["formato"], "data": l["data"], "hora": l["hora"],
            "titulo": aprov.get("titulo") or pacote["titulo"],
            "descricao": aprov.get("descricao") or pacote["descricao"],
            "tags": tags, "playlist": pacote.get("playlist", ""), "categoria": pacote["categoria"],
            "idioma": pacote["idioma"], "comentario": pacote["comentario"],
            "related_video": pacote.get("related_video", ""),
            "video": str(pub / "video.mp4"), "legenda": str(pub / "legenda.srt"),
            "thumb": str(pub / aprov["thumb"]) if aprov.get("thumb") and pacote["formato"] != "short" else "",
            "tamanho_mb": round((pub / "video.mp4").stat().st_size / 1e6, 1),
        })
    return sorted(out, key=lambda x: (x["data"], x["hora"]))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("lista")
    a1.add_argument("canal")
    a2 = sub.add_parser("marcar")
    a2.add_argument("canal")
    a2.add_argument("chave")
    a2.add_argument("status", choices=["agendado", "publicado", "falhou", "comentario_fixado"])
    a2.add_argument("url", nargs="?", default="")
    a = ap.parse_args()
    if a.cmd == "lista":
        print(json.dumps(pendentes(a.canal), ensure_ascii=False, indent=2))
    else:
        if a.chave not in {l["chave"] for l in agenda.ler(a.canal)}:
            raise SystemExit(f"chave fora do calendário de {a.canal}: {a.chave}")
        linha = {"chave": a.chave, "status": a.status}
        if a.url:
            linha["url"] = a.url
        agenda.registrar(a.canal, [linha])
        print("ok")


if __name__ == "__main__":
    main()
