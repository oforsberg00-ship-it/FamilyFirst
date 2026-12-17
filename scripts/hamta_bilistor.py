"""Hämtar tillverkarnas officiella bilistor (vilka bilar en bas är godkänd i) och gör om dem till data.

Körs i GitHub Actions (som når tillverkarnas servrar). Resultatet sparas på grenen "bilistor":
  rå/<id>.txt   texten ur PDF:en, för kontroll
  bilar.json    tolkad data: bas -> lista med bilar, årsmodeller och godkända platser

Bara tillverkarnas egna filer används. En lista läggs till i LISTOR nedan med sin källa.
"""
import json
import pathlib
import re
import sys
import urllib.request
from datetime import date

import pdfplumber

UT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "bilistor")
(UT / "ra").mkdir(parents=True, exist_ok=True)

# Varje lista: id, namn på basen, tillverkare, källa (tillverkarens egen fil) och format.
LISTOR = [
    {"id": "joie-i-base-encore", "bas": "Joie i-Base Encore", "marke": "Joie", "format": "joie",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Base-Encore/Joie-carseat-i-base-encore-fitting-list.pdf"},
    {"id": "joie-i-base-2", "bas": "Joie i-Base 2", "marke": "Joie", "format": "joie",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Base-2/Joie-carseat-i-base-2-fitting-list.pdf"},
    {"id": "joie-i-base-lx-2", "bas": "Joie i-Base LX 2", "marke": "Joie", "format": "joie",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Base-lx-2/Joie-carseat-i-base-lx-2-fitting-list.pdf"},
    {"id": "joie-i-base-advance", "bas": "Joie i-Base Advance", "marke": "Joie", "format": "joie",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Base-Advance/Joie-carseat-i-base-advance-fittig-list.pdf"},
]

# Kända bilmärken, för att dela "Volkswagen Golf VII" i märke och modell. Längsta först.
MARKEN = sorted("""Abarth|Aiways|Alfa Romeo|Alpine|Aston Martin|Audi|Bentley|BMW|BYD|Cadillac|Chevrolet|Chrysler|Citroën|Citroen|Cupra|Dacia|Daewoo|Daihatsu|Dodge|DS|DS Automobiles|Ferrari|Fiat|Fisker|Ford|Genesis|Honda|Hongqi|Hyundai|Infiniti|Isuzu|Jaguar|Jeep|Kia|Lada|Lamborghini|Lancia|Land Rover|Range Rover|Lexus|Lotus|Lucid|Lynk & Co|Maserati|Maxus|Mazda|Mercedes-Benz|Mercedes|MG|Mini|MINI|Mitsubishi|NIO|Nissan|Opel|Vauxhall|Peugeot|Polestar|Porsche|Renault|Rover|Saab|Seat|SEAT|Skoda|Škoda|Smart|smart|SsangYong|KGM|Subaru|Suzuki|Tesla|Toyota|VW|Volkswagen|Volvo|Xpeng|Zeekr|Leapmotor|Omoda|Jaecoo|Ora|GWM|Voyah|Lucid""".split("|"), key=len, reverse=True)
NORM_MARKE = {"VW": "Volkswagen", "Citroen": "Citroën", "Mercedes": "Mercedes-Benz", "MINI": "Mini", "SEAT": "Seat",
              "Škoda": "Skoda", "smart": "Smart", "DS Automobiles": "DS", "Vauxhall": "Opel"}

AR = r"(?:19|20)\d\d"
# "Volvo XC60 (2017 - 2022)" eller "(2017 -)" eller "(2017 - present)"
RAD_JOIE = re.compile(rf"^(?P<bil>.+?)\s*\(\s*(?P<fran>{AR})\s*[-–]\s*(?P<till>{AR})?[^)]*\)\s*(?P<symb>.*)$")
SYMB = re.compile(r"[•●xX✕✗\-–!]")


def dela(bil: str):
    for m in MARKEN:
        if bil.lower().startswith(m.lower() + " ") or bil.lower() == m.lower():
            return NORM_MARKE.get(m, m), bil[len(m):].strip()
    return None, bil


def tolka_joie(text: str):
    rader, okanda = [], []
    for rad in text.splitlines():
        rad = rad.strip()
        m = RAD_JOIE.match(rad)
        if not m:
            continue
        marke, modell = dela(m["bil"].strip())
        symboler = SYMB.findall(m["symb"])
        platser = [i + 1 for i, s in enumerate(symboler) if s in "•●"]
        post = {"marke": marke, "modell": modell, "fran": int(m["fran"]),
                "till": int(m["till"]) if m["till"] else None, "platser": platser, "rad": rad[:140]}
        (rader if marke else okanda).append(post)
    return rader, okanda


def main():
    resultat = {"om": "Officiella bilistor från tillverkarna. Plats 1 = framsätet bredvid föraren, 2 = bak vänster, "
                      "3 = bak mitten, 4 = bak höger (enligt tillverkarens bild i listan).",
                "hamtad": date.today().isoformat(), "baser": {}}
    for L in LISTOR:
        fil = UT / "ra" / f"{L['id']}.pdf"
        req = urllib.request.Request(L["url"], headers={"User-Agent": "Mozilla/5.0 (passar-det bilistor)"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                fil.write_bytes(r.read())
        except Exception as e:  # noqa: BLE001
            print("KUNDE INTE HÄMTA", L["id"], e)
            continue
        with pdfplumber.open(fil) as pdf:
            text = "\n".join((p.extract_text() or "") for p in pdf.pages)
        (UT / "ra" / f"{L['id']}.txt").write_text(text, encoding="utf-8")
        fil.unlink()
        rader, okanda = tolka_joie(text) if L["format"] == "joie" else ([], [])
        resultat["baser"][L["bas"]] = {"marke": L["marke"], "kalla": L["url"], "bilar": rader}
        print(f"{L['id']}: {len(rader)} bilar, {len(okanda)} rader utan känt märke")
        for o in okanda[:15]:
            print("   okänt märke:", o["rad"])
    (UT / "bilar.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
