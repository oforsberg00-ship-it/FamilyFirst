"""Lägsta pris för nya produkter, från butikernas egna produktflöden (fetch_feeds.py).

Läser site/data.json och skriver site/priser.json:
    {"uppdaterad": "...", "vagn": {namn: [pris, butik, url, antal_butiker, bild]}, "skydd": {...}, "stol": {...}}

Bara varor som butiken själv anger finns i lager tas med. Begagnat från Tradera räknas inte.
Saknas produktflöden blir filen tom, och sajten visar då inga priser.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "site" / "data.json"
UT = ROOT / "site" / "priser.json"


def main() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8")) if DATA.exists() else {"listings": []}
    ut = {"uppdaterad": datetime.now(timezone.utc).isoformat(timespec="minutes"), "vagn": {}, "skydd": {}, "stol": {}}
    butiker = {}
    for a in data.get("listings", []):
        if a.get("kind") != "ny" or not a.get("price") or not a.get("url"):
            continue
        for typ in ("vagn", "skydd", "stol"):
            namn = a.get(typ)
            if not namn:
                continue
            # En vagn ska inte prissättas av ett tillbehör till vagnen.
            if typ == "vagn" and a.get("section") != "vagnar":
                continue
            if typ == "skydd" and a.get("section") not in (None, "babyskydd", "bilbarnstolar"):
                continue
            butiker.setdefault((typ, namn), set()).add(a.get("source"))
            nu = ut[typ].get(namn)
            if not nu or a["price"] < nu[0]:
                ut[typ][namn] = [round(a["price"]), a.get("source") or "", a["url"], 0, a.get("image") or ""]
    for (typ, namn), b in butiker.items():
        ut[typ][namn][3] = len(b)
    UT.write_text(json.dumps(ut, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print("Priser:", {k: len(v) for k, v in ut.items() if isinstance(v, dict)})


if __name__ == "__main__":
    main()
