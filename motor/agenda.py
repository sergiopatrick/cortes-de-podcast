"""Calendário do canal. Propõe data e hora para cada corte e guarda o que já está ocupado.

canais/<canal>/canal.yaml   ritmo (quantos por dia e em que horários)
canais/<canal>/agenda.csv   uma linha por corte: proposto, aprovado, agendado ou publicado
"""
import csv
from datetime import date, datetime, timedelta

from .comum import CANAIS, ler_yaml

RITMO_PADRAO = {
    "shorts_por_dia": 2, "horizontais_por_dia": 1,
    "horarios_short": ["12:30", "19:30", "21:30"], "horarios_horizontal": ["18:00"],
    "fuso": "America/Sao_Paulo",
}
CAMPOS = ["chave", "episodio", "corte", "formato", "titulo", "data", "hora", "status", "url"]
OCUPA = {"aprovado", "agendado", "publicado"}


def ritmo(canal):
    arq = CANAIS / canal / "canal.yaml"
    return {**RITMO_PADRAO, **(ler_yaml(arq).get("ritmo", {}) if arq.exists() else {})}


def ler(canal):
    arq = CANAIS / canal / "agenda.csv"
    if not arq.exists():
        return []
    with open(arq, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def gravar(canal, linhas):
    arq = CANAIS / canal / "agenda.csv"
    linhas = sorted(linhas, key=lambda l: (l["data"], l["hora"], l["chave"]))
    with open(arq, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for l in linhas:
            w.writerow({k: l.get(k, "") for k in CAMPOS})


def _slots(r, formato):
    if formato == "short":
        return r["horarios_short"][: r["shorts_por_dia"]]
    return r["horarios_horizontal"][: r["horizontais_por_dia"]]


def propor(canal, itens, inicio=None, ocupados_extra=()):
    """itens = [{chave, formato}] na ordem de prioridade. Devolve {chave: (data, hora)}.
    Pula horários já ocupados no agenda.csv e começa amanhã, salvo outro início."""
    r = ritmo(canal)
    ocupado = {(l["data"], l["hora"], "short" if l["formato"] == "short" else "longo")
               for l in ler(canal) if l["status"] in OCUPA}
    ocupado |= set(ocupados_extra)
    dia = inicio or (date.today() + timedelta(days=1))
    out = {}
    for it in itens:
        fam = "short" if it["formato"] == "short" else "longo"
        d = dia
        while it["chave"] not in out:
            for h in _slots(r, "short" if fam == "short" else "horizontal"):
                if (d.isoformat(), h, fam) not in ocupado:
                    ocupado.add((d.isoformat(), h, fam))
                    out[it["chave"]] = (d.isoformat(), h)
                    break
            d += timedelta(days=1)
    return out


def registrar(canal, linhas_novas):
    """Atualiza ou acrescenta linhas pela chave (episódio|corte)."""
    atuais = {l["chave"]: l for l in ler(canal)}
    for l in linhas_novas:
        atuais[l["chave"]] = {**atuais.get(l["chave"], {}), **l}
    gravar(canal, list(atuais.values()))


def valida_data_hora(d, h):
    try:
        datetime.strptime(f"{d} {h}", "%Y-%m-%d %H:%M")
        return True
    except ValueError:
        return False
