#!/usr/bin/env python3
"""Sola lettura: profili pubblici professionali di Instagram (Business Discovery ufficiale).
Stampa follower e contenuti recenti con piu' reazioni. Non pubblica e non salva nulla."""
import os, re, statistics, time
from pubblica import ErroreMeta, chiama, info_account

nomi = re.split(r"[\s,]+", os.environ.get("PROFILI", "").strip())
_, _, ig, _ = info_account()
campi = "caption,like_count,comments_count,media_product_type,media_type,timestamp,permalink"
extra = ",view_count"
for n in [x for x in nomi if x][:45]:
    r = None
    for c in (campi + extra, campi):
        try:
            r = chiama("GET", ig, fields=f"business_discovery.username({n}){{username,name,biography,website,followers_count,media_count,media.limit(40){{{c}}}}}")["business_discovery"]
            break
        except ErroreMeta as e:
            err = str(e)
            if "view_count" in err and c != campi:
                extra = ""; continue
            break
    if not r:
        print(f"## {n}: NO ({err[:110]})"); time.sleep(1); continue
    m = r.get("media", {}).get("data", [])
    lk = [x.get("like_count") or 0 for x in m]
    print(f"\n## @{r['username']} | {r.get('name')} | follower {r['followers_count']} | post {r['media_count']} | like mediana {statistics.median(lk) if lk else 0} | {r.get('website')}")
    print("   bio:", (r.get("biography") or "").replace("\n", " / ")[:200])
    m.sort(key=lambda x: (x.get("view_count") or 0, (x.get("like_count") or 0) + 3 * (x.get("comments_count") or 0)), reverse=True)
    for x in m[:6]:
        print(f"   - {x['timestamp'][:10]} {x.get('media_product_type')}/{x.get('media_type')} viste {x.get('view_count')} like {x.get('like_count')} comm {x.get('comments_count')} | {(x.get('caption') or '').replace(chr(10),' ')[:170]} | {x.get('permalink')}")
    time.sleep(1)
