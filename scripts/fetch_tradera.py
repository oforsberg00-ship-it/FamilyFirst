"""Hämtar aktiva annonser för barnutrustning (barnvagnar, babyskydd, bilbarnstolar, adaptrar och tillbehör)
från Traderas officiella API (v4).

Användning:
    python scripts/fetch_tradera.py

Nycklarna läses från miljövariablerna TRADERA_APP_ID och TRADERA_APP_KEY,
eller från filen .env i projektets rot. Inga externa paket behövs.

Resultatet skrivs till site/data.json och läses av sajten.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from kategorier import SEKTIONER, kategorisera
import matchning

ROOT = Path(__file__).resolve().parent.parent
BASE = os.environ.get("TRADERA_BASE", "https://api.tradera.com/v4")
# Traderas kategorier hittas på namnet, så att det fungerar även om Tradera byter id.
# Vill du styra exakt vilka kategorier som hämtas: sätt TRADERA_CATEGORY_IDS="123,456" som hemlighet.
KATEGORINAMN = re.compile(r"barnvagn|bilbarnstol|babyskydd|bilstolar", re.I)
ITEMS_PER_PAGE = 240            # max enligt Traderas dokumentation
MAX_PAGES = 15                  # per kategori; säkerhetsgräns, långt under 10 000 anrop/dygn
PAUSE_SEK = 1.0                 # var snäll mot API:et


def load_env() -> None:
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"'))


def request(method: str, path: str, body: dict | None = None):
    headers = {
        "X-App-Id": os.environ["TRADERA_APP_ID"],
        "X-App-Key": os.environ["TRADERA_APP_KEY"],
        "Accept": "application/json",
    }
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            if e.code == 429 and attempt < 2:      # för många anrop: vänta och försök igen
                time.sleep(30)
                continue
            sys.exit(f"Tradera svarade {e.code} på {path}: {e.read()[:300]!r}")
    return None


def flatten(category: dict, path: list[str], out: dict) -> None:
    name = category.get("name") or ""
    full = path + [name]
    out[category["id"]] = full
    for child in category.get("childCategories") or []:
        flatten(child, full, out)


def category_tree():
    tree = request("GET", "/categories")
    return tree if isinstance(tree, list) else tree.get("categories") or tree.get("childCategories") or []


def category_names(roots: list[dict]) -> dict[int, list[str]]:
    """Returnerar {kategori-id: ["Barn & Baby", "Barnvagnar", "Tillbehör"]} för hela trädet."""
    out: dict[int, list[str]] = {}
    for n in roots:
        flatten(n, [], out)
    return out


def barnkategorier(cats: dict[int, list[str]]) -> list[int]:
    """De översta kategorierna vars namn handlar om barnvagnar, babyskydd eller bilbarnstolar."""
    egna = os.environ.get("TRADERA_CATEGORY_IDS")
    if egna:
        return [int(x) for x in egna.split(",") if x.strip()]
    hits = {cid for cid, path in cats.items() if KATEGORINAMN.search(path[-1] if path else "")}
    # Hoppa över underkategorier till en kategori som redan är med, annars hämtas samma annons två gånger.
    top = [cid for cid in hits if not any(KATEGORINAMN.search(x) for x in cats[cid][:-1])]
    return sorted(top)


def best_image(item: dict) -> str | None:
    links = item.get("imageLinks") or []
    for link in links:
        if isinstance(link, dict) and link.get("url"):
            return link["url"]
    return item.get("thumbnailLink")


def condition(item: dict) -> str | None:
    for attr in ((item.get("attributeValues") or {}).get("termAttributeValues") or []):
        if attr.get("name") == "condition" and attr.get("values"):
            return attr["values"][0]
    return None


def to_listing(item: dict, cats: dict[int, list[str]]) -> dict:
    title = (item.get("shortDescription") or "").strip()
    path = cats.get(item.get("categoryId"), [])
    price = item.get("buyItNowPrice") or item.get("maxBid") or item.get("nextBid")
    sektion, under = kategorisera(" / ".join(path), title)
    return {
        "id": item.get("id"),
        "title": title,
        "section": sektion,
        "sub": under,
        "price": price,
        "buyNow": item.get("buyItNowPrice"),
        "bids": item.get("bidCount") or 0,
        "endDate": item.get("endDate"),
        "image": best_image(item),
        "url": (item.get("itemUrl") or "").replace("http://", "https://", 1),
        "condition": condition(item),
        "vagn": matchning.vagn(title),
        "skydd": matchning.skydd(title),
        "adapterFor": matchning.adapter_for_marke(title) if sektion == "adaptrar" else None,
        "source": "Tradera",
        "kind": "begagnat",
        "start": item.get("startDate"),
        "ort": ort(item),
    }


def ort(item: dict) -> str | None:
    """Säljarens ort om API:et anger den (för statistik per region; inga säljarnamn sparas)."""
    for k in ("sellerCity", "city", "itemCity", "location", "itemLocation", "sellerLocation"):
        v = item.get(k)
        if isinstance(v, dict):
            v = v.get("city") or v.get("name")
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def fetch_category(category_id: int, cats: dict[int, list[str]]) -> list[dict]:
    listings, page = [], 1
    while page <= MAX_PAGES:
        result = request("POST", "/search/advanced", {
            "categoryId": category_id,
            "pageNumber": page,
            "itemsPerPage": ITEMS_PER_PAGE,
            "onlyItemsWithThumbnail": True,
        })
        items = (result or {}).get("items") or []
        if items and page == 1 and not getattr(fetch_category, "_visat", False):
            fetch_category._visat = True
            print("  Fält i Traderas svar:", ", ".join(sorted(items[0].keys())))
        listings += [to_listing(i, cats) for i in items if not i.get("isEnded")]
        total_pages = (result or {}).get("totalNumberOfPages") or 1
        print(f"  sida {page}/{total_pages}: {len(items)} annonser")
        if page >= total_pages or not items:
            break
        page += 1
        time.sleep(PAUSE_SEK)
    return listings


def main() -> None:
    load_env()
    if not os.environ.get("TRADERA_APP_ID") or not os.environ.get("TRADERA_APP_KEY"):
        sys.exit("Saknar TRADERA_APP_ID och TRADERA_APP_KEY. Se README.md.")
    cats = category_names(category_tree())
    ids = barnkategorier(cats)
    if not ids:
        sys.exit("Hittade inga barnkategorier hos Tradera. Sätt TRADERA_CATEGORY_IDS, se README.md.")
    seen, listings = set(), []
    for cid in ids:
        print(f"Kategori {cid}: {' / '.join(cats.get(cid, ['?']))}")
        for l in fetch_category(cid, cats):
            if l["id"] not in seen:
                seen.add(l["id"])
                listings.append(l)
    out = {
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "count": len(listings),
        "sections": [{"id": i, "name": n} for i, n in SEKTIONER],
        "listings": listings,
    }
    (ROOT / "site" / "data.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"Klart: {len(listings)} annonser sparade i site/data.json")


if __name__ == "__main__":
    main()
