"""Hämtar fakta (barnets längd, vikt, åkriktning, vagnens mått) från tillverkarnas egna produktsidor.

Körs i GitHub Actions (workflow specs.yml). Inget publiceras direkt: resultatet sparas i
data/specs_kandidater.json med källa och textutdrag för varje värde, och granskas innan
det flyttas till data/specs.json som sajten läser.

1. Läser tillverkarens sitemap (via robots.txt) och samlar produktadresser.
2. Matchar varje modell i vår databas mot adresserna (alla modellord måste finnas i adressen).
3. Hämtar sidan, tar fram texten och letar efter värden nära tydliga ord (höjd, height, Körpergröße ...).
   Ett värde sparas bara om alla träffar på sidan säger samma sak.
"""
import gzip
import html
import importlib.util
import io
import json
import pathlib
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

ROT = pathlib.Path(__file__).resolve().parent.parent
UT = ROT / "data" / "specs_kandidater.json"
HDR = {"User-Agent": "Mozilla/5.0 (Oobilo produktfakta; github.com/oforsberg00-ship-it/FamilyFirst)",
       "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.8"}
PAUS = 0.6

# Tillverkare -> (startsida, föredragna språkdelar i adressen, adressdelar som visar att det är en produktsida)
TILLV = {
    "Maxi-Cosi": ("https://www.maxi-cosi.se", ["maxi-cosi.se"], []),
    "Axkid": ("https://axkid.com", ["/sv/", "/product/"], ["/product/"]),
    "Cybex": ("https://www.cybex-online.com", ["/sv/se/", "/en/gb/", "/en/row/"], ["/p/"]),
    "Britax Römer": ("https://www.britax-roemer.com", [""], [".html"]),
    "Joie": ("https://joiebaby.com", ["/se/", "/eu/", "/uk/", "/en/"], []),
    "BeSafe": ("https://www.besafe.com", ["/sv/", "/gb/"], []),
    "Thule": ("https://www.thule.com", ["/sv-se/"], []),
    "Bugaboo": ("https://www.bugaboo.com", ["/sv-se/", "/gb-en/"], []),
    "Joolz": ("https://www.joolz.com", ["/se/", "/gb/", "/eu/"], []),
    "Stokke": ("https://www.stokke.com", ["/SWE/", "/GBR/"], []),
    "Nuna": ("https://www.nuna.eu", ["/se/", "/gb/", "/en/"], []),
    "Klippan": ("https://klippan.se", [""], []),
    "Recaro": ("https://www.recaro-kids.com", ["/en/", ""], []),
    "Avionaut": ("https://avionaut.com", ["/en/", ""], []),
    "Swandoo": ("https://swandoo.com", ["/en/", ""], []),
    "Emmaljunga": ("https://www.emmaljunga.se", [""], []),
    "Kinderkraft": ("https://kinderkraft.com", ["/sv-se/", "/en-gb/", "/en/"], []),
    "Baby Jogger": ("https://www.babyjogger.com", ["/sv-se/", "/en-gb/", ""], []),
    "Easywalker": ("https://www.easywalker.com", ["/sv/", "/en/", ""], []),
    "Silver Cross": ("https://www.silvercrossbaby.com", [""], []),
    "UPPAbaby": ("https://uppababy.com", ["/eu/", "/uk/", ""], []),
    "Hauck": ("https://www.hauck.com", ["/en-gb/", "/en/", ""], []),
    "ABC Design": ("https://www.abc-design.de", ["/en/", ""], []),
    "Anex": ("https://anexbaby.com", ["/en/", ""], []),
    "Venicci": ("https://venicci.com", ["/en/", ""], []),
    "Elodie": ("https://elodie.com", ["/se/", "/sv/", ""], []),
    "Hartan": ("https://www.hartan.de", ["/en/", ""], []),
}
STOPP = {"och", "med", "plus", "i", "size", "isize", "the", "by", "for", "edition", "barnvagn", "babyskydd", "bilbarnstol"}


def hamta(url, binar=False, timeout=40):
    for i in range(3):
        try:
            time.sleep(PAUS)
            with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=timeout) as r:
                data = r.read()
                if url.endswith(".gz") or data[:2] == b"\x1f\x8b":
                    data = gzip.decompress(data)
                return data if binar else data.decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            if i == 2:
                print("  misslyckades:", url, str(e)[:80])
                return b"" if binar else ""
            time.sleep(2 * (i + 1))


def sitemaps(bas):
    robots = hamta(bas + "/robots.txt")
    s = re.findall(r"(?im)^sitemap:\s*(\S+)", robots)
    return s or [bas + "/sitemap.xml", bas + "/sitemap_index.xml"]


def samla_adresser(bas, max_kartor=60):
    sedda, ko, adr = set(), sitemaps(bas), set()
    while ko and len(sedda) < max_kartor:
        u = ko.pop(0)
        if u in sedda:
            continue
        sedda.add(u)
        x = hamta(u)
        for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", x):
            loc = html.unescape(loc)
            if re.search(r"\.xml(\.gz)?($|\?)", loc):
                # Hoppa över bild-, blogg- och kategorikartor när det går att se på namnet.
                if not re.search(r"(?i)image|blog|post|page-sitemap|category|tag|author|cms", loc):
                    ko.append(loc)
            else:
                adr.add(loc)
    return adr


def ord_av(s):
    s = s.replace("²", " 2").replace("³", " 3").replace("⁵", " 5").replace("+", " plus ")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return [w for w in re.split(r"[^a-z0-9]+", s) if w]


def modellord(namn, marke):
    m = ord_av(marke)
    w = [x for x in ord_av(namn) if x not in m and x not in STOPP]
    return w


def matcha(namn, marke, adresser, pref):
    """Alla modellord måste finnas som egna ord i adressens sökväg. Kortast sökväg vinner, föredraget språk först."""
    mo = modellord(namn, marke)
    if not mo:
        return None
    kand = []
    for a in adresser:
        p = urllib.parse.urlparse(a).path
        ow = ord_av(p)
        if all(w in ow for w in mo):
            extra = len([w for w in ow if w not in mo])
            sprak = next((i for i, x in enumerate(pref) if x and x.lower() in a.lower()), len(pref))
            kand.append((sprak, extra, len(a), a))
    kand.sort()
    return kand[0][3] if kand else None


def text_av(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|li|tr|div|h\d|dt|dd|td|th)>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    h = html.unescape(h).replace("\xa0", " ")
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", h))


NUM = r"(\d{2,3})"
STRECK = r"\s*(?:-|–|‑|—|to|till|bis|à)\s*"
ORD_LANGD = r"(?:höjd|längd|height|stature|length|körpergröße|körpergrösse|wzrost|taille|lengte|child's size)"
ORD_VIKT = r"(?:vikt|weight|gewicht|waga|poids|gewicht)"
ORD_BAK = r"(?:bakåtvänd\w*|rear[- ]?(?:ward)?[- ]?facing|rückwärts\w*|tyłem)"
ORD_FRAM = r"(?:framåtvänd\w*|forward[- ]?facing|vorwärts\w*|przodem)"


def samma(traffar):
    """Ett värde räknas bara om alla träffar är lika. Annars None (då visas inget)."""
    u = {t[0] for t in traffar}
    return (traffar[0][0], traffar[0][1]) if len(u) == 1 else None


def utdrag(t, m):
    return t[max(0, m.start() - 60):m.end() + 40].replace("\n", " ").strip()


def plocka_stol(t):
    res, bevis = {}, {}
    def range_near(ord_):
        tr = []
        for m in re.finditer(ord_ + r"[^0-9\n]{0,40}?" + NUM + r"\s*(?:cm)?" + STRECK + NUM + r"\s*cm", t, re.I):
            a, b = int(m.group(1)), int(m.group(2))
            if 35 <= a < b <= 150:
                tr.append(((a, b), utdrag(t, m)))
        return tr
    for nyckel, ord_ in (("lang", ORD_LANGD), ("bak", ORD_BAK), ("fram", ORD_FRAM)):
        s = samma(range_near(ord_))
        if s:
            res[nyckel], bevis[nyckel] = list(s[0]), s[1]
    tr = []
    for m in re.finditer(ORD_VIKT + r"[^0-9\n]{0,30}?(?:max\.?\s*|maximum\s*|≤\s*|up to\s*|upp till\s*|bis\s*|0\s*(?:-|–)\s*)(\d{1,2}(?:[.,]\d)?)\s*kg", t, re.I):
        v = float(m.group(1).replace(",", "."))
        if 9 <= v <= 50:
            tr.append((v, utdrag(t, m)))
    s = samma(tr)
    if s:
        res["vikt"], bevis["vikt"] = s
    if re.search(r"R\s?129|i-?Size", t):
        res["godk_text"] = "i-Size / R129 nämns på sidan"
    return res, bevis


def plocka_vagn(t):
    res, bevis = {}, {}
    tr = []
    for m in re.finditer(r"(?:fold|hopfälld|ihopfälld|zusammengeklappt|złożon|plié)[^0-9\n]{0,60}?(\d{2,3}(?:[.,]\d)?)\s*[x×]\s*(\d{2,3}(?:[.,]\d)?)\s*[x×]\s*(\d{2,3}(?:[.,]\d)?)\s*cm", t, re.I):
        tr.append((" × ".join(x.replace(".", ",") for x in m.groups()) + " cm", utdrag(t, m)))
    s = samma(tr)
    if s:
        res["ihop"], bevis["ihop"] = s
    tr = []
    for m in re.finditer(r"(?:stroller weight|pushchair weight|buggy weight|vagnens vikt|weight of the stroller|frame weight|produktvikt|product weight)[^0-9\n]{0,30}?(\d{1,2}(?:[.,]\d{1,2})?)\s*kg", t, re.I):
        v = float(m.group(1).replace(",", "."))
        if 3 <= v <= 25:
            tr.append((v, utdrag(t, m)))
    s = samma(tr)
    if s:
        res["vikt_vagn"], bevis["vikt_vagn"] = s
    if re.search(r"(?i)IATA|cabin|handbagage|hand luggage|carry-on|overhead", t):
        res["kabin_text"] = "Sidan nämner handbagage/IATA"
    return res, bevis


def produkter():
    spec = importlib.util.spec_from_file_location("b", ROT / "scripts" / "bygg_sidor.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    stolar = {n: v.get("marke") or b.marke(n) for n, v in b.BILAR.get("baser", {}).items() if v.get("typ") == "bilbarnstol"}
    skydd = {n: b.marke(n) for n in set(b.SKYDD_MED_PAR) | set(b.BILBAS)}
    vagnar = {n: b.marke(n) for n in b.VAGNAR}
    return [("bilbarnstol", n, m) for n, m in stolar.items()] + [("babyskydd", n, m) for n, m in skydd.items()] + \
           [("vagn", n, m) for n, m in vagnar.items()]


def main():
    bara = sys.argv[1:]  # valfritt: bara vissa märken
    alla = produkter()
    gamla = json.loads(UT.read_text(encoding="utf-8")) if UT.exists() else {}
    ut = gamla.get("produkter", {})
    adr_cache = {}
    for typ, namn, marke in sorted(alla, key=lambda x: (x[2], x[1])):
        tillv = next((k for k in TILLV if marke.lower().startswith(k.lower()) or k.lower().startswith(marke.lower())), None)
        if not tillv or (bara and not any(tillv.lower().startswith(x.lower()) for x in bara)):
            continue
        bas, pref, krav = TILLV[tillv]
        if tillv not in adr_cache:
            print("sitemap:", tillv)
            a = samla_adresser(bas)
            adr_cache[tillv] = {x for x in a if all(k in x for k in krav)}
            print(" ", len(adr_cache[tillv]), "adresser")
        delar = re.split(r"\s*/\s*|\s+och\s+|\s+\+\s+", namn)  # "Cybex Libelle / Orfeo" -> matcha första modellen
        url = matcha(delar[0], marke, adr_cache[tillv], pref)
        rad = {"typ": typ, "marke": tillv, "url": url}
        if url:
            h = hamta(url)
            t = text_av(h)
            r, bevis = (plocka_vagn(t) if typ == "vagn" else plocka_stol(t))
            ti = re.search(r"(?is)<title>(.*?)</title>", h)
            rad.update({"varden": r, "bevis": bevis, "sidtitel": html.unescape(ti.group(1)).strip()[:120] if ti else ""})
        print(f"{typ:11} {namn[:45]:45} {'OK ' if rad.get('varden') else '-- '} {url or 'ingen sida'}")
        ut[namn] = rad
    UT.write_text(json.dumps({"hamtad": time.strftime("%Y-%m-%d %H:%M"), "produkter": ut}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
