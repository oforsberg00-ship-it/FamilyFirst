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
    {"id": "joie-i-spin-360", "bas": "Joie i-Spin 360", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-360/Joie-carseat-i-spin-360-fitting-list.pdf"},
    {"id": "joie-spin-360-gti", "bas": "Joie spin 360 GTi", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/Spin-360-GTi/Joie-carseat-spin-360-gti-fitting-list.pdf"},
    {"id": "joie-i-spin-multiway", "bas": "Joie i-Spin Multiway", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-Multiway/Joie-carseat-i-spin-multiway-fitting-list.pdf"},
    {"id": "joie-i-pivot-360", "bas": "Joie i-Pivot 360", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Pivot-360/Joie-carseat-i-pivot-360-fitting-list.pdf"},
    {"id": "joie-i-soren", "bas": "Joie i-Soren", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL//i-Soren/Joie-carseat-i-soren-fitting-list.pdf"},
    {"id": "joie-i-soren-2", "bas": "Joie i-Soren 2", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Soren-2/Joie-carseat-i-soren-2-fitting-list.pdf"},
    {"id": "joie-i-spin-360-max", "bas": "Joie i-Spin 360 Max", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-360-Max/Joie-carseat-i-spin-360-Max-fitting-list.pdf"},
    {"id": "joie-i-spin-360-compact", "bas": "Joie i-Spin 360 Compact", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-360-Compact/Joie-carseat-i-spin-360-Compact-fitting-list.pdf"},
    {"id": "joie-i-harbour-pro", "bas": "Joie i-Harbour Pro", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Harbour-Pro/Joie-signature-i-harbour-pro-fitting-list.pdf"},
    {"id": "joie-i-spin-xl", "bas": "Joie i-Spin XL", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-XL/Joie-signature-i-spin-xl-fitting-list.pdf"},
    {"id": "joie-i-spin-safe", "bas": "Joie i-Spin Safe", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Spin-Safe/Joie-carseat-i-spin-safe-fitting-list.pdf"},
    {"id": "joie-i-harbour", "bas": "Joie i-Harbour", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Harbour/Joie-signature-i-harbour-fitting-list.pdf"},
    {"id": "joie-i-plenti", "bas": "Joie i-Plenti", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Plenti/Joie-signature-i-plenti-fitting-list.pdf"},
    {"id": "joie-i-irvana", "bas": "Joie i-Irvana", "marke": "Joie", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.joiebaby.com/Instruction_Manual/GL/i-Irvana/Joie-carseat-i-irvana-fitting-list.pdf"},
    # BeSafe byter filnamn när listan uppdateras. "sida" är produktsidan där aktuell fil står; URL:en slås upp vid hämtning.
    {"id": "besafe-stretch", "bas": "BeSafe Stretch² och Stretch B", "marke": "BeSafe", "format": "besafe", "typ": "bilbarnstol",
     "sida": "/en/car-seats/toddler-seats/besafe-stretch-2/", "monster": "stretch-b-car-list",
     "url": "https://www.besafe.com/499020/globalassets/inriverimages/commerce-besafe/besafe-stretch-b-car-list_2026-05-04-manual-603.pdf"},
    {"id": "besafe-beyond", "bas": "BeSafe Beyond² med Beyond Base", "marke": "BeSafe", "format": "besafe", "typ": "bilbarnstol",
     "sida": "/en/car-seats/isofix-bases/besafe-beyond-base/", "monster": "beyond-car-list",
     "url": "https://www.besafe.com/499023/globalassets/inriverimages/commerce-besafe/besafe-beyond-car-list_2026-05-04-manual-603.pdf"},
    {"id": "besafe-izi-twist-turn", "bas": "BeSafe iZi Twist B och iZi Turn B i-Size", "marke": "BeSafe", "format": "besafe", "typ": "bilbarnstol",
     "sida": "/en/car-seats/toddler-seats/besafe-izi-twist-i-size/", "monster": "izi-twist-b---turn-b-i-size-car-list",
     "url": "https://www.besafe.com/49901a/globalassets/inriverimages/commerce-besafe/besafe--izi-twist-b---turn-b-i-size-car-list_2026-05-01-manual-603.pdf"},
    # Klippan (klippan.fi). CarGO-listan är bara bilder (ingen text) och tolkas inte än.
    {"id": "klippan-opti129", "bas": "Klippan Opti129", "marke": "Klippan", "format": "klippan", "typ": "bilbarnstol",
     "url": "https://www.klippan.fi/files/Userinstructions/U11040_P05_Klippan%20Opti129%20Vehiclelist.pdf"},
    {"id": "klippan-cargo", "bas": "Klippan CarGO", "marke": "Klippan", "format": "inspektera", "typ": "bilbarnstol",
     "url": "https://klippan.mycashflow.fi/files/documents/PROOF_U11147-P02_240429_FIX-A6.pdf"},
    {"id": "klippan-kiss2plus", "bas": "Klippan KISS 2 Plus", "marke": "Klippan", "format": "klippan", "typ": "bilbarnstol",
     "spalter": [["ISOFIX", 100, 190], ["trepunktsbälte", 190, 300]],
     "url": "https://klippan.mycashflow.fi/files/documents/U10845-P02%20Vehicle%20list%20KISS2%20Plus.pdf"},
    # Nuna (nunababy.com / dl.nunababy.eu), samma upplägg som Joies listor
    {"id": "nuna-pipa-next", "bas": "Nuna Base next (PIPA next)", "marke": "Nuna", "format": "joie",
     "url": "https://nunababy.com/media/catalog/product/N/u/Nuna_PIPAnext_Fitting_List_FL_000034A_3222.pdf"},
    {"id": "nuna-arra-next", "bas": "Nuna Base next (ARRA next)", "marke": "Nuna", "format": "joie",
     "url": "https://nunababy.com/media/catalog/product/N/u/Nuna_ARRAnext_fitting_list_GL_de84.pdf"},
    {"id": "nuna-cari-next", "bas": "Nuna CARI next", "marke": "Nuna", "format": "joie", "typ": "bilbarnstol",
     "url": "https://dl.nunababy.eu/Instruction_Manual/GL/CARI-next/Nuna_CARInext_FitGuide_GL.pdf"},
    {"id": "besafe-izi-modular-i-size-base", "bas": "BeSafe iZi Modular i-Size base", "marke": "BeSafe", "format": "besafe",
     "url": "https://www.besafe.com/globalassets/inriverimages/commerce-besafe/besafe-izi-modular-i-size-base-car-list_2026-05-01-manual-603.pdf"},
]

# Kända bilmärken, för att dela "Volkswagen Golf VII" i märke och modell. Längsta först.
MARKEN = sorted("""Abarth|Aiways|Alfa Romeo|Alpine|Aston Martin|Audi|Bentley|BMW|BYD|Cadillac|Chevrolet|Chrysler|Citroën|Citroen|Cupra|Dacia|Daewoo|Daihatsu|Dodge|DS|DS Automobiles|Ferrari|Fiat|Fisker|Ford|Genesis|Honda|Hongqi|Hyundai|Infiniti|Isuzu|Jaguar|Jeep|Kia|Lada|Lamborghini|Lancia|Land Rover|Range Rover|Lexus|Lotus|Lucid|Lynk & Co|Maserati|Maxus|Mazda|Mercedes-Benz|Mercedes|MG|Mini|MINI|Mitsubishi|NIO|Nissan|Opel|Vauxhall|Peugeot|Polestar|Porsche|Renault|Rover|Saab|Seat|SEAT|Skoda|Škoda|Smart|smart|SsangYong|KGM|Subaru|Suzuki|Tesla|Toyota|VW|Volkswagen|Volvo|Xpeng|Zeekr|Leapmotor|Omoda|Jaecoo|Ora|GWM|Voyah|Lucid""".split("|"), key=len, reverse=True)
NORM_MARKE = {"VW": "Volkswagen", "Citroen": "Citroën", "Mercedes": "Mercedes-Benz", "MINI": "Mini", "SEAT": "Seat",
              "Škoda": "Skoda", "smart": "Smart", "DS Automobiles": "DS", "Vauxhall": "Opel",
              "Opel/Vauxhall": "Opel", "Landrover": "Land Rover", "CHERY": "Chery", "ZEEKR": "Zeekr",
              "Saic Maxus": "Maxus"}

AR = r"(?:19|20)\d\d"
# En rad i Joies lista: "SB! C4 Picasso (2014>) • ! X ! XXX" eller "Golf VII (2012 - 2020) • • X • - - -"
RAD_JOIE = re.compile(r"^(?P<sb>SB!\s*)?(?P<modell>.+?)\s*\((?P<ar>[^()]*(?:19|20)\d\d[^()]*)\)+\s*(?P<symb>[•●xX✕!\-–\sSB]+)$")
AVSNITT = {"belt fit": "balte", "isofix fit": "isofix"}
MARKE_LC = {m.lower(): m for m in MARKEN}


def ar(text: str):
    y = re.findall(AR, text)
    if not y:
        return None, None
    fran = int(y[0])
    till = int(y[1]) if len(y) > 1 else None
    return fran, till


def tolka_joie_rader(rader_text, marke=None, satt="isofix"):
    rader, okanda = [], []
    for rad in rader_text:
        rad = rad.strip()
        if not rad:
            continue
        if rad.lower() in MARKE_LC:
            m = MARKE_LC[rad.lower()]
            marke = NORM_MARKE.get(m, m)
            continue
        m = RAD_JOIE.match(rad)
        if not m:
            if re.search(r"\(\s*" + AR, rad):
                okanda.append(rad)
            continue
        fran, till = ar(m["ar"])
        if fran is None:
            okanda.append(rad)
            continue
        symb = [c for c in m["symb"].replace("SB", "") if c not in " \t"]
        if len(symb) < 4:
            okanda.append(rad)
            continue
        platser = [i + 1 for i, c in enumerate(symb[:7]) if c in "•●"]
        modell = m["modell"].strip()
        if not marke:
            okanda.append(rad)
            continue
        rader.append({"marke": marke, "modell": modell, "fran": fran, "till": till, "platser": platser,
                      "golvfack": bool(m["sb"]) or "!" in symb, "satt": satt})
    return rader, okanda, marke


def tolka_joie_pdf(pdf):
    """Varje sida har två spalter. Läs vänster spalt, sedan höger, och följ märkesrubrikerna."""
    alla, okanda, marke, satt = [], [], None, "isofix"
    for sida in pdf.pages:
        hela = (sida.extract_text() or "").lower()
        for rubrik, s in AVSNITT.items():
            if rubrik in hela:
                satt = s
        w = sida.width
        for x0, x1 in ((0, w / 2), (w / 2, w)):
            text = sida.crop((x0, 0, x1, sida.height)).extract_text() or ""
            r, o, marke = tolka_joie_rader(text.splitlines(), marke, satt)
            alla += r
            okanda += o
    return alla, okanda


def tolka_besafe_pdf(pdf):
    """BeSafe: tabell med märke (bara på första raden), modell, första produktionsår och godkända platser.
    Platser med * kan ha förvaringsfack i golvet. Ett slutår finns inte, så en modells rad gäller fram
    till året då nästa rad för samma modell börjar."""
    rader, okanda, marke = [], [], None
    for sida in pdf.pages:
        for tab in sida.extract_tables():
            for r in tab:
                if not r or len(r) < 4 or (r[0] or "").startswith("Car manufacturer"):
                    continue
                m, modell, ar_, pl = [(x or "").replace("\n", " ").strip() for x in r[:4]]
                if m:
                    marke = NORM_MARKE.get(m, m)
                if not (marke and modell and re.fullmatch(AR, ar_)):
                    if any(r):
                        okanda.append(" | ".join(x or "" for x in r))
                    continue
                platser = sorted({int(x) for x in re.findall(r"\d", pl)})
                modell = re.sub(r"^([A-Z]{1,3}) (\d{2,3})\b", r"\1\2", modell)  # "XC 60" -> "XC60"
                rader.append({"marke": marke, "modell": modell, "fran": int(ar_), "till": None, "platser": platser,
                              "golvfack": "*" in pl, "satt": "isofix"})
    grupper = {}
    for b in rader:
        grupper.setdefault((b["marke"], b["modell"].lower()), []).append(b)
    for g in grupper.values():
        g.sort(key=lambda b: b["fran"])
        for a, b in zip(g, g[1:]):
            a["till"] = b["fran"]
    return rader, okanda


def besafe_aktuell(L):
    """Slår upp aktuell billista på BeSafes produktsida (samma JSON som sidan själv laddar)."""
    url = "https://www.besafe.com" + L["sida"] + "?json=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (passar-det bilistor)", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            t = r.read().decode("utf-8", "replace")
        hit = re.findall(r"/[0-9a-f]{6}/globalassets/[^\"\\]*" + re.escape(L["monster"]) + r"[^\"\\]*\.pdf", t)
        if hit:
            print("BeSafe aktuell fil:", hit[0])
            return "https://www.besafe.com" + hit[0]
    except Exception as e:  # noqa: BLE001
        print("kunde inte slå upp BeSafe-sidan", L["sida"], e)
    return None


# Klippans bild: 1 = fram, 4 = bak vänster, 3 = bak mitten, 2 = bak höger, 6/5 = tredje raden vänster/höger.
KLIPPAN_PLATS = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5, 6: 7}


def tolka_klippan_pdf(pdf, spalter=None):
    """Klippans listor: märkesrubrik på egen rad, sedan 'modell 1, 2, 4'. Inga årsmodeller anges.
    spalter: lista av (namn, x_fran, x_till) för sifferkolumner, t.ex. ISOFIX och trepunktsbälte."""
    rader, okanda = [], []
    for pg in pdf.pages:
        ws = pg.extract_words()
        halv = pg.width / 2
        # Tvåspaltiga sidor (Opti129): märke/modell börjar i båda halvorna.
        tva = not spalter and any(w["x0"] > halv * 1.0 and w["text"].lower() in MARKE_LC for w in ws)
        for sida in ((0, halv), (halv, pg.width)) if tva else ((0, pg.width),):
            linjer = {}
            for w in ws:
                if sida[0] <= w["x0"] < sida[1]:
                    linjer.setdefault(round(w["top"] / 3), []).append(w)
            marke = None
            for k in sorted(linjer):
                lw = sorted(linjer[k], key=lambda w: w["x0"])
                ord_ = [w for w in lw if not re.fullmatch(r",?[1-7]?,?", w["text"])]
                tal = [w for w in lw if re.fullmatch(r",?[1-7],?", w["text"])]
                namn = " ".join(w["text"] for w in ord_).strip()
                if not tal:
                    if namn.lower() in MARKE_LC:
                        m = MARKE_LC[namn.lower()]
                        marke = NORM_MARKE.get(m, m)
                    continue
                if not marke or not namn:
                    okanda.append(namn)
                    continue
                grupper = ([(None, tal)] if not spalter else
                           [(n, [w for w in tal if a <= w["x0"] < b]) for n, a, b in spalter])
                if not spalter:
                    grupper = [("trepunktsbälte", tal)]
                for satt, ts in grupper:
                    pl = sorted({KLIPPAN_PLATS[int(w["text"].strip(","))] for w in ts})
                    if pl:
                        r = {"marke": marke, "modell": namn, "fran": None, "till": None, "platser": pl,
                             "golvfack": False, "satt": "balte" if satt == "trepunktsbälte" else "isofix"}
                        if spalter:
                            r["anm"] = satt
                        rader.append(r)
    return rader, okanda


def main():
    resultat = {"om": "Officiella bilistor från tillverkarna. Plats 1 = framsätet bredvid föraren, 2 = bak vänster, "
                      "3 = bak mitten, 4 = bak höger (enligt tillverkarens bild i listan).",
                "hamtad": date.today().isoformat(), "baser": {}}
    for L in LISTOR:
        if L.get("sida"):
            L["url"] = besafe_aktuell(L) or L["url"]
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
            if L["format"] == "klippan":
                rader, okanda = tolka_klippan_pdf(pdf, L.get("spalter"))
            elif L["format"] == "inspektera":
                (UT / "ra" / f"{L['id']}.tabeller.json").write_text(json.dumps(
                    [t for p in pdf.pages[:4] for t in p.extract_tables()], ensure_ascii=False, indent=0), encoding="utf-8")
                rader, okanda = [], []
            else:
                rader, okanda = tolka_joie_pdf(pdf) if L["format"] == "joie" else tolka_besafe_pdf(pdf)
            if L["format"] == "besafe":
                # Spara tabellerna så att tolkningen kan skrivas mot verklig struktur.
                (UT / "ra" / f"{L['id']}.tabeller.json").write_text(json.dumps(
                    [t for p in pdf.pages[:6] for t in p.extract_tables()], ensure_ascii=False, indent=0), encoding="utf-8")
        (UT / "ra" / f"{L['id']}.txt").write_text(text, encoding="utf-8")
        resultat["baser"][L["bas"]] = {"marke": L["marke"], "kalla": L["url"], "bilar": rader,
                                      **({"typ": L["typ"]} if L.get("typ") else {})}
        print(f"{L['id']}: {len(rader)} bilar, {len(okanda)} rader utan känt märke")
        for o in okanda[:25]:
            print("   ej tolkad:", o)
    (UT / "bilar.json").write_text(json.dumps(resultat, ensure_ascii=False, indent=1), encoding="utf-8")
    # Kompakt version till sajten: bara ISOFIX-basens rader. [märke, modell, från, till, platser, golvfack]
    kompakt = {"hamtad": resultat["hamtad"], "baser": {}}
    for bas, v in resultat["baser"].items():
        sedda, rader = set(), []
        for b in v["bilar"]:
            if b.get("satt", "isofix") != "isofix" and not v.get("typ"):
                continue
            rad = [b["marke"], b["modell"], b["fran"], b["till"], b["platser"], 1 if b["golvfack"] else 0]
            if b.get("anm"):
                rad.append(b["anm"])
            k = json.dumps(rad, ensure_ascii=False)
            if k not in sedda:
                sedda.add(k)
                rader.append(rad)
        kompakt["baser"][bas] = {"marke": v["marke"], "kalla": v["kalla"], "bilar": rader,
                                 **({"typ": v["typ"]} if v.get("typ") else {})}
    # Britax hämtas av scripts/hamta_britax.py till britax.json (samma kompakta format).
    bx = UT / "britax.json"
    if bx.exists():
        import ast
        fix = {"Make": None, "Ssangyong": "SsangYong", "Mercedes-maybach": "Mercedes-Maybach", "Rolls Royce": "Rolls-Royce"}
        for bas, v in json.loads(bx.read_text(encoding="utf-8"))["baser"].items():
            rader = []
            for r in v["bilar"]:
                r[0] = fix.get(r[0], r[0])
                # Britax visar bara bilar de har testat basen i. Utan godkänd plats tar vi inte med bilen,
                # så sajten säger "finns inte på listan" i stället för att påstå att den inte passar.
                if not r[0] or not r[4]:
                    continue
                if len(r) > 6 and str(r[6]).startswith("{"):
                    try:
                        r[6] = "; ".join(sorted(set(ast.literal_eval(r[6]).values())))
                    except Exception:  # noqa: BLE001
                        r = r[:6]
                rader.append(r)
            kompakt["baser"][bas] = {**v, "bilar": rader}
    # Maxi-Cosi hämtas av scripts/hamta_maxicosi.py: egna baser och koppling babyskydd -> baser.
    for mx in (UT / "maxicosi.json", UT / "axkid.json", UT / "cybex.json"):
        if not mx.exists():
            continue
        d = json.loads(mx.read_text(encoding="utf-8"))
        kompakt["baser"].update(d.get("baser", {}))
        kompakt.setdefault("skydd", {}).update(d.get("skydd", {}))
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    from bilformat import packa
    (UT / "site_bilar.json").write_text(json.dumps(packa(kompakt), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
