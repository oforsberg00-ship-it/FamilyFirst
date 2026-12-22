"""Lokalt steg: matchar modeller mot tillverkarnas adresser och läser ut värden ur sidtexterna.

  python scripts/specs_tolka.py matcha  -> data/spec_urls.json (modell -> adress), skriver ut omatchade
  python scripts/specs_tolka.py tolka   -> data/specs_kandidater.json (värden + textutdrag för granskning)

Strikt matchning: adressens sista del får bara innehålla modellens ord plus allmänna ord (språk, kategori,
"stroller", "car seat" ...). En adress med ett extra modellord ("pro", "max", "2") eller tillbehörsord räknas inte.
Ett värde sparas bara om alla träffar på sidan är lika.
"""
import importlib.util
import json
import pathlib
import re
import sys
import unicodedata
import urllib.parse

ROT = pathlib.Path(__file__).resolve().parent.parent
ADR = ROT / "spec_adresser.json"
TXT = ROT / "spec_sidtexter.json"
URLS = ROT / "data" / "spec_urls.json"
KAND = ROT / "data" / "specs_kandidater.json"

ALLMANT = set("""
sv se sv-se se-sv en gb en-gb uk eu us en-us de fr nl no dk fi com int row global www html htm php p product products produkt produkter
bilstolar bilstol bilbarnstol bilbarnstolar babyskydd barnvagn barnvagnar barnvagnen sittvagn sittvagnar kombivagn kombivagnar
resevagn resevagnar duovagn liggvagn syskonvagn vagn vagnar car seat seats carseat carseats infant baby toddler child children kids kid
stroller strollers pram prams pushchair pushchairs buggy buggies travel system systems lightweight compact cabin
spinning rotating rotation swivel reboarder rearward rear facing forward booster convertible in
signature collection new nieuw neu i size isize r129 un ece r44 group line edition range model
multi mode multimode suspension reversible pushbar height adjustable wheel integrated isofix lie flat cot carry
trio duo bundle 2in1 3in1 4in1 in st go pl cs ca ac cx si set gold platinum silver cbx
strollers-buggies car-seats baby-car-seats toddler-car-seats
the with and for of by
""".split())
TILLBEHOR = set("""
cover overdrag kladsel reservkladsel klädsel insert inlay inlagg spadbarnsinlagg newborninsert footmuff akpase
canopy solskydd parasoll raincover regnskydd regnskydd rain sun summer bag vaska travelbag adapter adapters adaptrar
strap tether band base bas basen accessory accessories tillbehor cupholder mugghallare organizer mattress madrass
seatliner liner pad pads handle wheel wheels hjul belt mirror spegel straw strohhalm befestigung appui tete headrest
nest bassinet liggdel carrycot gondola gondel sitting board standbräda stabrada ride board kit spare parts
accessori accesorios accessoires zubehor zubehoer akcesoria stories story about blog news guide guides compare comparison vs manual manuals
""".split())


def ord_av(s):
    s = s.replace("²", " 2").replace("³", " 3").replace("⁵", " 5").replace("+", " plus ")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return [w for w in re.split(r"[^a-z0-9]+", s) if w]


def ladda_bygg():
    spec = importlib.util.spec_from_file_location("b", ROT / "scripts" / "bygg_sidor.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    return b


def produkter(b):
    stolar = {n: v.get("marke") or b.marke(n) for n, v in b.BILAR.get("baser", {}).items() if v.get("typ") == "bilbarnstol"}
    skydd = {n: b.marke(n) for n in set(b.SKYDD_MED_PAR) | set(b.BILBAS)}
    vagnar = {n: b.marke(n) for n in b.VAGNAR}
    return ([("bilbarnstol", n, m) for n, m in stolar.items()] + [("babyskydd", n, m) for n, m in skydd.items()]
            + [("vagn", n, m) for n, m in vagnar.items()])


def tillv_for(marke, adr):
    for k in adr:
        if marke.lower().startswith(k.lower()) or k.lower().startswith(marke.lower()):
            return k
    return None


SPRAK = ["/sv-se/", "/sv/se/", "/se/sv/", "/sv/", "/se/", "maxi-cosi.se", "britax-romer.se", "/swe/", "/en-gb/", "/en/gb/", "/gb-en/",
         "/gb/", "/uk/", "/en/", "/eu/", "/int/"]


def modellvarianter(namn, marke):
    """'Cybex Libelle / Orfeo' -> två varianter. Varje variant = lista med modellord."""
    mw = set(ord_av(marke))
    namn = re.sub(r"\(.*?\)", " ", namn)
    out = []
    for d in re.split(r"\s*/\s*|\s+och\s+", namn):
        d = re.sub(r"\s\+\s.*$", "", d)  # "Pearl 360 + FamilyFix 360" -> stolen
        w = [x for x in ord_av(d) if x not in mw and x not in {"och", "med", "i", "size", "isize", "by"}]
        if w:
            out.append(w)
    return out


def matcha_en(mo, adresser, mw=()):
    kand = []
    for a in adresser:
        path = urllib.parse.urlparse(a).path
        seg = [s for s in path.strip("/").split("/") if s]
        if not seg:
            continue
        sista = ord_av(seg[-1].rsplit(".", 1)[0])
        if len(seg) > 1 and all(re.fullmatch(r"\d+", w) or w in ALLMANT for w in sista):
            sista = ord_av(seg[-2])  # Britax: /dualfix-5z/3047.html
        if not all(w in sista for w in mo):
            continue
        extra = [w for w in sista if w not in mo and w not in mw and w not in ALLMANT and not re.fullmatch(r"\d{4,}|20\d\d", w)]
        if extra:
            continue
        if any(w in TILLBEHOR for w in ord_av(path)):
            continue
        sprak = next((i for i, s in enumerate(SPRAK) if s in a.lower()), len(SPRAK))
        kand.append((sprak, len(sista), len(a), a))
    kand.sort()
    return [k[3] for k in kand[:3]]


def matcha():
    b = ladda_bygg()
    adr = json.loads(ADR.read_text(encoding="utf-8"))
    ut, saknas = {}, []
    for typ, namn, marke in sorted(produkter(b), key=lambda x: (x[2], x[1])):
        if re.search(r"första generationen|före 20", namn):
            saknas.append((typ, namn, "äldre generation, hoppas över"))
            continue
        t = tillv_for(marke, adr)
        if not t:
            saknas.append((typ, namn, "ingen tillverkarsida i listan"))
            continue
        hit = []
        for mo in modellvarianter(namn, marke):
            hit += matcha_en(mo, adr[t], set(ord_av(marke)) | set(ord_av(t)))
        if hit:
            ut[namn] = hit[:3]
        else:
            saknas.append((typ, namn, "ingen sida med exakt modellnamn"))
    URLS.write_text(json.dumps(ut, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(ut), "matchade,", len(saknas), "utan sida")
    for s in saknas:
        print("  saknas:", *s)


NUM = r"(\d{2,3})"
STR = r"\s*(?:-|–|‑|—|to|till|bis|à)\s*"
ORD_LANGD = r"(?:barnets höjd|barnets längd|höjd|längd|child height|child's stature height|stature height|height of child|child's height|height|stature|körpergröße|wzrost)"
ORD_BAK = r"(?:bakåtvänd\w*|rear[- ]?(?:ward)?[- ]?facing|rückwärts\w*)"
ORD_FRAM = r"(?:framåtvänd\w*|forward[- ]?facing|vorwärts\w*)"
ORD_VIKT = r"(?:barnets vikt|child weight|weight of child|child's weight|max\.? weight|max vikt|maxvikt|weight|vikt)"


def ut_(t, m):
    return re.sub(r"\s+", " ", t[max(0, m.start() - 50):m.end() + 30]).strip()


def lika(tr):
    if not tr:
        return None, []
    vals = {json.dumps(v) for v, _ in tr}
    return (tr[0][0] if len(vals) == 1 else None), tr


def intervall(t, ord_, lo=35, hi=150):
    tr = []
    for m in re.finditer(ord_ + r"[^0-9]{0,45}?" + NUM + r"\s*(?:cm)?" + STR + NUM + r"\s*cm", t, re.I):
        a, b_ = int(m.group(1)), int(m.group(2))
        if lo <= a < b_ <= hi:
            tr.append(([a, b_], ut_(t, m)))
    return tr


def tolka_stol(t):
    res, bev, oklart = {}, {}, {}
    # Britax: "Birth - 15 months | 40 - 85 cm | 0 - 13 kg"
    for m in re.finditer(r"\|\s*" + NUM + r"\s*-\s*" + NUM + r"\s*cm\s*\|\s*(?:(\d{1,2})\s*-\s*)?(\d{1,2})\s*kg", t):
        res.setdefault("lang", [int(m.group(1)), int(m.group(2))]); res.setdefault("vikt", float(m.group(4)))
        bev.setdefault("lang", ut_(t, m)); bev.setdefault("vikt", ut_(t, m))
    for k, o in (("lang", ORD_LANGD), ("bak", ORD_BAK), ("fram", ORD_FRAM)):
        if k in res:
            continue
        v, tr = lika(intervall(t, o))
        if v:
            res[k], bev[k] = v, tr[0][1]
        elif tr:
            oklart[k] = [x[1] for x in tr[:4]]
    tr = []
    for m in re.finditer(ORD_VIKT + r"[^0-9]{0,30}?(?:max\.?\s*|maximum\s*|≤\s*|<\s*|up to\s*|upp till\s*|bis\s*|0\s*(?:-|–)\s*)(\d{1,2}(?:[.,]\d)?)\s*kg", t, re.I):
        v = float(m.group(1).replace(",", "."))
        if 9 <= v <= 50:
            tr.append((v, ut_(t, m)))
    if "vikt" not in res:
        v, tr = lika(tr)
        if v:
            res["vikt"], bev["vikt"] = v, tr[0][1]
        elif tr:
            oklart["vikt"] = [x[1] for x in tr[:4]]
    m = re.search(r"(?:R\s?129(?:/0\d)?|i-?Size)", t)
    if m:
        res["godk"] = "i-Size (UN R129)"
        bev["godk"] = ut_(t, m)
    elif re.search(r"R\s?44(?:/0\d)?", t):
        m = re.search(r"R\s?44(?:/0\d)?", t)
        res["godk"], bev["godk"] = "ECE R44", ut_(t, m)
    return res, bev, oklart


def tolka_vagn(t):
    res, bev, oklart = {}, {}, {}
    tr = []
    for m in re.finditer(r"(?:fold|hopfälld|ihopfälld|zusammengeklappt|folded)[^0-9]{0,60}?(\d{2,3}(?:[.,]\d)?)\s*(?:cm)?\s*[x×]\s*(\d{2,3}(?:[.,]\d)?)\s*(?:cm)?\s*[x×]\s*(\d{2,3}(?:[.,]\d)?)\s*cm", t, re.I):
        tr.append((" × ".join(x.replace(".", ",") for x in m.groups()) + " cm", ut_(t, m)))
    v, tr = lika(tr)
    if v:
        res["ihop"], bev["ihop"] = v, tr[0][1]
    elif tr:
        oklart["ihop"] = [x[1] for x in tr[:4]]
    tr = []
    for m in re.finditer(r"(?<!max )(?:stroller weight(?! capacity)|pushchair weight|buggy weight|vagnens vikt|frame weight|chassis weight|produktvikt|product weight|total weight|vikt på vagn\w*)[^0-9]{0,30}?(\d{1,2}(?:[.,]\d{1,2})?)\s*kg", t, re.I):
        v = float(m.group(1).replace(",", "."))
        if 3 <= v <= 25:
            tr.append((v, ut_(t, m)))
    v, tr = lika(tr)
    if v:
        res["vikt_vagn"], bev["vikt_vagn"] = v, tr[0][1]
    elif tr:
        oklart["vikt_vagn"] = [x[1] for x in tr[:4]]
    m = re.search(r"(?i)IATA|handbagage|hand luggage|carry-on|cabin luggage|overhead", t)
    if m:
        bev["kabin"] = ut_(t, m)
    return res, bev, oklart


def tolka():
    b = ladda_bygg()
    urls = json.loads(URLS.read_text(encoding="utf-8"))
    txt = json.loads(TXT.read_text(encoding="utf-8"))
    typer = {n: typ for typ, n, _ in produkter(b)}
    ut = {}
    for namn, lst in urls.items():
        for u in lst:
            t = (txt.get(u) or {}).get("text", "")
            if not t:
                continue
            r, bev, okl = (tolka_vagn(t) if typer.get(namn) == "vagn" else tolka_stol(t))
            if r or okl:
                ut[namn] = {"typ": typer.get(namn), "url": u, "titel": txt[u].get("titel", ""), "varden": r, "bevis": bev, "oklart": okl}
                break
    KAND.write_text(json.dumps(ut, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(ut), "produkter med värden")


if __name__ == "__main__":
    {"matcha": matcha, "tolka": tolka}[sys.argv[1]]()
