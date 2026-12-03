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

# ---- AUDIT colori: per ogni idea (versione light o dark di un motivo) elenca i colori in vendita ----
import re, collections
CHIARI={"bianco","bianco naturale","grigio melange","grigio chiaro","rosa","rosa antico","azzurro","azzurro chiaro","blu chiaro","sabbia","verde menta","menta","lavanda","giallo","giallo sole","pesca","crema","naturale","beige","verde asparago","grigio","malva","azalea","grigio erica","bianco/giallo","rosa/pois","rosa chiaro","lilla"}
SCURI={"nero","blu navy","navy","antracite","denim scuro","blu jeans","borgogna","mattone","indaco","bordeaux","grigio scuro","verde bosco","marrone","navy/cuori","blu scuro","zaffiro","viola","nero/grigio"}
ide=collections.defaultdict(lambda:{"titolo":"","colori":collections.Counter(),"prodotti":collections.Counter()})
for i in items:
    t=tit(i); link=i.findtext("link") or i.findtext(G+"link") or ""
    m=re.search(r"-A([0-9a-f]{10,})",link); key=m.group(1) if m else "?"
    col=(i.findtext(G+"color") or "").strip().lower()
    if not col:
        parti=t.rsplit("  ",1); col=parti[-1].strip().lower() if len(parti)>1 else t.split()[-1].lower()
    d=ide[key]; d["titolo"]=t.split(" - ")[0]; d["colori"][col]+=1
    d["prodotti"][(t.split(" - ",1)[1] if " - " in t else t).rsplit(col,1)[0].strip().lower()[:50]]+=1
out=[]
for k,d in ide.items():
    c=d["colori"]; nc=sum(v for x,v in c.items() if x in CHIARI); ns=sum(v for x,v in c.items() if x in SCURI)
    tipo="light" if nc>=ns else "dark"
    sbagliati=[x for x in c if (tipo=="dark" and x in CHIARI)]
    out.append({"idea":k,"titolo":d["titolo"],"tipo_stimato":tipo,"chiari":nc,"scuri":ns,"colori":dict(c),"chiari_su_dark":sbagliati,"link_esempio":""})
out.sort(key=lambda x:x["titolo"])
json.dump(out,open("media/anteprime/audit_colori.json","w"),ensure_ascii=False,indent=1)

# ---- campione grezzo per capire gli ID design ----
camp=[]
for i in items:
    t=tit(i)
    if t.startswith(("Annuncio Gravidanza Nonni","Papà Leone","Zia Loading","Mangio")):
        camp.append({"t":t,"img":i.findtext(G+"image_link"),"link":i.findtext("link") or i.findtext(G+"link"),"id":i.findtext(G+"id"),"group":i.findtext(G+"item_group_id")})
json.dump(camp,open("media/anteprime/campione.json","w"),ensure_ascii=False,indent=1)

# ---- AUDIT 2: per prodotto (sellable) colore predefinito vs colori offerti ----
import urllib.parse
CH2={"bianco","bianco naturale","grigio melange","grigio chiaro melange","rosa","rosa antico","rosa chiaro","azzurro","blu chiaro","celeste","sabbia","beige","beige sabbia","menta","verde menta","lavanda","giallo","giallo sole","giallo pastello","crema","natura","off white","bianco opaco","bianco lucido","verde asparago","malva","azalea","bianco/giallo limone","rosa/pois bianchi","turchese pastello","verde foschia","argento chiaro","carolina blue","grigio-azzurro","naturale/rosso","naturale/verde","pesca"}
sell=collections.defaultdict(lambda:{"titolo":"","prodotto":"","default":None,"colori":[]})
for i in items:
    t=tit(i); link=i.findtext("link") or i.findtext(G+"link") or ""
    q=urllib.parse.parse_qs(urllib.parse.urlparse(link).query)
    s=(q.get("sellable") or ["?"])[0]; app=(q.get("appearance") or ["?"])[0]
    img=i.findtext(G+"image_link") or ""; m=re.search(r"DPT\d+A(\d+)",img); dapp=m.group(1) if m else None
    tt=t.split(" - ",1); prod_col=tt[1] if len(tt)>1 else t
    col=None
    for c in sorted(CH2|{"nero","blu navy","navy","antracite","denim scuro","blu jeans","borgogna","mattone","indaco","grigio grafite","grafite melange","antracite melange","blu scuro","navy/cuori multicolore","rosso borgogna","verde militare","abete","cioccolato","moka","blu royal","blu oceano","rosso","verde","viola","kaki","terracotta","arancione","arancio scuro","verde kelly","verde smeraldo","blu pavone","azzurrognolo scuro","zaffiro azzurro antico screziato","verde salvia","grigio melange","trasparente lucido"},key=len,reverse=True):
        if prod_col.lower().endswith(" "+c): col=c; break
    d=sell[s]; d["titolo"]=tt[0]; d["prodotto"]=prod_col[:len(prod_col)-len(col or "")].strip() if col else prod_col
    d["colori"].append(col or prod_col)
    if app==dapp: d["default"]=col
probl=[]
for s,d in sell.items():
    dl=d["default"] in CH2 if d["default"] else None
    cs=set(d["colori"]); chiari={c for c in cs if c in CH2}; scuri=cs-chiari
    if dl is True and scuri: probl.append({"titolo":d["titolo"],"prodotto":d["prodotto"],"default":d["default"],"da_togliere":sorted(scuri),"sellable":s})
    if dl is False and chiari: probl.append({"titolo":d["titolo"],"prodotto":d["prodotto"],"default":d["default"],"da_togliere":sorted(chiari),"sellable":s})
probl.sort(key=lambda x:(x["titolo"],x["prodotto"]))
json.dump({"prodotti_totali":len(sell),"problemi":probl},open("media/anteprime/audit_sellable.json","w"),ensure_ascii=False,indent=1)
