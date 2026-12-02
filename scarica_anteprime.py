"""Scarica dal feed Google dello Spreadshop le foto prodotto (con modello) dei motivi in
anteprime_richieste.json -> media/anteprime/<slug>-<n>.jpg + indice.json + log.txt"""
import json, os, gzip, traceback, urllib.request, xml.etree.ElementTree as ET
FEED="https://piccoli-ruggiti.myspreadshop.it/1597242/products.rss?pushState=false&targetPlatform=google"
G="{http://base.google.com/ns/1.0}"
os.makedirs("media/anteprime",exist_ok=True)
log=open("media/anteprime/log.txt","w")
def leggi(r):
    b=r.read(); return gzip.decompress(b) if b[:2]==b"\x1f\x8b" else b
req=json.load(open("anteprime_richieste.json"))
try:
    xml=leggi(urllib.request.urlopen(urllib.request.Request(FEED,headers={"User-Agent":"Mozilla/5.0","Accept-Encoding":"gzip"}),timeout=180))
    items=list(ET.fromstring(xml).iter("item"))
except Exception:
    log.write(traceback.format_exc()); log.close(); raise SystemExit(0)
def tit(i): return i.findtext("title") or i.findtext(G+"title") or ""
pref=sorted({tit(i).split(" - ")[0] for i in items})
log.write(f"items {len(items)}\nMOTIVI:\n"+"\n".join(pref)+"\n")
IMGH={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
      "Referer":"https://piccoli-ruggiti.myspreadshop.it/","Accept":"image/avif,image/webp,image/apng,image/*,*/*;q=0.8"}
idx=[]
for r in req["motivi"]:
    cand=[i for i in items if all(k.lower() in tit(i).split(" - ")[0].lower() for k in r["parole"])]
    scelti=[]
    for tipo in r.get("tipi",[]):   # (pezzo di nome prodotto, colore)
        for i in cand:
            t=tit(i).lower()
            if tipo[0].lower() in t and t.rstrip().endswith(tipo[1].lower()) and i not in scelti:
                scelti.append(i); break
    if not scelti: scelti=cand[:3]
    for n,i in enumerate(scelti[:req.get("max_per_motivo",4)]):
        u=i.findtext(G+"image_link"); f=f"media/anteprime/{r['slug']}-{n}.jpg"
        try:
            import subprocess
            u2=u.replace("width=1000,height=1000","width=1200,height=1200")
            rc=subprocess.run(["curl","-sS","-L","--http2","--compressed","-o",f,"-w","%{http_code}","-A",IMGH["User-Agent"],
                "-H","Referer: https://piccoli-ruggiti.myspreadshop.it/","-H","Accept: image/avif,image/webp,image/*,*/*;q=0.8",
                "-H","Accept-Language: it-IT,it;q=0.9",u2],capture_output=True,text=True,timeout=90)
            if rc.stdout.strip()!="200":
                os.path.exists(f) and os.remove(f); raise Exception("curl "+rc.stdout+" "+rc.stderr[:200])
            idx.append({"slug":r["slug"],"titolo":tit(i),"file":f})
        except Exception as e: idx.append({"slug":r["slug"],"titolo":tit(i),"errore":str(e),"url":u})
    log.write(f"{r['slug']}: candidati {len(cand)}, scelti {len(scelti)}\n")
json.dump(idx,open("media/anteprime/indice.json","w"),ensure_ascii=False,indent=1)
log.close()
