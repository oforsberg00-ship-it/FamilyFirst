"""Hämtar produktflöden från butikers affiliateprogram (Awin, Partner-ads, Adtraction m.fl.)
och lägger till barnutrustningen (vagnar, babyskydd, adaptrar, tillbehör) i site/data.json.

Flödena anges i miljövariabeln FEEDS (en GitHub-hemlighet) som JSON, till exempel:

    [
      {"name": "Blue Tomato", "url": "https://productdata.awin.com/...", "format": "awin"},
      {"name": "AktivVinter", "url": "https://www.partner-ads.com/se/feed_udlaes.php?...", "format": "partnerads"}
    ]

format: "awin" (CSV), "partnerads" (XML), "google" (Google Shopping-XML, används bl.a. av Adtraction).
Flödets länkar innehåller redan din affiliatekod, så provisionen spåras automatiskt.

Körs efter fetch_tradera.py. Saknas FEEDS görs ingenting.
"""
import csv
import gzip
import io
import json
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

from kategorier import SEKTIONER, kategorisera
import matchning

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data.json"
MAX_PER_BUTIK = 3000

# Bara produkter som matchar något av detta (i kategori eller namn) tas med.
RELEVANT = re.compile(
    r"barnvagn|duovagn|sittvagn|syskonvagn|sulky|babyskydd|bilbarnstol|bilstol|isofix|adapter|"
    r"åkpåse|regnskydd|myggnät|liggdel|sittdel|stroller|car ?seat|pram", re.I)
UTESLUT = re.compile(r"docka|dockvagn|leksak|cykel|hund|husdjur", re.I)

# Vilken av Skidsöks huvudkategorier en butiksprodukt hör till, utifrån butikens kategori + namn.
BUTIKSKATEGORI = [
    ("adaptrar", r"adapter|adaptrar"),
    ("babyskydd", r"babyskydd|bilbarnstol|bilstol|isofix|car ?seat"),
    ("tillbehor", r"åkpåse|regnskydd|myggnät|väska|parasoll|mugghållare|ståbräda"),
    ("vagnar", r"barnvagn|duovagn|sittvagn|syskonvagn|sulky|stroller|pram|chassi"),
]


def hamta(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "PassarDet/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    elif data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            data = z.read(z.namelist()[0])
    return data


def tal(v) -> float | None:
    if v in (None, ""):
        return None
    s = re.sub(r"[^\d,.\-]", "", str(v)).replace(",", ".")
    if s.count(".") > 1:
        s = s.replace(".", "", s.count(".") - 1)
    try:
        return round(float(s))
    except ValueError:
        return None


def las_awin(data: bytes):
    text = data.decode("utf-8-sig", errors="replace")
    dialect = csv.Sniffer().sniff(text[:5000], delimiters=",;|\t")
    for r in csv.DictReader(io.StringIO(text), dialect=dialect):
        yield {
            "title": r.get("product_name"),
            "category": " ".join(filter(None, [r.get("merchant_category"), r.get("category_name")])),
            "brand": r.get("brand_name"),
            "price": tal(r.get("search_price") or r.get("store_price")),
            "oldPrice": tal(r.get("rrp_price") or r.get("product_price_old")),
            "image": r.get("merchant_image_url") or r.get("aw_image_url"),
            "url": r.get("aw_deep_link"),
            "id": r.get("aw_product_id") or r.get("merchant_product_id"),
            "inStock": (r.get("in_stock") or "1") not in ("0", "false", "no"),
        }


def _txt(el, *namn):
    for n in namn:
        hit = el.find(n)
        if hit is not None and (hit.text or "").strip():
            return hit.text.strip()
    return None


def las_partnerads(data: bytes):
    root = ET.fromstring(data)
    for p in root.iter("produkt"):
        yield {
            "title": _txt(p, "produktnavn"),
            "category": _txt(p, "kategorinavn"),
            "brand": _txt(p, "brand"),
            "price": tal(_txt(p, "nypris")),
            "oldPrice": tal(_txt(p, "glpris")),
            "image": _txt(p, "billedurl"),
            "url": _txt(p, "vareurl"),
            "id": _txt(p, "produktid"),
            "inStock": (_txt(p, "lagerantal") or "1") not in ("0",),
        }


def las_google(data: bytes):
    root = ET.fromstring(data)
    ns = {"g": "http://base.google.com/ns/1.0"}
    for it in root.iter("item"):
        g = lambda n: (it.findtext(f"g:{n}", namespaces=ns) or "").strip() or None
        yield {
            "title": it.findtext("title") or g("title"),
            "category": " ".join(filter(None, [g("product_type"), g("google_product_category")])),
            "brand": g("brand"),
            "price": tal(g("sale_price") or g("price")),
            "oldPrice": tal(g("price")) if g("sale_price") else None,
            "image": g("image_link"),
            "url": it.findtext("link") or g("link"),
            "id": g("id"),
            "inStock": (g("availability") or "in stock") != "out of stock",
        }


LASARE = {"awin": las_awin, "partnerads": las_partnerads, "google": las_google}


def sektion_for(text: str) -> str:
    for sektion, regex in BUTIKSKATEGORI:
        if re.search(regex, text, re.I):
            return sektion
    return "ovrigt"


def till_annons(p: dict, butik: str) -> dict | None:
    titel = (p.get("title") or "").strip()
    text = f"{p.get('category') or ''} {titel}"
    if not titel or not p.get("url") or not p.get("price") or not p.get("inStock"):
        return None
    if not RELEVANT.search(text) or UTESLUT.search(text):
        return None
    if p.get("brand") and p["brand"].lower() not in titel.lower():
        titel = f"{p['brand']} {titel}"
    grupp = {"babyskydd": "Bilbarnstolar", "vagnar": "Barnvagnar"}.get(sektion_for(text), "")
    sektion, under = kategorisera(grupp, titel)
    old = p.get("oldPrice")
    return {
        "id": f"{butik}-{p.get('id')}",
        "title": titel,
        "section": sektion,
        "sub": under,
        "price": p["price"],
        "oldPrice": old if old and old > p["price"] else None,
        "buyNow": p["price"],
        "bids": 0,
        "endDate": None,
        "image": p.get("image"),
        "url": p["url"],
        "vagn": matchning.vagn(titel),
        "skydd": matchning.skydd(titel),
        "stol": matchning.stol(titel) if sektion != "vagnar" else None,
        "adapterFor": matchning.adapter_for_marke(titel) if sektion == "adaptrar" else None,
        "condition": "Nytt",
        "kind": "ny",
        "source": butik,
    }


def main() -> None:
    feeds = json.loads(os.environ.get("FEEDS") or "[]")
    if not feeds:
        print("Inga produktflöden angivna (FEEDS saknas) – hoppar över.")
        return
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"listings": []}
    data.setdefault("updated", __import__("datetime").datetime.now(__import__("datetime").timezone.utc).isoformat())
    if not data.get("sections"):
        data["sections"] = [{"id": i, "name": n} for i, n in SEKTIONER]
    for l in data["listings"]:
        l.setdefault("kind", "begagnat")
    for feed in feeds:
        namn, fmt = feed["name"], feed.get("format", "awin")
        try:
            rader = LASARE[fmt](hamta(feed["url"]))
            nya = [a for a in (till_annons(p, namn) for p in rader) if a][:MAX_PER_BUTIK]
        except Exception as e:                      # ett trasigt flöde ska inte stoppa resten
            print(f"{namn}: kunde inte läsas ({e})", file=sys.stderr)
            continue
        data["listings"] += nya
        print(f"{namn}: {len(nya)} produkter")
    data["count"] = len(data["listings"])
    DATA.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
