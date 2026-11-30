"""Linha do tempo de um corte. Do tempo do episódio para o tempo do vídeo final.

Cada corte tem um ou mais trechos do episódio. Os trechos são ajustados à palavra mais próxima
(nunca corta palavra no meio), e as pausas longas dentro deles viram pausas curtas. O resultado
é uma lista de pedaços do episódio, colados em ordem, e uma função que leva qualquer instante do
episódio para o instante correspondente no corte (legenda, cartela, capítulo).
"""
from bisect import bisect_right

from .comum import ler_tempo

FOLGA_INICIO = 0.12   # antes da primeira palavra
FOLGA_FIM = 0.30      # depois da última palavra
PAUSA_MAX = 0.65      # pausa acima disso é encurtada
PAUSA_RESTANTE = 0.18 # quanto de cada lado da pausa sobra


def ajustar_trecho(palavras, inicio, fim):
    """Índices da primeira e da última palavra dentro do trecho pedido, com tolerância de meia palavra."""
    ini, fim = ler_tempo(inicio), ler_tempo(fim)
    dentro = [w for w in palavras if w["fim"] > ini + 0.05 and w["ini"] < fim - 0.05]
    if not dentro:
        raise ValueError(f"nenhuma palavra entre {inicio} e {fim}")
    return dentro[0]["i"], dentro[-1]["i"]


def pedacos(palavras, trechos, encurtar_pausas=True):
    """Lista de (ini, fim) no tempo do episódio, em ordem de montagem."""
    out = []
    for t in trechos:
        a, b = ajustar_trecho(palavras, t["inicio"], t["fim"])
        ws = palavras[a:b + 1]
        # a folga nunca invade a palavra vizinha (fala colada antes ou depois do trecho)
        folga_ini = FOLGA_INICIO if a == 0 else max(0.0, min(FOLGA_INICIO, ws[0]["ini"] - palavras[a - 1]["fim"] - 0.03))
        folga_fim = FOLGA_FIM if b + 1 >= len(palavras) else max(0.0, min(FOLGA_FIM, palavras[b + 1]["ini"] - ws[-1]["fim"] - 0.03))
        ini = max(0.0, ws[0]["ini"] - folga_ini)
        atual = [ini, None]
        for w0, w1 in zip(ws, ws[1:]):
            if encurtar_pausas and w1["ini"] - w0["fim"] > PAUSA_MAX:
                atual[1] = w0["fim"] + PAUSA_RESTANTE
                out.append(tuple(atual))
                atual = [w1["ini"] - PAUSA_RESTANTE, None]
        atual[1] = ws[-1]["fim"] + folga_fim
        out.append(tuple(atual))
    return [(round(a, 3), round(b, 3)) for a, b in out]


class Mapa:
    """Leva tempo do episódio para tempo do corte."""

    def __init__(self, pedacos_):
        self.p = pedacos_
        self.acum = []
        s = 0.0
        for a, b in pedacos_:
            self.acum.append(s)
            s += b - a
        self.duracao = s

    def para_corte(self, t):
        """Instante no corte. Tempo que caiu numa pausa removida vai para o começo do pedaço seguinte.
        Fora de todos os pedaços devolve None."""
        for k, (a, b) in enumerate(self.p):
            if a <= t <= b:
                return self.acum[k] + (t - a)
            if t < a and k > 0 and t > self.p[k - 1][1]:
                return self.acum[k]
        return None

    def palavras_no_corte(self, palavras):
        """Palavras que entram no corte, com ini e fim já no tempo do corte."""
        inis = [a for a, _ in self.p]
        out = []
        for w in palavras:
            k = bisect_right(inis, w["ini"] + 1e-6) - 1
            if k < 0:
                continue
            a, b = self.p[k]
            if w["ini"] >= a - 1e-6 and w["fim"] <= b + 1e-6:
                out.append({**w, "ini": round(self.acum[k] + w["ini"] - a, 3),
                            "fim": round(self.acum[k] + w["fim"] - a, 3), "orig": w["ini"]})
        return out
