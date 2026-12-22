"""Hämtar produktfakta från tillverkarnas egna sidor, i två steg som körs i GitHub Actions (specs.yml).

  python scripts/hamta_specs.py adresser [märken...]   -> spec_adresser.json  (alla produktadresser per tillverkare)
  python scripts/hamta_specs.py sidor                  -> spec_sidtexter.json (texten från adresserna i data/spec_urls.json)

Matchning (vilken adress hör till vilken modell) och utläsning av värden görs sedan lokalt med
scripts/specs_tolka.py, och varje värde granskas mot sitt textutdrag innan det flyttas till data/specs.json.
Inget här publiceras direkt på sajten.
"""
import gzip
import html
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

ROT = pathlib.Path(__file__).resolve().parent.parent
HDR = {"User-Agent": "Mozilla/5.0 (Oobilo produktfakta; github.com/oforsberg00-ship-it/FamilyFirst)",
       "Accept-Language": "sv-SE,sv;q=0.9,en;q=0.8"}
PAUS = 0.5

# Tillverkare -> startsida och sidor att leta länkar på om sitemap saknas.
TILLV = {
    "Maxi-Cosi": ("https://www.maxi-cosi.se", ["/bilstolar", "/barnvagnar", "/bilstolar/babyskydd", "/bilstolar/bilbarnstolar",
                                                "/bilstolar/baser", "/barnvagnar/sittvagnar", "/barnvagnar/kombivagnar", "/barnvagnar/resevagnar"]),
    "Axkid": ("https://axkid.com", []),
    "Cybex": ("https://www.cybex-online.com", ["/sv/se/car-seats/", "/sv/se/strollers/", "/en/gb/car-seats/", "/en/gb/strollers-buggies/",
                                              "/en/gb/car-seats/baby-car-seats/", "/en/gb/car-seats/toddler-car-seats/", "/en/gb/strollers-buggies/buggies/"]),
    "Britax Römer": ("https://www.britax-romer.se", []),
    "Joie": ("https://joiebaby.com", []),
    "BeSafe": ("https://www.besafe.com", []),
    "Thule": ("https://www.thule.com", []),
    "Bugaboo": ("https://www.bugaboo.com", []),
    "Joolz": ("https://www.joolz.com", []),
    "Stokke": ("https://www.stokke.com", []),
    "Nuna": ("https://www.nuna.eu", []),
    "Klippan": ("https://klippan.se", []),
    "Recaro": ("https://www.recaro-kids.com", []),
    "Avionaut": ("https://avionaut.com", []),
    "Swandoo": ("https://swandoo.com", []),
    "Emmaljunga": ("https://www.emmaljunga.se", []),
    "Baby Jogger": ("https://www.babyjogger.com", []),
    "Easywalker": ("https://www.easywalker.com", []),
    "Silver Cross": ("https://www.silvercrossbaby.com", []),
    "UPPAbaby": ("https://uppababy.com", []),
    "Hauck": ("https://www.hauck.com", []),
    "ABC Design": ("https://www.abc-design.de", []),
    "Anex": ("https://anexbaby.com", []),
    "Venicci": ("https://venicci.com", []),
    "Elodie": ("https://elodie.com", []),
    "Hartan": ("https://www.hartan.de", []),
    "Kinderkraft": ("https://kinderkraft.com", []),
    "GB": ("https://gb-online.com", []),
    "Bumprider": ("https://bumprider.com", []),
    "Bumbleride": ("https://bumbleride.com", []),
    "Bebetto": ("https://bebetto.com", []),
    "Graco": ("https://www.gracobaby.eu", []),
    "Kiddy": ("https://www.kiddy.de", []),
    "Bébé Confort": ("https://www.bebeconfort.com", []),
}


def hamta(url, timeout=40):
    for i in range(3):
        try:
            time.sleep(PAUS)
            with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=timeout) as r:
                data = r.read()
                if data[:2] == b"\x1f\x8b":
                    data = gzip.decompress(data)
                return data.decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            if i == 2 or "404" in str(e) or "410" in str(e):
                print("  misslyckades:", url, str(e)[:80])
                return ""
            time.sleep(2 * (i + 1))


def samla(bas, kategorier, max_kartor=80):
    host = urllib.parse.urlparse(bas).netloc
    robots = hamta(bas + "/robots.txt")
    ko = re.findall(r"(?im)^sitemap:\s*(\S+)", robots) or [bas + "/sitemap.xml", bas + "/sitemap_index.xml"]
    sedda, adr = set(), set()
    while ko and len(sedda) < max_kartor:
        u = ko.pop(0)
        if u in sedda:
            continue
        sedda.add(u)
        x = hamta(u)
        for loc in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", x):
            loc = html.unescape(loc)
            if re.search(r"\.xml(\.gz)?($|\?)", loc):
                if not re.search(r"(?i)image|blog|post-sitemap|page-sitemap|category|tag-sitemap|author|article|news", loc):
                    ko.append(loc)
            else:
                adr.add(loc)
    for k in kategorier:  # tillverkare utan sitemap: länkar från kategorisidor
        x = hamta(bas + k)
        for h in re.findall(r'href="([^"#?]+)"', x):
            u = urllib.parse.urljoin(bas + k, html.unescape(h))
            if urllib.parse.urlparse(u).netloc == host:
                adr.add(u.rstrip("/"))
    return sorted(adr)


def text_av(h):
    h = re.sub(r"(?is)<(script|style|noscript|svg|header|footer|nav)[^>]*>.*?</\1>", " ", h)
    h = re.sub(r"(?i)<br\s*/?>|</(p|li|tr|div|h\d|dt|dd|td|th|span)>", "\n", h)
    h = re.sub(r"<[^>]+>", " ", h)
    h = html.unescape(h).replace("\xa0", " ")
    return re.sub(r"[ \t]+", " ", re.sub(r"\n\s*\n+", "\n", h)).strip()


def main():
    steg = sys.argv[1] if len(sys.argv) > 1 else "adresser"
    if steg == "adresser":
        bara = sys.argv[2:]
        p = ROT / "spec_adresser.json"
        ut = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        for m, (bas, kat) in TILLV.items():
            if bara and not any(m.lower().startswith(x.lower()) for x in bara):
                continue
            print("tillverkare:", m)
            ut[m] = samla(bas, kat)
            print(" ", len(ut[m]), "adresser")
        p.write_text(json.dumps(ut, ensure_ascii=False, indent=0), encoding="utf-8")
    elif steg == "sidor":
        urls = json.loads((ROT / "data" / "spec_urls.json").read_text(encoding="utf-8"))
        p = ROT / "spec_sidtexter.json"
        ut = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
        alla = sorted({u for v in urls.values() for u in (v if isinstance(v, list) else [v]) if u})
        for u in alla:
            if u in ut and ut[u].get("text"):
                continue
            h = hamta(u, timeout=60)
            ti = re.search(r"(?is)<title>(.*?)</title>", h)
            ut[u] = {"titel": html.unescape(ti.group(1)).strip()[:200] if ti else "", "text": text_av(h)[:60000],
                     "hamtad": time.strftime("%Y-%m-%d")}
            print(("OK " if ut[u]["text"] else "-- ") + u)
        p.write_text(json.dumps(ut, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
