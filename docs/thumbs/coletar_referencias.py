"""Versão direta: lê a página do canal e pareia cada vídeo com o título e as views que vêm logo depois."""
import json, re, sys, time, urllib.request
from pathlib import Path
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
def views(t):
    t = t.replace("\xa0", " ").lower()
    m = re.match(r"([\d.,]+)\s*(mil|mi|bi|k|m|b)?", t)
    num = m.group(1)
    mult = {"mil": 1e3, "k": 1e3, "mi": 1e6, "m": 1e6, "bi": 1e9, "b": 1e9}.get(m.group(2) or "", 1)
    num = num.replace(".", "").replace(",", ".") if "," in num or m.group(2) in ("mil", "mi", "bi") else num.replace(",", "")
    return int(float(num) * mult)
out = {}
arq = Path(".trabalho/bench/bench.json")
for h in sys.argv[1:]:
    req = urllib.request.Request(f"https://www.youtube.com/@{h}/videos", headers={"User-Agent": UA, "Accept-Language": "pt-BR,pt;q=0.9"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "ignore")
    nome = re.search(r'"channelMetadataRenderer":\{"title":"([^"]+)"', html)
    insc = re.search(r'"([\d.,]+\s*(?:mil|mi)?\s*(?:de )?inscritos)"', html)
    ids = [(m.start(), m.group(1)) for m in re.finditer(r'"contentId":"([\w-]{11})","contentType":"LOCKUP_CONTENT_TYPE_VIDEO"', html)]
    vids = []
    for k, (pos, vid) in enumerate(ids):
        # no lockupViewModel o título e as views vêm antes do contentId
        ini = ids[k - 1][0] if k > 0 else max(0, pos - 20000)
        bloco = html[ini:pos]
        tits = re.findall(r'"lockupMetadataViewModel":\{"title":\{"content":"((?:[^"\\]|\\.)+)"', bloco)
        vws = re.findall(r'"accessibilityLabel":"([\d.,]+(?:\s|\\u00a0| )*(?:mil|mi|bi)?)\s*(?:de )?visualiza', bloco)
        if vid not in [v["id"] for v in vids]:
            vids.append({"id": vid, "titulo": json.loads('"' + tits[-1] + '"') if tits else "",
                         "views": views(vws[-1].replace("\\u00a0", " ")) if vws else 0})
    vids.sort(key=lambda v: -v["views"])
    out[h] = {"nome": nome.group(1) if nome else h, "inscritos": insc.group(1) if insc else "", "videos": vids}
    print(f"{h:22s} {out[h]['nome'][:28]:28s} {out[h]['inscritos']:22s} {len(vids)} vídeos, top {vids[0]['views'] if vids else 0:,}")
    time.sleep(6)
antigo = json.loads(arq.read_text()) if arq.exists() else {}
antigo.update(out); arq.write_text(json.dumps(antigo, ensure_ascii=False, indent=2))
