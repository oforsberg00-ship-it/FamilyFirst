"""Kontrollerar alla utgående länkar en gång per dygn.

Testar köplänkar för adaptrar (compat.json, fältet k), produktsidor för vagnar och babyskydd
(produkter.json) och källänkar (compat.json, fältet u). En länk räknas som fel om sidan:
  - svarar 404/410 eller liknande,
  - visar en "sidan finns inte"-sida, eller
  - skickar vidare till en annan sida än produkten (t.ex. en kategorilista eller en annan modell).

Svar som 403, 429 och 5xx räknas som "okänd" eftersom vissa butiker spärrar robotar. Då ändras
ingenting. En länk som är fel två körningar i rad räknas som trasig: sajten visar då en
Tradera-sökning i stället, och ett ärende öppnas på GitHub med listan.

Resultatet sparas i historik/lankstatus.json (grenen historik) och kopieras till site/lankstatus.json.
Kör med FORCE=1 för att köra oavsett när den senast kördes.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

import requests

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
HIST = ROOT / "historik"
STATUS_FIL = (HIST if HIST.exists() else ROOT / "data") / "lankstatus.json"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")
HEADERS = {"User-Agent": UA, "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.8",
           "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
SOFT404 = re.compile(r"<title>[^<]{0,120}(404|not found|page not found|hittades inte|sidan finns inte|error \|)",
                     re.I)
GRANS = 2  # antal fel i rad innan länken räknas som trasig


def nu() -> datetime:
    return datetime.now(timezone.utc)


def nycklar(u: str) -> list[str]:
    """Delar av adressen som ska finnas kvar efter en omdirigering för att det ska vara samma produkt."""
    p = unquote(urlparse(u).path).rstrip("/")
    sista = re.sub(r"\.html?$", "", p.split("/")[-1]).lower()
    ids = [i.lower() for i in re.findall(r"[A-Za-z]*\d{4,}[A-Za-z0-9\-]*", p)]
    return [k for k in [sista, *ids] if k]


_SITEMAPS: dict[str, set[str] | None] = {}


def sitemap_adresser(u: str) -> set[str] | None:
    """Alla adresser i butikens sitemap (den för rätt språk om det finns flera). None om den inte går att läsa."""
    p = urlparse(u)
    lokal = next((d for d in p.path.lower().split("/") if re.fullmatch(r"[a-z]{2}(-[a-z]{2})?", d)), "")
    nyckel = f"{p.netloc}|{lokal}"
    if nyckel in _SITEMAPS:
        return _SITEMAPS[nyckel]
    ut: set[str] = set()
    try:
        robots = requests.get(f"{p.scheme}://{p.netloc}/robots.txt", headers=HEADERS, timeout=20).text
        kandidater = re.findall(r"(?im)^sitemap:\s*(\S+)", robots) or [f"{p.scheme}://{p.netloc}/sitemap.xml"]
        att_lasa, sedda = list(kandidater), 0
        while att_lasa and sedda < 12:
            sm = att_lasa.pop(0)
            r = requests.get(sm, headers=HEADERS, timeout=30)
            sedda += 1
            if r.status_code != 200:
                continue
            locs = re.findall(r"<loc>\s*([^<\s]+)", r.text)
            if "<sitemapindex" in r.text:
                barn = [x for x in locs if lokal and lokal in x.lower()] or locs[:5]
                att_lasa.extend(barn[:6])
            else:
                ut.update(unquote(x).lower().rstrip("/") for x in locs)
    except requests.RequestException:
        pass
    _SITEMAPS[nyckel] = ut or None
    return _SITEMAPS[nyckel]


def i_sitemap(u: str) -> bool | None:
    adresser = sitemap_adresser(u)
    if adresser is None:
        return None
    ren = unquote(u.split("?")[0]).lower().rstrip("/")
    if ren in adresser:
        return True
    # Babyshops sitemap saknar produkter (tom products.xml). Då säger den inget om produktsidan.
    if "/p/" in ren and not any("/p/" in a for a in adresser):
        return None
    ids = [i.lower() for i in re.findall(r"_-[a-z0-9]+|\d{5,}[a-z0-9\-]*", ren)]
    return any(i in a for i in ids for a in adresser) if ids else False


def kolla(u: str) -> tuple[str, str]:
    if "tradera.com/search" in u or "blocket.se" in u:
        return "ok", "sökning"
    try:
        r = requests.get(u, headers=HEADERS, timeout=25, allow_redirects=True)
    except requests.RequestException as ex:
        return "okänd", f"nätverksfel: {type(ex).__name__}"
    kod = r.status_code
    if kod in (401, 403, 429) or kod >= 500:
        finns = i_sitemap(u)
        if finns:
            return "ok", f"HTTP {kod}, men adressen finns i butikens sitemap"
        if finns is False:
            return "fel", f"HTTP {kod} och adressen finns inte i butikens sitemap"
        return "okänd", f"HTTP {kod} (butiken spärrar troligen robotar)"
    if kod >= 400:
        return "fel", f"HTTP {kod}"
    if "pdf" in r.headers.get("content-type", ""):
        return "ok", "pdf"
    if SOFT404.search(r.text[:30000]):
        return "fel", "sidan säger att produkten inte finns"
    slut = unquote(r.url).lower()
    nk = nycklar(u)
    if nk and not any(k in slut for k in nk):
        return "fel", f"skickas vidare till {r.url}"
    return "ok", ""


def alla_lankar() -> dict[str, dict]:
    compat = json.loads((SITE / "compat.json").read_text(encoding="utf-8"))
    prod = json.loads((SITE / "produkter.json").read_text(encoding="utf-8"))
    ut: dict[str, dict] = {}
    for r in compat:
        if r.get("k"):
            ut.setdefault(r["k"], {"typ": "köp adapter", "namn": r["a"]})
        if r["a"].startswith("Ingen adapter"):
            continue
        typ = "köp adapter" if not r.get("k") else "källa"
        ut.setdefault(r["u"], {"typ": typ, "namn": r["a"] if typ != "källa" else f"källa för {r['v']}"})
    for typ, ord_ in (("vagn", "vagn"), ("skydd", "babyskydd"), ("stol", "bilbarnstol"), ("bas", "bas")):
        for namn, p in prod.get(typ, {}).items():
            ut.setdefault(p["u"], {"typ": "köp " + ord_, "namn": namn})
    return ut


def arende(trasiga: list[tuple[str, dict]], okanda: list[tuple[str, dict]]) -> None:
    """Öppnar, uppdaterar eller stänger ett ärende på GitHub. Hoppas över lokalt."""
    if not os.environ.get("GITHUB_ACTIONS") or not os.environ.get("GH_TOKEN") or not shutil.which("gh"):
        return
    titel = "Länkkontroll: trasiga länkar"
    sok = subprocess.run(["gh", "issue", "list", "--state", "open", "--search", f'in:title "{titel}"',
                          "--json", "number", "--jq", ".[0].number"], capture_output=True, text=True)
    nr = sok.stdout.strip()
    if not trasiga and not okanda:
        if nr:
            subprocess.run(["gh", "issue", "close", nr, "--comment", "Alla länkar fungerar igen."])
        return
    delar = [f"Länkkontrollen {nu():%Y-%m-%d}."]
    if trasiga:
        delar.append(f"{len(trasiga)} länkar har varit fel minst {GRANS} körningar i rad. Sajten visar en "
                     "Tradera-sökning i stället tills länken är rättad. Rätta länken i site/compat.json "
                     "(fältet k) eller site/produkter.json.\n\n"
                     + "\n".join(f"- **{i['typ']}** – {i['namn']}: {u}\n  - {i['orsak']}" for u, i in trasiga))
    else:
        delar.append("Inga trasiga länkar.")
    if okanda:
        delar.append("### Kunde inte kontrolleras automatiskt\nDe här butikerna spärrar GitHubs servrar, så "
                     "kontrollen har inte kunnat se sidorna på minst en vecka. Klicka igenom dem för hand ibland:\n\n"
                     + "\n".join(f"- {i['typ']} – {i['namn']}: {u}" for u, i in okanda))
    text = "\n\n".join(delar)
    if nr:
        subprocess.run(["gh", "issue", "edit", nr, "--body", text])
    else:
        subprocess.run(["gh", "issue", "create", "--title", titel, "--body", text])


def main() -> None:
    gammal = json.loads(STATUS_FIL.read_text(encoding="utf-8")) if STATUS_FIL.exists() else {}
    meta = gammal.get("_meta", {})
    senast = meta.get("senast")
    if not os.environ.get("FORCE") and senast and nu() - datetime.fromisoformat(senast) < timedelta(hours=20):
        print("Länkkontrollen kördes", senast, "– hoppar över.")
    else:
        lankar = alla_lankar()
        ny: dict[str, dict] = {}
        for u, info in lankar.items():
            status, orsak = kolla(u)
            f = gammal.get(u, {})
            i_rad = f.get("fel_i_rad", 0)
            if status == "fel":
                i_rad += 1
            elif status == "ok":
                i_rad = 0
            ny[u] = {**info, "status": status, "orsak": orsak, "fel_i_rad": i_rad,
                     "trasig": i_rad >= GRANS, "kollad": nu().isoformat(timespec="minutes"),
                     "senast_ok": nu().isoformat(timespec="minutes") if status == "ok" else f.get("senast_ok")}
            print(f"{status:6} {i_rad} {u} {orsak}")
            time.sleep(1)
        ny["_meta"] = {"senast": nu().isoformat(timespec="minutes"), "antal": len(lankar),
                       "fel": sum(1 for k, v in ny.items() if k != "_meta" and v["status"] == "fel"),
                       "okanda": sum(1 for k, v in ny.items() if k != "_meta" and v["status"] == "okänd")}
        STATUS_FIL.parent.mkdir(parents=True, exist_ok=True)
        STATUS_FIL.write_text(json.dumps(ny, ensure_ascii=False, indent=1), encoding="utf-8")
        vecka = (nu() - timedelta(days=7)).isoformat(timespec="minutes")
        forst = {u: (gammal.get(u, {}).get("forst_okand") or ny[u]["kollad"]) for u in ny if u != "_meta" and ny[u]["status"] == "okänd"}
        for u, t in forst.items():
            ny[u]["forst_okand"] = t if not ny[u].get("senast_ok") else None
        arende([(u, i) for u, i in ny.items() if u != "_meta" and i["trasig"]],
               [(u, i) for u, i in ny.items() if u != "_meta" and i["status"] == "okänd"
                and not i.get("senast_ok") and (i.get("forst_okand") or "9") <= vecka])
        gammal = ny
        print("Klart:", ny["_meta"])
    # Sajten behöver bara veta vilka länkar som är trasiga.
    trasiga = {u: i["orsak"] for u, i in gammal.items() if u != "_meta" and i.get("trasig")}
    (SITE / "lankstatus.json").write_text(json.dumps({"trasiga": trasiga, "kollad": gammal.get("_meta", {}).get("senast")},
                                                    ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
