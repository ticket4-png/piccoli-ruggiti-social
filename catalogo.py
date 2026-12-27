#!/usr/bin/env python3
"""Legge il feed pubblico dei prodotti del negozio e salva titolo, link, colore e prezzo in statistiche/catalogo.json."""
import json, re
import xml.etree.ElementTree as ET
import requests
URL = "https://piccoli-ruggiti.myspreadshop.it/1597242/products.rss?pushState=false&targetPlatform=google"
r = requests.get(URL, timeout=180, headers={"User-Agent": "Mozilla/5.0"})
print(r.status_code, r.headers.get("content-type"), len(r.content))
r.raise_for_status()
out = []
for it in ET.fromstring(r.content).iter("item"):
    d = {}
    for e in it:
        k = e.tag.split("}")[-1]
        if k in ("title", "link", "color", "price", "product_type", "item_group_id", "id", "gender", "age_group") and k not in d:
            d[k] = (e.text or "").strip()
    out.append(d)
json.dump(out, open("statistiche/catalogo.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(out), out[:1])
