"""Scarica dal feed Google dello Spreadshop le immagini prodotto (anteprime indossate/capo)
dei motivi indicati in anteprime_richieste.json -> media/anteprime/ + media/anteprime/indice.json"""
import json, re, os, urllib.request, xml.etree.ElementTree as ET
FEED="https://piccoli-ruggiti.myspreadshop.it/1597242/products.rss?pushState=false&targetPlatform=google"
G="{http://base.google.com/ns/1.0}"
req=json.load(open("anteprime_richieste.json"))
os.makedirs("media/anteprime",exist_ok=True)
ua={"User-Agent":"Mozilla/5.0 (compatible; piccoli-ruggiti-bot)","Accept-Encoding":"gzip"}
import gzip
def leggi(r):
    b=r.read()
    return gzip.decompress(b) if b[:2]==b"\x1f\x8b" else b
import traceback
log=open("media/anteprime/log.txt","w")
try:
    resp=urllib.request.urlopen(urllib.request.Request(FEED,headers={**ua,"Accept":"application/rss+xml,application/xml,*/*"}),timeout=180)
    xml=leggi(resp); log.write(f"feed {resp.status} {len(xml)} byte\n{xml[:300]!r}\n")
    items=list(ET.fromstring(xml).iter("item")); log.write(f"items {len(items)}\n")
    if items: log.write("esempio titoli: "+" | ".join((i.findtext("title") or i.findtext(G+"title") or "") for i in items[:15])+"\n")
except Exception:
    log.write(traceback.format_exc()); log.close(); raise SystemExit(0)
idx=[]; cont={}
for it in items:
    t=(it.findtext("title") or it.findtext(G+"title") or "")
    pid=it.findtext(G+"id") or ""
    imgs=[it.findtext(G+"image_link")]+[e.text for e in it.findall(G+"additional_image_link")]
    for r in req["motivi"]:
        if all(k.lower() in t.lower() for k in r["parole"]) and cont.get(r["slug"],0)<req.get("max_per_motivo",8):
            n=cont.get(r["slug"],0)
            for j,u in enumerate([i for i in imgs if i][:2]):
                f=f"media/anteprime/{r['slug']}-{n}-{j}.jpg"
                try:
                    data=leggi(urllib.request.urlopen(urllib.request.Request(u,headers=ua),timeout=60))
                    open(f,"wb").write(data); idx.append({"slug":r["slug"],"titolo":t,"id":pid,"file":f,"url":u})
                except Exception as e: idx.append({"slug":r["slug"],"titolo":t,"errore":str(e),"url":u})
            cont[r["slug"]]=n+1
json.dump(idx,open("media/anteprime/indice.json","w"),ensure_ascii=False,indent=1)
print(cont); log.write(json.dumps(cont)+"\n"); log.close()
