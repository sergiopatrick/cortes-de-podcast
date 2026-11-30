"""Página de revisão do lote. Cada corte tocando ao lado do título, da descrição, da thumb, da
data e da hora. Quem revisa aprova, pede ajuste ou descarta, e salva.

uso: .venv/bin/python -m motor.revisao "episodios/<canal>/<NN - Título>" [--porta 8765]
     .venv/bin/python -m motor.revisao "episodios/<canal>/<NN - Título>" --aprovar-tudo
     (piloto automático, só funciona com piloto.aprovar_sozinho: true no canais/<canal>/canal.yaml)
Abre em http://localhost:8765. Ao salvar, grava <episódio>/aprovacao.json e marca os aprovados
no calendário do canal (canais/<canal>/agenda.csv) como "aprovado".
"""
import argparse
import html
import json
import mimetypes
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from . import agenda
from . import marca as M
from .comum import gravar_json, ler_episodio, ler_json, pasta_episodio


def cortes_do_episodio(ep):
    out = []
    for pasta in sorted((ep / "cortes").glob("*/publicar/pacote.json")):
        p = ler_json(pasta)
        p["_pasta"] = str(pasta.parent.parent.relative_to(ep))  # pasta do corte, sem o publicar/
        out.append(p)
    return out


def dados_da_pagina(ep):
    cfg = ler_episodio(ep)
    cortes = cortes_do_episodio(ep)
    salvo = ler_json(ep / "aprovacao.json") if (ep / "aprovacao.json").exists() else {"cortes": {}}
    chave = lambda c: f"{ep.name}|{c['id']}"
    proposta = agenda.propor(cfg["canal"], [{"chave": chave(c), "formato": c["formato"]} for c in cortes])
    for c in cortes:
        s = salvo["cortes"].get(c["id"], {})
        d, h = proposta[chave(c)]
        c["_rev"] = {"decisao": s.get("decisao", ""), "titulo": s.get("titulo", c["titulo"]),
                     "descricao": s.get("descricao", c["descricao"]), "tags": s.get("tags", ", ".join(c["tags"])),
                     "thumb": s.get("thumb", (c["arquivos"]["thumbs"] or [""])[0]),
                     "data": s.get("data", d), "hora": s.get("hora", h), "nota": s.get("nota", "")}
    return cfg, cortes


PAGINA = """<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Revisão do lote</title>
<style>
:root{--fundo:#F7F6F3;--cartao:#FFFFFF;--texto:#16161A;--suave:#55555C;--linha:#E2E0DA;--destaque:__DESTAQUE__;--ok:#1F7A45;--aviso:#9A5B00;--nao:#A23B3B}
*{box-sizing:border-box}body{margin:0;background:var(--fundo);color:var(--texto);font:17px/1.5 -apple-system,BlinkMacSystemFont,"Inter","Segoe UI",sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--fundo);border-bottom:1px solid var(--linha);padding:16px 28px;display:flex;gap:20px;align-items:center;flex-wrap:wrap}
h1{font-size:21px;margin:0;font-weight:650}.resumo{color:var(--suave);font-size:15px}
.acoes{margin-left:auto;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
button{font:inherit;font-weight:600;border-radius:10px;padding:10px 18px;border:1px solid var(--linha);background:var(--cartao);color:var(--texto);cursor:pointer}
button.principal{background:var(--texto);color:#fff;border-color:var(--texto)}
#estado{font-size:15px;color:var(--suave)}
main{max-width:1240px;margin:0 auto;padding:24px 28px 80px;display:grid;gap:22px}
.corte{background:var(--cartao);border:1px solid var(--linha);border-radius:16px;padding:22px;display:grid;grid-template-columns:auto 1fr;gap:26px}
.midia{display:grid;gap:12px;align-content:start}
video{background:#000;border-radius:10px;display:block}
.short video{width:300px;height:533px}.longo video{width:480px;height:270px}
.thumbs{display:flex;gap:8px;flex-wrap:wrap}.thumbs label{cursor:pointer}
.thumbs img{width:150px;border-radius:8px;border:3px solid transparent;display:block}
.thumbs input{display:none}.thumbs input:checked+img{border-color:var(--destaque)}
.campos{display:grid;gap:14px;align-content:start;min-width:0}
.topo{display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.selo{font-size:14px;font-weight:600;padding:3px 10px;border-radius:999px;background:#EEECE6;color:var(--texto)}
.rot{font-size:14px;font-weight:650;color:var(--suave);text-transform:uppercase;letter-spacing:.06em;margin-bottom:4px}
input[type=text],input[type=date],input[type=time],textarea{font:inherit;width:100%;padding:10px 12px;border:1px solid var(--linha);border-radius:10px;background:#fff;color:var(--texto)}
textarea{min-height:150px;resize:vertical}.linha{display:flex;gap:12px}.linha>div{flex:1}
.opcoes{display:grid;gap:6px}.opcoes label{display:flex;gap:10px;align-items:flex-start;cursor:pointer}
.decisao{display:flex;gap:10px;flex-wrap:wrap}.decisao label{border:1px solid var(--linha);border-radius:10px;padding:8px 14px;cursor:pointer;font-weight:600}
.decisao input{margin-right:6px}.decisao label:has(input[value=aprovar]:checked){border-color:var(--ok);color:var(--ok)}
.decisao label:has(input[value=ajustar]:checked){border-color:var(--aviso);color:var(--aviso)}
.decisao label:has(input[value=descartar]:checked){border-color:var(--nao);color:var(--nao)}
.cont{font-size:14px;color:var(--suave)}
@media (max-width:900px){header{padding:14px 16px}.acoes{margin-left:0;width:100%}#estado{order:3;width:100%}main{padding:16px}.corte{grid-template-columns:1fr;padding:16px}.short video{width:100%;height:auto;aspect-ratio:9/16}.longo video{width:100%;height:auto;aspect-ratio:16/9}}
</style></head><body>
<header><h1>__TITULO__</h1><span class="resumo" id="resumo"></span>
<div class="acoes"><span id="estado"></span><button id="todos">Aprovar todos</button><button class="principal" id="salvar">Salvar revisão</button></div></header>
__AVISO__<main>__CORTES__</main>
<script>
const ids = __IDS__;
function coletar(){const out={};for(const id of ids){const f=document.getElementById('c-'+id);const v=n=>{const e=f.querySelector('[name="'+n+'"]');return e?e.value:''};
const marcado=n=>{const e=f.querySelector('[name="'+n+'-'+id+'"]:checked');return e?e.value:''};
out[id]={decisao:marcado('decisao'),titulo:marcado('titulo')==='livre'?v('titulo_livre'):marcado('titulo'),descricao:v('descricao'),tags:v('tags'),thumb:marcado('thumb'),data:v('data'),hora:v('hora'),nota:v('nota')}};return out}
function resumo(){const c=coletar();const n=k=>Object.values(c).filter(x=>x.decisao===k).length;
document.getElementById('resumo').textContent=ids.length+' cortes · '+n('aprovar')+' aprovados · '+n('ajustar')+' para ajustar · '+n('descartar')+' descartados'}
document.addEventListener('change',resumo);document.addEventListener('input',e=>{if(e.target.name==='descricao'){e.target.closest('.campos').querySelector('.cont').textContent=e.target.value.length+' de 5000 caracteres'}});
document.getElementById('todos').onclick=()=>{for(const id of ids){const r=document.querySelector('[name="decisao-'+id+'"][value=aprovar]');if(r)r.checked=true}resumo()};
document.getElementById('salvar').onclick=async()=>{const st=document.getElementById('estado');st.textContent='Salvando';
const r=await fetch('/salvar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(coletar())});
const j=await r.json();st.textContent=r.ok?('Revisão salva às '+j.hora+'. '+(j.aviso?'Teste local, nada entrou na agenda.':j.aprovados+' aprovados entraram no calendário.')):('Erro ao salvar. '+(j.erro||''))};
resumo();
</script></body></html>"""


AVISO_TESTE = ("<div style=\"max-width:1240px;margin:20px auto 0;padding:14px 20px;border-radius:12px;"
               "background:#FFF4E0;color:#6B4200;font-weight:600\">Teste local. Este podcast ainda não está liberado "
               "no registro do canal, então a revisão fica salva, mas nada deste lote entra na agenda nem vai ao ar.</div>")


def _corte_html(c):
    e = html.escape
    rev = c["_rev"]
    cid = c["id"]
    base = quote(c["_pasta"])
    titulos = [c["titulo"]] + c["titulos_alternativos"]
    livre = rev["titulo"] not in titulos
    opcoes = "".join(
        f'<label><input type="radio" name="titulo-{cid}" value="{e(t)}" {"checked" if t == rev["titulo"] else ""}><span>{e(t)} <span class="cont">({len(t)})</span></span></label>'
        for t in titulos)
    opcoes += (f'<label><input type="radio" name="titulo-{cid}" value="livre" {"checked" if livre else ""}>'
               f'<input type="text" name="titulo_livre" placeholder="Outro título" value="{e(rev["titulo"]) if livre else ""}"></label>')
    thumbs = "".join(
        f'<label><input type="radio" name="thumb-{cid}" value="{e(t)}" {"checked" if t == rev["thumb"] else ""}>'
        f'<img src="/arquivo/{base}/publicar/{quote(t)}" alt="Thumb {k}"></label>'
        for k, t in enumerate(c["arquivos"]["thumbs"], 1))
    decisoes = "".join(
        f'<label><input type="radio" name="decisao-{cid}" value="{v}" {"checked" if rev["decisao"] == v else ""}>{r}</label>'
        for v, r in (("aprovar", "Aprovar"), ("ajustar", "Ajustar"), ("descartar", "Descartar")))
    fmt = "Short" if c["formato"] == "short" else ("Horizontal" if c["formato"] == "horizontal" else "Temático")
    m, s = divmod(int(round(c["duracao"])), 60)
    return f"""<section class="corte {'short' if c['formato'] == 'short' else 'longo'}" id="c-{cid}">
<div class="midia"><video controls preload="metadata" src="/arquivo/{base}/publicar/video.mp4"></video>
<div class="thumbs">{thumbs}</div></div>
<div class="campos">
<div class="topo"><span class="selo">{fmt}</span><span class="selo">{m}:{s:02d}</span><span class="selo">{e(cid)}</span><span class="cont">{e(c.get('gancho', ''))}</span></div>
<div><div class="rot">Título</div><div class="opcoes">{opcoes}</div></div>
<div><div class="rot">Descrição</div><textarea name="descricao">{e(rev['descricao'])}</textarea><div class="cont">{len(rev['descricao'])} de 5000 caracteres</div></div>
<div><div class="rot">Tags</div><input type="text" name="tags" value="{e(rev['tags'])}"></div>
<div class="linha"><div><div class="rot">Data</div><input type="date" name="data" value="{e(rev['data'])}"></div>
<div><div class="rot">Hora</div><input type="time" name="hora" value="{e(rev['hora'])}"></div></div>
<div><div class="rot">Decisão</div><div class="decisao">{decisoes}</div></div>
<div><div class="rot">Nota para ajuste</div><input type="text" name="nota" value="{e(rev['nota'])}" placeholder="O que mudar neste corte"></div>
</div></section>"""


def montar_pagina(ep):
    cfg, cortes = dados_da_pagina(ep)
    m = M.carregar(cfg["canal"])
    destaque = m["cores"]["destaque"]
    return (PAGINA.replace("__DESTAQUE__", destaque)
            .replace("__TITULO__", html.escape(f"{cfg['podcast']} · {cfg['titulo']}"))
            .replace("__AVISO__", AVISO_TESTE if cfg.get("so_teste") else "")
            .replace("__CORTES__", "\n".join(_corte_html(c) for c in cortes))
            .replace("__IDS__", json.dumps([c["id"] for c in cortes]))), cfg, cortes


def salvar(ep, recebido):
    cfg, cortes = dados_da_pagina(ep)
    por_id = {c["id"]: c for c in cortes}
    erros = []
    for cid, r in recebido.items():
        if cid not in por_id:
            erros.append(f"corte desconhecido {cid}")
        elif r.get("decisao") == "aprovar" and not agenda.valida_data_hora(r.get("data", ""), r.get("hora", "")):
            erros.append(f"{cid} aprovado sem data e hora válidas")
        elif r.get("decisao") == "aprovar" and not 1 <= len(r.get("titulo", "")) <= 100:
            erros.append(f"{cid} com título vazio ou acima de 100 caracteres")
    if erros:
        return 400, {"erro": "; ".join(erros)}
    agora = datetime.now().strftime("%Y-%m-%d %H:%M")
    gravar_json(ep / "aprovacao.json", {"salvo_em": agora, "cortes": recebido})
    if cfg.get("so_teste"):
        return 200, {"hora": agora[-5:], "aprovados": 0, "aviso": "teste"}
    linhas = []
    for cid, r in recebido.items():
        c = por_id[cid]
        status = {"aprovar": "aprovado", "ajustar": "ajustar", "descartar": "descartado"}.get(r["decisao"], "proposto")
        linhas.append({"chave": f"{ep.name}|{cid}", "episodio": ep.name, "corte": cid, "formato": c["formato"],
                       "titulo": r["titulo"], "data": r["data"], "hora": r["hora"], "status": status})
    agenda.registrar(cfg["canal"], linhas)
    return 200, {"hora": agora[-5:], "aprovados": sum(1 for r in recebido.values() if r["decisao"] == "aprovar")}


def servidor(ep, porta):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _json(self, cod, obj):
            b = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(cod)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            caminho = unquote(urlparse(self.path).path)
            if caminho == "/":
                b = montar_pagina(ep)[0].encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)
                return
            if caminho.startswith("/arquivo/"):
                arq = (ep / caminho[len("/arquivo/"):]).resolve()
                if ep not in arq.parents or not arq.is_file():
                    self.send_error(404)
                    return
                self._arquivo(arq)
                return
            self.send_error(404)

        def _arquivo(self, arq):
            """Com suporte a Range, para o vídeo avançar e voltar no player."""
            tam = arq.stat().st_size
            tipo = mimetypes.guess_type(arq.name)[0] or "application/octet-stream"
            rng = self.headers.get("Range")
            ini, fim = 0, tam - 1
            if rng and rng.startswith("bytes="):
                a, _, b = rng[6:].partition("-")
                ini = int(a) if a else max(tam - int(b), 0)
                fim = int(b) if (a and b) else tam - 1
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {ini}-{fim}/{tam}")
            else:
                self.send_response(200)
            self.send_header("Content-Type", tipo)
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Content-Length", str(fim - ini + 1))
            self.end_headers()
            with open(arq, "rb") as f:
                f.seek(ini)
                resta = fim - ini + 1
                while resta > 0:
                    bloco = f.read(min(1 << 20, resta))
                    if not bloco:
                        break
                    try:
                        self.wfile.write(bloco)
                    except (BrokenPipeError, ConnectionResetError):
                        return
                    resta -= len(bloco)

        def do_POST(self):
            if urlparse(self.path).path != "/salvar":
                self.send_error(404)
                return
            n = int(self.headers.get("Content-Length", 0))
            try:
                recebido = json.loads(self.rfile.read(n))
            except json.JSONDecodeError:
                self._json(400, {"erro": "conteúdo inválido"})
                return
            self._json(*salvar(ep, recebido))

    srv = ThreadingHTTPServer(("127.0.0.1", porta), H)
    print(f"revisão em http://localhost:{porta}", flush=True)
    srv.serve_forever()


def aprovar_tudo(ep):
    """Aprova o lote inteiro com as datas propostas, sem a página. Trava no canal.yaml."""
    from .comum import CANAIS, ler_yaml
    cfg, cortes = dados_da_pagina(ep)
    arq = CANAIS / cfg["canal"] / "canal.yaml"
    piloto = (ler_yaml(arq) if arq.exists() else {}).get("piloto") or {}
    if not piloto.get("aprovar_sozinho"):
        return 403, {"erro": "piloto.aprovar_sozinho não está ligado no canal.yaml, use a página de revisão"}
    recebido = {}
    for c in cortes:
        r = dict(c["_rev"])
        if r["decisao"] in ("", "aprovar"):
            r["decisao"] = "aprovar"
        recebido[c["id"]] = r
    return salvar(ep, recebido)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episodio")
    ap.add_argument("--porta", type=int, default=8765)
    ap.add_argument("--aprovar-tudo", action="store_true")
    a = ap.parse_args()
    if a.aprovar_tudo:
        cod, res = aprovar_tudo(pasta_episodio(a.episodio))
        print(json.dumps(res, ensure_ascii=False))
        raise SystemExit(0 if cod == 200 else 1)
    servidor(pasta_episodio(a.episodio), a.porta)


if __name__ == "__main__":
    main()
