"""Lägger in nyhämtade bilistor i site/bilar.json. En bas som blev tom i den nya hämtningen
(t.ex. om tillverkarens sajt inte svarade) behåller sina tidigare rader."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bilformat import packa, packa_upp  # noqa: E402

ny = packa_upp(json.load(open(sys.argv[1], encoding="utf-8")))
try:
    gammal = packa_upp(json.load(open(sys.argv[2], encoding="utf-8")))
except Exception:  # noqa: BLE001
    gammal = {"baser": {}}
for bas, v in gammal.get("baser", {}).items():
    if v.get("bilar") and not (ny["baser"].get(bas) or {}).get("bilar"):
        ny["baser"][bas] = v
        print("behåller tidigare rader för", bas)
for k, v in gammal.get("skydd", {}).items():
    ny.setdefault("skydd", {}).setdefault(k, v)
json.dump(packa(ny), open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print({b: len(v["bilar"]) for b, v in ny["baser"].items()})
