"""Lägger in nyhämtade bilistor.

Skriver två filer:
  data/bilar_alla.json  allt (babyskydd och bilbarnstolar), som bilsidorna byggs från
  site/bilar.json       bara babyskydd, som guiden laddar i webbläsaren (hålls liten för mobilen)
En bas som blev tom i den nya hämtningen (t.ex. om tillverkarens sajt inte svarade) behåller sina tidigare rader.
"""
import json
import pathlib
import sys

ROT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROT / "scripts"))
from bilformat import packa, packa_upp, rensa  # noqa: E402

ALLA = ROT / "data" / "bilar_alla.json"
ny = packa_upp(json.load(open(sys.argv[1], encoding="utf-8")))
gammal = {"baser": {}}
for kalla in (ALLA, pathlib.Path(sys.argv[2])):
    try:
        g = packa_upp(json.load(open(kalla, encoding="utf-8")))
        for b, v in g.get("baser", {}).items():
            gammal["baser"].setdefault(b, v)
        for k, v in g.get("skydd", {}).items():
            gammal.setdefault("skydd", {}).setdefault(k, v)
    except Exception:  # noqa: BLE001
        pass
for bas, v in gammal.get("baser", {}).items():
    if v.get("bilar") and not (ny["baser"].get(bas) or {}).get("bilar"):
        ny["baser"][bas] = v
        print("behåller tidigare rader för", bas)
# En bas som behölls ovan måste också behålla kopplingen till sitt babyskydd.
for k, v in gammal.get("skydd", {}).items():
    nu = ny.setdefault("skydd", {}).setdefault(k, [])
    nu += [b for b in v if b not in nu and b in ny["baser"]]
# Cybex databas innehåller två testmärken med alla modeller från andra märken. De är inga riktiga bilar.
OGILTIGA_MARKEN = {"Gerrys Car", "Sm"}
for v in ny["baser"].values():
    if v.get("bilar"):
        v["bilar"] = [r for r in v["bilar"] if r[0] not in OGILTIGA_MARKEN]
rensa(ny)
ALLA.parent.mkdir(exist_ok=True)
json.dump(packa(ny), open(ALLA, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
guide = dict(ny, baser={b: v for b, v in ny["baser"].items() if v.get("typ") != "bilbarnstol"})
json.dump(packa(guide), open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print({b: len(v["bilar"]) for b, v in ny["baser"].items()})
