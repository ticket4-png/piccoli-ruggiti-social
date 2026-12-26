#!/usr/bin/env python3
"""Carica su YouTube (Short) gli episodi del calendario con l'API ufficiale YouTube Data v3.
Gli episodi futuri vengono caricati privati con publishAt: YouTube li rende pubblici da solo all'orario.
Stato in youtube_stato.json (mai doppioni). Uso: python youtube.py [--prova]"""
import json, os, re, sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import requests

ROMA = ZoneInfo("Europe/Rome")
STATO = "youtube_stato.json"
CANALE = "UC0wfK4yLMFR-Cb4PytKujGg"  # Piccoli Ruggiti: si carica solo qui
FILE = {"2026-12-20-reel-famiglia-leone-ep1": "2026-12-famiglia-leone/ep1-zia-gelato-musica.mp4"}
NEGOZIO = "https://piccoli-ruggiti.myspreadshop.it/?utm_source=youtube&utm_medium=social&utm_campaign="


TITOLI = {1: "Quando la zia dice \"solo un gelatino\"", 5: "Lo zio scopre che farà il padrino",
          6: "Il primo calcetto nel pancione", 8: "Papà taxi: corsa gratis, pagamento in abbracci"}


def prepara(v):
    t = v["testo"]
    m = re.match(r"La Famiglia Leone, episodio (\d+) \S+ (.*)", t.split("\n")[0])
    if v.get("youtube_titolo"):
        titolo = v["youtube_titolo"]
    elif m:
        frase = re.split(r"(?<=[.!?…])\s|\.\.\.", m.group(2))[0].rstrip(" .:")
        frase = TITOLI.get(int(m.group(1)), frase)
        titolo = f"{frase} 🦁 La Famiglia Leone, ep. {m.group(1)}"
    else:
        titolo = re.split(r"(?<=[.!?])\s", t.split("\n")[0])[0]
    tag = re.findall(r"#(\w+)", t)
    # gli sconti hanno una scadenza e i video restano: via le righe promo e il link in bio
    righe = [r for r in t.split("\n") if "🏷️" not in r and "Link in bio" not in r]
    desc = re.sub(r"\n{3,}", "\n\n", "\n".join(righe)).strip()
    desc = f"👉 {NEGOZIO}{v['id']}\n\n{desc} #shorts"
    return titolo[:100].replace("<", "").replace(">", ""), desc.replace("<", "").replace(">", ""), tag


def token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    if r.status_code != 200:
        sys.exit(f"Accesso YouTube rifiutato: {r.json().get('error')} (rifare il collegamento)")
    return r.json()["access_token"]


def controlla_canale(tok):
    r = requests.get("https://www.googleapis.com/youtube/v3/channels", timeout=60,
                     params={"part": "snippet", "mine": "true"}, headers={"Authorization": f"Bearer {tok}"})
    if r.status_code != 200:
        sys.exit(f"Lettura canale fallita: {r.status_code} {r.text[:300]}")
    ids = {c["id"]: c["snippet"]["title"] for c in r.json().get("items", [])}
    if CANALE not in ids:
        sys.exit(f"Canale sbagliato: il collegamento punta a {list(ids.values())}. Nessun video caricato.")
    print("Canale collegato:", ids[CANALE])


def carica(tok, v, titolo, desc, tag, quando):
    stato = {"selfDeclaredMadeForKids": False, "privacyStatus": "public"}
    if quando > datetime.now(timezone.utc) + timedelta(minutes=10):
        stato.update(privacyStatus="private", publishAt=quando.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    file = os.path.join("media", FILE.get(v["id"], v["immagini"][0])); peso = os.path.getsize(file)
    h = {"Authorization": f"Bearer {tok}"}
    r = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                      headers={**h, "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(peso)}, timeout=60,
                      json={"snippet": {"title": titolo, "description": desc, "tags": tag, "categoryId": "1",
                                        "defaultLanguage": "it", "defaultAudioLanguage": "it"}, "status": stato})
    r.raise_for_status()
    with open(file, "rb") as f:
        r = requests.put(r.headers["Location"], headers={**h, "Content-Type": "video/mp4"}, data=f, timeout=600)
    r.raise_for_status()
    return r.json()


def annulla(tok, video):
    """Toglie la pubblicazione programmata a un video ancora privato: resta privato, non viene cancellato."""
    h = {"Authorization": f"Bearer {tok}"}; url = "https://www.googleapis.com/youtube/v3/videos"
    leggi = lambda: requests.get(url, timeout=60, headers=h, params={"part": "status,snippet", "id": video}).json().get("items", [])
    v = leggi()
    if not v or v[0]["snippet"]["channelId"] != CANALE or v[0]["status"]["privacyStatus"] != "private":
        sys.exit("Video non trovato, di un altro canale o non privato: non tocco nulla.")
    r = requests.put(url, timeout=60, headers=h, params={"part": "status"}, json={"id": video, "status": {
        "privacyStatus": "private", "selfDeclaredMadeForKids": False}})
    if r.status_code != 200:
        sys.exit(f"Modifica rifiutata: {r.status_code} {r.text[:300]}")
    st = leggi()[0]["status"]
    print("Dopo:", v[0]["snippet"]["title"], "|", st["privacyStatus"], "| programmato:", st.get("publishAt"))
    if st.get("publishAt"):
        sys.exit("La programmazione risulta ancora attiva.")


def main():
    prova = "--prova" in sys.argv
    cal = json.load(open("calendario.json", encoding="utf-8"))
    cal = cal if isinstance(cal, list) else cal["post"]
    fatto = json.load(open(STATO, encoding="utf-8")) if os.path.exists(STATO) else {}
    voci = [v for v in cal if v["tipo"] == "reel" and ("famiglia-leone" in v["id"] or v.get("youtube")) and v["id"] not in fatto]
    if not prova and not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        print("YouTube non ancora collegato: niente da fare."); return
    tok = None if prova else token()
    if tok:
        controlla_canale(tok)
    if "--controllo" in sys.argv:
        return
    if tok and os.environ.get("ANNULLA"):
        annulla(tok, os.environ["ANNULLA"]); return
    errori = 0
    for v in voci:
        quando = datetime.strptime(v["quando"], "%Y-%m-%d %H:%M").replace(tzinfo=ROMA)
        titolo, desc, tag = prepara(v)
        print(f"{v['quando']} | {titolo} | {len(titolo)} caratteri")
        if prova:
            print("   " + desc.replace("\n", "\n   ")); continue
        try:
            r = carica(tok, v, titolo, desc, tag, quando)
        except requests.HTTPError as e:
            errori += 1; print("   ERRORE", e.response.status_code, e.response.text[:300]); break
        fatto[v["id"]] = {"video": r["id"], "link": f"https://youtube.com/shorts/{r['id']}", "quando": v["quando"], "privacy": r["status"]["privacyStatus"]}
        json.dump(fatto, open(STATO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("   ok", fatto[v["id"]]["link"])
    sys.exit(1 if errori else 0)


if __name__ == "__main__":
    main()
