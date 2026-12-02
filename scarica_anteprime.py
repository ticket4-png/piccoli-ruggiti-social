"""Scarica dal feed Google dello Spreadshop le immagini prodotto (anteprime indossate/capo)
dei motivi indicati in anteprime_richieste.json -> media/anteprime/ + media/anteprime/indice.json"""
import json, re, os, urllib.request, xml.etree.ElementTree as ET
FEED="https://piccoli-ruggiti.myspreadshop.it/1597242/products.rss?pushState=false&targetPlatform=google"
G="{http://base.google.com/ns/1.0}"
req=json.load(open("anteprime_richieste.json"))
os.makedirs("media/anteprime",exist_ok=True)
ua={"User-Agent":"Mozilla/5.0 (compatible; piccoli-ruggiti-bot)"}
xml=urllib.request.urlopen(urllib.request.Request(FEED,headers=ua),timeout=120).read()
items=ET.fromstring(xml).iter("item")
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
                    data=urllib.request.urlopen(urllib.request.Request(u,headers=ua),timeout=60).read()
                    open(f,"wb").write(data); idx.append({"slug":r["slug"],"titolo":t,"id":pid,"file":f,"url":u})
                except Exception as e: idx.append({"slug":r["slug"],"titolo":t,"errore":str(e),"url":u})
            cont[r["slug"]]=n+1
json.dump(idx,open("media/anteprime/indice.json","w"),ensure_ascii=False,indent=1)
print(cont)
