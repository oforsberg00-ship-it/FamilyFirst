"""Hämtar Maxi-Cosis egen "Car Seat Advisory Tool": vilka Maxi-Cosi-babyskydd som passar i varje bil.

Samma anrop som verktyget på maxi-cosi.co.uk gör. En fråga i taget med paus.
Maxi-Cosi anger vilka bilar ett babyskydd (med eller utan bas) passar i, men inte vilka platser.
Resultat: <ut>/maxicosi.json med "baser" (kompakt format) och "skydd" (vårt babyskydd -> baser).
"""
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

UT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "bilistor")
UT.mkdir(parents=True, exist_ok=True)
ROT = pathlib.Path(__file__).resolve().parent.parent
SAJT = "https://www.maxi-cosi.co.uk"
API = SAJT + "/c/dorel_cat/"
KALLA = SAJT + "/c/car-seat-advisory-tool"
PAUS = 0.3
HDR = {"User-Agent": "Mozilla/5.0 (passar-det bilistor; kontakt via github.com/oforsberg00-ship-it)",
       "Accept": "application/json", "X-Requested-With": "XMLHttpRequest"}
NORM_MARKE = {"Mercedes": "Mercedes-Benz", "VW": "Volkswagen", "Citroen": "Citroën", "Skoda": "Skoda", "Vauxhall": "Opel"}


def hamta(sokvag, **p):
    url = API + sokvag + "?" + urllib.parse.urlencode({"lang": "en-gb", **p})
    for i in range(3):
        try:
            time.sleep(PAUS)
            with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=40) as r:
                return json.loads(r.read().decode("utf-8") or "{}")
        except Exception as e:  # noqa: BLE001
            if i == 2:
                print("misslyckades:", url, e)
                return {}
            time.sleep(3 * (i + 1))


def varden(x):
    return {v["filter"]: v["value"] for v in x.get("values", [])}


def ar(text):
    y = re.findall(r"(?:19|20)\d\d", text)
    return (int(y[0]) if y else None), (int(y[1]) if len(y) > 1 else None)


def nyckel(n):
    n = n.lower().replace("maxi-cosi", "").replace("i-size", "").replace("&", " ")
    return re.sub(r"[^a-z0-9]+", "", n)


def main():
    # Våra Maxi-Cosi-babyskydd (från compat.json), så att Maxi-Cosis namn kan kopplas till våra.
    vara = sorted({r["s"] for r in json.loads((ROT / "site" / "compat.json").read_text(encoding="utf-8"))
                   if r["s"].startswith("Maxi-Cosi") and not r["s"].startswith("Maxi-Cosi Modeller")})
    vara_k = {nyckel(s): s for s in vara}
    marken = hamta("carseat_brand_list").get("results", [])
    print("bilmärken:", len(marken))
    if not marken:
        sys.exit("inga bilmärken")
    baser = {}
    stolar = {}
    antal = 0
    for b in marken:
        bid = varden(b).get("car_brand_id")
        mk = NORM_MARKE.get(b["label"], b["label"])
        for m in hamta("car_brand_model_list", brand_id=bid).get("results", []):
            mv = varden(m)
            modell = m["label"].split(",")[0].strip()
            for t in hamta("car_brand_model_type_list", model_id=mv.get("model_id"), doors=mv.get("doors"),
                           brand_id=bid).get("results", []):
                cid = varden(t).get("car_id")
                fran, till = ar(t["label"])
                if not cid or not fran:
                    continue
                antal += 1
                for p in hamta("car_products", brand="MC", car_id=cid, age_category=1).get("product_results", []):
                    namn = p.get("carseat_name", "").strip()
                    if not namn:
                        continue
                    delar = [x.strip() for x in namn.split("&")]
                    skydd = vara_k.get(nyckel(delar[0]))
                    if not skydd:
                        continue
                    bas = (f"Maxi-Cosi {delar[0]} + {delar[1]}" if len(delar) > 1
                           else f"Maxi-Cosi {delar[0]} (med bilens bälte)")
                    post = baser.setdefault(bas, {"marke": "Maxi-Cosi", "kalla": KALLA, "bilar": [], "skydd": skydd})
                    # Plats 0 = Maxi-Cosi anger inte vilka platser.
                    post["bilar"].append([mk, modell, fran, till, [0], 0])
                # Bilbarnstolar för småbarn (Maxi-Cosis åldersgrupp 2), med eller utan bas.
                for p in hamta("car_products", brand="MC", car_id=cid, age_category=2).get("product_results", []):
                    namn = re.sub(r"\s+", " ", p.get("carseat_name", "")).strip()
                    if not namn:
                        continue
                    delar = [x.strip() for x in namn.split("&")]
                    stol = f"Maxi-Cosi {delar[0]}" + (f" + {delar[1]}" if len(delar) > 1 else "")
                    post = stolar.setdefault(stol, {"marke": "Maxi-Cosi", "kalla": KALLA, "typ": "bilbarnstol", "bilar": []})
                    post["bilar"].append([mk, modell, fran, till, [0], 0])
        print(mk, "klart, bilar hittills", antal)
    skydd = {}
    for bas, v in baser.items():
        skydd.setdefault(v.pop("skydd"), []).append(bas)
    ut = {"hamtad": time.strftime("%Y-%m-%d"), "baser": {**baser, **stolar}, "skydd": skydd}
    (UT / "maxicosi.json").write_text(json.dumps(ut, ensure_ascii=False), encoding="utf-8")
    print(len(baser), "baser,", sum(len(v["bilar"]) for v in baser.values()), "rader,", len(skydd), "babyskydd,", len(stolar), "bilbarnstolar")


if __name__ == "__main__":
    main()
