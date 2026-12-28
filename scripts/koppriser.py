"""Läser pris och lagerstatus på köpsidorna som sajten länkar till, en gång per dygn.

Källan är butikens egen produktmärkning på sidan (schema.org, fältet offers), samma uppgift som butiken ger till Google.
Bara priser i svenska kronor tas med. Sidor som butikens robots.txt inte vill att vi läser hoppas över, och då visas inget pris.

Adresserna kommer från site/produkter.json, köplänkarna i site/compat.json och data/butiksval.json (samma vara i fler färger och butiker).
Resultat: historik/koppriser.json (allt) och site/koppriser.json:
    {"uppdaterad": "...", "u": {adress: [pris, i lager 1/0]}}
Ett pris som inte har gått att läsa om på fyra dygn visas inte längre. Kör med FORCE=1 för att köra direkt.
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

ROOT = Path(__file__).resolve().parent.parent
SITE, HIST = ROOT / "site", ROOT / "historik"
FIL = (HIST if HIST.exists() else ROOT / "data") / "koppriser.json"
UA = "OobiloBot/1.0 (+https://oobilo.se/kontakt/)"
HEADERS = {"User-Agent": UA, "Accept-Language": "sv-SE,sv;q=0.9"}
EJ_KOP = re.compile(r"\.pdf|scene7\.com|support\.|/faq|storyblok|googleapis\.com|tradera\.com")
MAX_ALDER = timedelta(days=4)
_ROBOTS: dict[str, RobotFileParser | None] = {}


def nu() -> datetime:
    return datetime.now(timezone.utc)


def far_lasa(u: str) -> bool:
    h = urlparse(u).netloc
    if h not in _ROBOTS:
        rp = RobotFileParser()
        try:
            r = requests.get(f"https://{h}/robots.txt", headers=HEADERS, timeout=20)
            if r.status_code == 200:
                rp.parse(r.text.splitlines())
            elif r.status_code == 404:
                rp.parse([])
            else:
                rp = None
        except requests.RequestException:
            rp = None
        _ROBOTS[h] = rp
    rp = _ROBOTS[h]
    return bool(rp and rp.can_fetch(UA, u) and rp.can_fetch("ClaudeBot", u))


def _noder(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from _noder(v)
    elif isinstance(o, list):
        for v in o:
            yield from _noder(v)


def tal(x) -> float | None:
    s = re.sub(r"[^\d.,]", "", str(x))
    if re.search(r",\d{2}$", s):
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s.replace(",", "")) or None
    except ValueError:
        return None


def las(html: str) -> dict | None:
    """Pris, lager och namn ur sidans produktmärkning. Flera varianter: lägsta priset bland dem som finns i lager."""
    ut, namn, text = [], "", ""
    for t in re.findall(r"<script[^>]*application/ld(?:\+|&#x2B;)json[^>]*>(.*?)</script>", html, re.S):
        try:
            j = json.loads(t, strict=False)
        except ValueError:
            continue
        for o in _noder(j):
            if str(o.get("@type")) in ("Product", "ProductGroup") and not namn:
                namn, text = unescape(str(o.get("name") or "")), unescape(str(o.get("description") or ""))
            p = o.get("price", o.get("lowPrice"))
            if p is not None and o.get("priceCurrency") == "SEK" and tal(p):
                ut.append((tal(p), "InStock" in str(o.get("availability")) or "LimitedAvailability" in str(o.get("availability"))))
    if not ut:
        # Cybex butik har ibland bara priset i sidhuvudet och lagret i en egen ruta.
        p = re.search(r'og:product:price:amount" content="([\d.,]+)"', html)
        lag = re.search(r'b-product_details-availability">\s*<div class="b-product_availability m-(\w+)', html)
        if not (p and lag and re.search(r'og:product:price:currency" content="SEK"', html)):
            return None
        ut.append((tal(p[1]), not re.search(r"out|not|coming", lag[1])))
    lager = [p for p, i in ut if i]
    return {"pris": round(min(lager or [p for p, _ in ut])), "lager": bool(lager), "namn": namn, "text": text[:300]}


def adresser() -> list[str]:
    prod = json.loads((SITE / "produkter.json").read_text(encoding="utf-8"))
    ut = [p["u"] for t in ("vagn", "skydd", "bas", "stol") for p in prod[t].values()]
    for r in json.loads((SITE / "compat.json").read_text(encoding="utf-8")):
        u = r.get("k") or r["u"]
        if not r["a"].startswith("Ingen adapter") and not re.search(r"(?i)följer med|^medföljande", r["a"]) and not r.get("ingen_ny"):
            ut.append(u)
    val = json.loads((ROOT / "data" / "butiksval.json").read_text(encoding="utf-8"))
    ut += [x["u"] for t in ("vagn", "skydd", "bas", "adapter") for lst in val.get(t, {}).values() for x in lst]
    ut += [x["u"] for d in val.get("paket", {}).values() for lst in d.values() for x in lst]
    return [u for u in dict.fromkeys(ut) if not EJ_KOP.search(u)]


def byt() -> None:
    """Är varan vi länkar till slut? Byt då till samma modell i en annan färg eller butik som har den i lager. Körs bara i bygget."""
    pris = json.loads((SITE / "koppriser.json").read_text(encoding="utf-8"))["u"]
    val = json.loads((ROOT / "data" / "butiksval.json").read_text(encoding="utf-8"))
    fil = SITE / "produkter.json"
    prod = json.loads(fil.read_text(encoding="utf-8"))
    for t in ("vagn", "skydd", "bas"):
        for n, p in prod[t].items():
            if p["u"] not in pris or pris[p["u"]][1]:
                continue
            h = urlparse(p["u"]).netloc
            K = [x["u"] for x in val.get(t, {}).get(n, []) if pris.get(x["u"], [0, 0])[1]]
            if K:
                ny = min(K, key=lambda u: (urlparse(u).netloc != h, pris[u][0]))
                print("Slut i lager, byter:", n, p["u"], "->", ny)
                p["u"] = ny
    fil.write_text(json.dumps(prod, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> None:
    if "--byt" in sys.argv:
        return byt()
    g = json.loads(FIL.read_text(encoding="utf-8")) if FIL.exists() else {"senast": None, "u": {}}
    lista = adresser()
    if not os.environ.get("FORCE") and g["senast"] and nu() - datetime.fromisoformat(g["senast"]) < timedelta(hours=20) and all(u in g["u"] for u in lista):
        print("Priserna lästes", g["senast"], "– hoppar över.")
    else:
        # Högst en sida per sekund och butik. Nya adresser alltid, andra bara om de är äldre än 20 timmar.
        for u in lista:
            f = g["u"].get(u, {})
            if not os.environ.get("FORCE") and f.get("forsok") and nu() - datetime.fromisoformat(f["forsok"]) < timedelta(hours=20):
                continue
            ny = {**f, "forsok": nu().isoformat(timespec="minutes")}
            if far_lasa(u):
                try:
                    r = requests.get(u, headers=HEADERS, timeout=25)
                    d = las(r.text) if r.status_code == 200 else None
                    if d:
                        ny.update(d, last=nu().isoformat(timespec="minutes"))
                    elif r.status_code in (404, 410):
                        ny["lager"] = False
                except requests.RequestException as ex:
                    print("fel", u, type(ex).__name__)
                time.sleep(1.1)
            else:
                ny["hindrad"] = True
            g["u"][u] = ny
        g["u"] = {u: g["u"][u] for u in lista if u in g["u"]}
        g["senast"] = nu().isoformat(timespec="minutes")
        FIL.parent.mkdir(parents=True, exist_ok=True)
        FIL.write_text(json.dumps(g, ensure_ascii=False, indent=1), encoding="utf-8")
    ut = {u: [f["pris"], 1 if f.get("lager") else 0] for u, f in g["u"].items() if f.get("last") and nu() - datetime.fromisoformat(f["last"]) < MAX_ALDER}
    (SITE / "koppriser.json").write_text(json.dumps({"uppdaterad": g["senast"], "u": ut}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Priser på", len(ut), "av", len(lista), "köpsidor,", sum(1 for x in ut.values() if not x[1]), "slut i lager")


if __name__ == "__main__":
    main()
