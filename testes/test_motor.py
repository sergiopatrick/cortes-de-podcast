"""Testes do motor que não dependem de vídeo nem do Chrome. Rodam em menos de um segundo.

uso: .venv/bin/python -m pytest testes -q
"""
from datetime import date

import pytest

from motor import agenda, legendas, rostos, seo
from motor import marca as M
from motor.comum import ler_tempo, mmss, nome_pasta
from motor.cortes import validar, validar_corte
from motor.linha import Mapa, pedacos


def palavras_fixas(n=200, passo=0.4, dur=0.3, pausas=None):
    """n palavras de 0,3 s a cada 0,4 s, com pausas extras {índice: segundos} antes da palavra."""
    pausas = pausas or {}
    out, t = [], 0.0
    for i in range(n):
        t += pausas.get(i, 0.0)
        out.append({"i": i, "w": f"p{i}", "ini": round(t, 3), "fim": round(t + dur, 3), "p": 0.9})
        t += passo
    return out


# ---------------------------------------------------------------- tempo

def test_ler_tempo_formatos():
    assert ler_tempo("1:23") == 83
    assert ler_tempo("1:02:03") == 3723
    assert ler_tempo("12:03.5") == 723.5
    assert ler_tempo(45) == 45.0


def test_mmss_e_nome_pasta():
    assert mmss(83) == "1:23"
    assert mmss(3723) == "1:02:03"
    assert nome_pasta('Por quê? A/B: "teste"') == "Por quê A B teste"


# ---------------------------------------------------------------- linha do tempo

def test_pedacos_ajusta_a_palavra_e_encurta_pausa():
    pal = palavras_fixas(50, pausas={20: 2.0})  # pausa longa antes da palavra 20
    peds = pedacos(pal, [{"inicio": 1.0, "fim": 15.0}])
    assert len(peds) == 2, "a pausa de 2 s divide em dois pedaços"
    assert peds[0][0] <= pal[3]["ini"]  # começa antes da primeira palavra que cabe
    mapa = Mapa(peds)
    # o vão de 2,1 s entre as palavras 19 e 20 virou 0,36 s
    bruto = peds[-1][1] - peds[0][0]
    vao = pal[20]["ini"] - pal[19]["fim"]
    assert mapa.duracao == pytest.approx(bruto - vao + 2 * 0.18, abs=0.01)


def test_mapa_leva_palavra_e_tempo_para_o_corte():
    pal = palavras_fixas(60, pausas={30: 3.0})
    peds = pedacos(pal, [{"inicio": 2.0, "fim": 30}])
    mapa = Mapa(peds)
    no_corte = mapa.palavras_no_corte(pal)
    # folga antes da primeira palavra, limitada pelo vão de 0,1 s até a palavra anterior
    assert no_corte[0]["ini"] == pytest.approx(0.07, abs=0.01)
    # ordem crescente e sem buraco maior que a pausa restante
    for a, b in zip(no_corte, no_corte[1:]):
        assert b["ini"] > a["ini"]
        assert b["ini"] - a["fim"] < 0.5
    # tempo dentro de pausa removida vai para o começo do pedaço seguinte
    t_pausa = pal[29]["fim"] + 1.5
    assert mapa.para_corte(t_pausa) == pytest.approx(mapa.acum[1])
    assert mapa.para_corte(9999) is None


def test_trecho_sem_palavra_da_erro():
    with pytest.raises(ValueError):
        pedacos(palavras_fixas(10), [{"inicio": 100, "fim": 120}])


def test_corte_tematico_com_dois_trechos_em_ordem_de_montagem():
    pal = palavras_fixas(300)
    peds = pedacos(pal, [{"inicio": 80, "fim": 90}, {"inicio": 10, "fim": 20}])
    assert peds[0][0] > peds[-1][0], "a ordem é a da montagem, não a do episódio"


# ---------------------------------------------------------------- legendas

def test_legenda_blocos_curtos_e_sem_pontuacao():
    pal = [{"i": 0, "w": "Olá,", "ini": 0.0, "fim": 0.3}, {"i": 1, "w": "tudo", "ini": 0.4, "fim": 0.6},
           {"i": 2, "w": "bem?", "ini": 0.7, "fim": 1.0}, {"i": 3, "w": "Então", "ini": 2.0, "fim": 2.3}]
    bs = legendas.blocos(pal)
    assert [x["txt"] for x in bs[0]] == ["OLÁ", "TUDO", "BEM?"]
    assert len(bs) == 2


def test_estados_cobrem_o_tempo_sem_sobrepor():
    pal = palavras_fixas(40)
    est = legendas.estados(pal)
    for a, b in zip(est, est[1:]):
        assert a["fim"] <= b["ini"] + 1e-6
    assert all(0 <= e["ativa"] < len(e["palavras"]) for e in est)
    conc = legendas.concat_ffmpeg(est, [f"/x/{k}.png" for k in range(len(est))], "/x/vazio.png", 20.0)
    duracoes = [float(l.split()[1]) for l in conc.splitlines() if l.startswith("duration")]
    assert sum(duracoes) == pytest.approx(20.0, abs=0.01)


# ---------------------------------------------------------------- validação dos cortes

def corte_valido(**extra):
    c = {"id": "s01", "formato": "short", "trechos": [{"inicio": 0, "fim": 40}],
         "titulos": ["Um título bom com palavra-chave", "Outra opção de título", "Terceira opção de título"],
         "gancho": "Um gancho *forte*", "thumb_textos": ["Duas palavras"],
         "descricao": "x" * 160, "tags": ["a", "b", "c", "d", "e"], "hashtags": ["#Um", "#Dois", "#Tres"],
         "comentario": "O que você acha?", "cartelas": []}
    c.update(extra)
    return c


def test_corte_valido_passa():
    assert validar_corte(corte_valido(), palavras_fixas(200)) == []


def test_short_acima_de_60_s_e_barrado():
    erros = validar_corte(corte_valido(trechos=[{"inicio": 0, "fim": 75}]), palavras_fixas(300))
    assert any("60 s" in e for e in erros)


def test_titulo_com_travessao_ou_dois_pontos_e_barrado():
    c = corte_valido(titulos=["Título — com travessão", "Título: com dois-pontos", "Normal"])
    assert any("travessão" in e for e in validar_corte(c, palavras_fixas(200)))


def test_hora_e_link_nao_contam_como_dois_pontos():
    c = corte_valido(descricao="Às 21:30 ele disse tudo, veja em https://exemplo.com " + "x" * 150)
    assert validar_corte(c, palavras_fixas(200)) == []


def test_cartela_sem_fonte_e_fora_do_trecho():
    c = corte_valido(cartelas=[{"em": 100, "duracao": 5, "tipo": "quem_e", "titulo": "X", "texto": "y"}])
    erros = validar_corte(c, palavras_fixas(200))
    assert any("fonte" in e for e in erros)
    assert any("fora dos trechos" in e for e in erros)


def test_horizontal_precisa_de_capitulos_de_10_s():
    c = corte_valido(id="h01", formato="horizontal", trechos=[{"inicio": 0, "fim": 200}],
                     thumb_textos=["a", "b", "c"],
                     capitulos=[{"em": 0, "titulo": "A"}, {"em": 5, "titulo": "B"}, {"em": 100, "titulo": "C"}])
    erros = validar_corte(c, palavras_fixas(600))
    assert any("10 s" in e for e in erros)


def test_trecho_repetido_no_mesmo_formato():
    pal = palavras_fixas(300)
    dados = {"cortes": [corte_valido(id="s01"), corte_valido(id="s02", trechos=[{"inicio": 20, "fim": 55}])]}
    assert any("repetem trecho" in e for e in validar(dados, pal))


def test_palavra_proibida_do_tom():
    m = {"tom": {"palavras_proibidas": ["chocante"]}}
    c = corte_valido(titulos=["Algo chocante aconteceu", "B opção", "C opção"])
    assert any("proibida" in e for e in validar_corte(c, palavras_fixas(200), m))


# ---------------------------------------------------------------- marca

def test_contraste_e_validacao_da_marca():
    assert M.contraste("#FFFFFF", "#000000") == pytest.approx(21, abs=0.1)
    m = M._mesclar(M.PADRAO, {"cores": {"destaque": "#2F5BEA"}})
    m["_pasta"] = "/tmp"
    erros = M.validar(m)
    assert any("legenda sobre vídeo escuro" in e for e in erros)
    m2 = M._mesclar(M.PADRAO, {})
    m2["_pasta"] = "/tmp"
    assert M.validar(m2) == []


# ---------------------------------------------------------------- rostos (dados sintéticos)

def analise_sintetica(padrao_fala, dur=20.0, fps=8):
    """Dois rostos parados, esquerda e direita. padrao_fala(t) devolve 0 (esquerda) ou 1 (direita)."""
    amostras = []
    for k in range(int(dur * fps)):
        t = k / fps
        quem = padrao_fala(t)
        mexe = 0.35 if k % 2 else 0.05  # boca abrindo e fechando
        amostras.append({"t": t, "rostos": [
            {"cx": 0.3, "cy": 0.4, "w": 0.12, "h": 0.22, "boca": mexe if quem == 0 else 0.02, "expr": 0.3, "piscando": False},
            {"cx": 0.7, "cy": 0.4, "w": 0.12, "h": 0.22, "boca": mexe if quem == 1 else 0.02, "expr": 0.5, "piscando": False},
        ]})
    return {"fps": fps, "largura": 1920, "altura": 1080, "duracao": dur, "amostras": amostras, "cortes_camera": []}


def test_enquadramento_segue_quem_fala():
    a = analise_sintetica(lambda t: 0 if t < 10 else 1)
    planos = rostos.planejar(a, [{"ini": 0, "fim": 20}])
    assert [p["modo"] for p in planos] == ["um", "um"]
    esq, dir_ = planos[0]["recortes"][0], planos[1]["recortes"][0]
    assert esq["x"] < dir_["x"]
    assert planos[0]["fim"] == pytest.approx(10, abs=1.0)
    for p in planos:
        r = p["recortes"][0]
        assert r["x"] >= 0 and r["x"] + r["w"] <= 1920 and r["y"] + r["h"] <= 1080
        assert r["w"] / r["h"] == pytest.approx(9 / 16, abs=0.01)


def test_conversa_rapida_vira_tela_dividida():
    a = analise_sintetica(lambda t: int(t // 1.5) % 2)
    planos = rostos.planejar(a, [{"ini": 0, "fim": 20}])
    assert planos[0]["modo"] == "dois"
    assert len(planos[0]["recortes"]) == 2


def test_sem_rosto_vira_quadro_inteiro_e_filtro_monta():
    a = {"fps": 8, "largura": 1920, "altura": 1080, "duracao": 10, "amostras": [{"t": k / 8, "rostos": []} for k in range(80)],
         "cortes_camera": []}
    planos = rostos.planejar(a, [])
    assert planos == [{"ini": 0.0, "fim": 10, "modo": "inteiro", "recortes": []}]
    f = rostos.filtro(planos + [{"ini": 10, "fim": 12, "modo": "um", "recortes": [{"x": 0, "y": 0, "w": 608, "h": 1080}]}])
    assert "concat=n=2" in f and "boxblur" in f and f.endswith("[vq]")


def test_melhores_quadros_espalhados():
    a = analise_sintetica(lambda t: 0)
    qs = rostos.melhores_quadros(a, 3)
    ts = sorted(q["t"] for q in qs)
    assert len(qs) == 3 and all(b - a_ >= 2 for a_, b in zip(ts, ts[1:]))


# ---------------------------------------------------------------- seo

def test_link_no_minuto_do_youtube():
    assert seo.link_no_minuto("https://www.youtube.com/watch?v=abc", 754.2) == "https://www.youtube.com/watch?v=abc&t=754s"
    assert seo.link_no_minuto("https://open.spotify.com/x", 10) == "https://open.spotify.com/x"


def test_srt_do_corte():
    srt = seo.srt_corte(palavras_fixas(20))
    assert srt.startswith("1\n00:00:00,000 --> ")
    assert "-->" in srt.splitlines()[-2] or "p" in srt


# ---------------------------------------------------------------- agenda

def test_agenda_propoe_sem_repetir_horario(tmp_path, monkeypatch):
    monkeypatch.setattr(agenda, "CANAIS", tmp_path)
    (tmp_path / "c").mkdir()
    itens = [{"chave": f"e|s0{i}", "formato": "short"} for i in range(5)] + [{"chave": "e|h01", "formato": "horizontal"}]
    p = agenda.propor("c", itens, inicio=date(2026, 12, 1))
    shorts = [p[f"e|s0{i}"] for i in range(5)]
    assert len(set(shorts)) == 5
    assert shorts[0] == ("2026-12-01", "12:30") and shorts[2] == ("2026-12-02", "12:30")
    assert p["e|h01"] == ("2026-12-01", "18:00")
    agenda.registrar("c", [{"chave": "e|s00", "episodio": "e", "corte": "s00", "formato": "short", "titulo": "t",
                            "data": "2026-12-01", "hora": "12:30", "status": "agendado"}])
    p2 = agenda.propor("c", [{"chave": "e|s09", "formato": "short"}], inicio=date(2026, 12, 1))
    assert p2["e|s09"] == ("2026-12-01", "19:30")


# ---------------------------------------------------------------- entrada por URL e direitos

def test_reconhece_url_do_youtube():
    from motor.baixar import eh_url
    assert eh_url("https://www.youtube.com/watch?v=abc")
    assert eh_url("youtu.be/abc")
    assert not eh_url("/Users/x/video.mp4")


def test_podcast_sem_liberacao_e_barrado_e_liberado_registra(tmp_path, monkeypatch):
    from motor import novo
    monkeypatch.setattr(novo, "CANAIS", tmp_path)
    (tmp_path / "c").mkdir()
    reg, erro = novo.checar_direitos("c", "Podcast X")
    assert reg is None and "--autorizacao" in erro
    novo.registrar_podcast("c", "Podcast X", "politica publica", "https://exemplo.com/regra")
    reg, erro = novo.checar_direitos("c", "podcast x")
    assert erro is None and reg["credito"] == "Corte do Podcast X"


def test_folga_nao_engole_fala_colada():
    pal = [{"i": 0, "w": "fim.", "ini": 0.0, "fim": 0.5}, {"i": 1, "w": "Caralho", "ini": 0.55, "fim": 0.9}]
    peds = pedacos(pal, [{"inicio": 0, "fim": 0.5}])
    assert peds[-1][1] < 0.55


def test_correcao_de_varias_palavras(tmp_path):
    import json
    from motor.comum import carregar_palavras
    (tmp_path / "transcricao").mkdir()
    pal = [{"i": i, "w": w, "ini": i, "fim": i + 0.5} for i, w in enumerate(["usa", "Cloud", "Code,", "roda", "em", "cloud", "Iá."])]
    (tmp_path / "transcricao" / "palavras.json").write_text(json.dumps(pal))
    (tmp_path / "episodio.yaml").write_text('correcoes: {"Cloud Code": "Claude Code", "Iá": "IA"}\n')
    ws = [w["w"] for w in carregar_palavras(tmp_path)]
    assert ws == ["usa", "Claude", "Code,", "roda", "em", "cloud", "IA."]


def test_mascara_de_palavrao():
    from motor.legendas import mascarar_palavra, aplicar_mascara
    assert mascarar_palavra("porra,") == "p*rra,"
    assert mascarar_palavra("CARALHO") == "C*RALHO"
    assert mascarar_palavra("Foda-se.") == "F*da-se."
    assert mascarar_palavra("pqp") == "p**"
    assert mascarar_palavra("porrada") == "porrada"      # surra, não palavrão
    assert mascarar_palavra("imbecil") == "imbecil"      # ofensa leve fica
    pal = [{"w": "merda"}, {"w": "certo"}]
    assert [w["w"] for w in aplicar_mascara(pal)] == ["m*rda", "certo"]
    assert [w["w"] for w in aplicar_mascara(pal, {"legenda": {"mascarar_palavroes": False}})] == ["merda", "certo"]
    assert [w["w"] for w in aplicar_mascara([{"w": "babaca"}], {"legenda": {"palavroes_extra": ["babaca"]}})] == ["b*baca"]


def test_autorizacao_declarada_libera(tmp_path, monkeypatch):
    from motor import novo
    monkeypatch.setattr(novo, "CANAIS", tmp_path)
    (tmp_path / "c").mkdir()
    novo.registrar_podcast("c", "Pod", "declarada", "dono confirmou no chat")
    assert novo.checar_direitos("c", "Pod")[1] is None


def test_thumb_pontuacao_presa_ao_destaque():
    from motor.thumbs import _t
    h = _t("A IA chegou no *limite*?")
    assert '<span class="nw"><span class="hl">limite</span>?</span>' in h
    assert _t("A IA *agora* programa") == 'A IA <span class="hl">agora</span> programa'


def test_logo_vai_para_o_canto_pedido(tmp_path):
    from motor import artes as A
    from PIL import Image
    Image.new("RGBA", (40, 20), (255, 255, 255, 255)).save(tmp_path / "logo.png")
    m = {"_pasta": str(tmp_path), "logo": "logo.png"}
    assert "right:64px" in A.marca_dagua(m)["html"]
    assert "left:64px" in A.marca_dagua(m, "esquerda")["html"]
