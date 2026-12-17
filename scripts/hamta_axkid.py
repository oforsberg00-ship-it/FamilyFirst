"""Hämtar Axkids egen fordonslista (axkid.com/vehicle-list/): var varje Axkid-stol får sitta i varje bil.

En sida per bilmodell med en tabell per årsmodellsintervall: kolumnerna Front, Rear sides och Rear middle.
Vi översätter till samma platsnummer som de andra listorna: 1 = fram, 2 och 4 = bak ytterplatser, 3 = bak mitt.
Resultat: <ut>/axkid.json med "baser" (en post per Axkid-stol) och "skydd" (babyskydd -> poster).
"""
import html
import json
import pathlib
import re
import sys
import time
import urllib.request

UT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "bilistor")
UT.mkdir(parents=True, exist_ok=True)
SAJT = "https://axkid.com"
LISTA = SAJT + "/vehicle-list/"
PAUS = 0.4
HDR = {"User-Agent": "Mozilla/5.0 (passar-det bilistor; kontakt via github.com/oforsberg00-ship-it)"}
BABYSKYDD = {"Axkid Modukid Infant": "Axkid Modukid Infant"}  # Axkids namn -> vårt namn i compat.json
NORM_MARKE = {"Vw": "Volkswagen", "Mercedes": "Mercedes-Benz", "Citroen": "Citroën", "Ds": "DS", "Bmw": "BMW",
              "Mg": "MG", "Byd": "BYD", "Mercedes Benz": "Mercedes-Benz", "Land Rover": "Land Rover", "Kia": "Kia", "Nio": "NIO", "Gwm": "GWM"}


def hamta(url):
    for i in range(3):
        try:
            time.sleep(PAUS)
            with urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            if i == 2:
                print("misslyckades:", url, e)
                return ""
            time.sleep(3 * (i + 1))


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def lankar(sida, prefix):
    ut = []
    for u in re.findall(r'href="(' + re.escape(prefix) + r'[^"#?]+/)"', sida):
        if u not in ut and u != prefix:
            ut.append(u)
    return ut


def main():
    start = hamta(LISTA)
    marken = [u for u in lankar(start, LISTA) if u.count("/") == LISTA.count("/") + 1]
    print("bilmärken:", len(marken))
    if not marken:
        sys.exit("inga bilmärken")
    baser = {}
    sidor = 0
    for mu in marken:
        ms = hamta(mu)
        modeller = [u for u in lankar(ms, mu) if u.count("/") == mu.count("/") + 1]
        for mod in modeller:
            s = hamta(mod)
            sidor += 1
            # Före varje tabell står en rad <span id="2019" class="model-year-anchor"> per årsmodell den gäller.
            h1 = text((re.search(r"<h1[^>]*>(.*?)</h1>", s, re.S) or [None, ""])[1])
            namn = re.sub(r"(?i)\s*baby car seat compatibility.*$", "", h1).strip()
            bilmarke_slug = mu.rstrip("/").rsplit("/", 1)[1]
            bilmarke = NORM_MARKE.get(bilmarke_slug.replace("-", " ").title(), bilmarke_slug.replace("-", " ").title())
            # Rubriken börjar med märket ("Volvo XC60", "Mercedes-Benz C-Class"). Modellen är resten.
            modell = " ".join(namn.split()[len(bilmarke.replace("-", " ").split()):]) if \
                namn.lower().replace("-", " ").startswith(bilmarke.lower().replace("-", " ")) else " ".join(namn.split()[1:])
            if not modell:
                continue
            bitar = re.split(r"(?=<table)", s)
            for i in range(1, len(bitar)):
                tabell = bitar[i][:bitar[i].find("</table>") + 8]
                fore = bitar[i - 1].rsplit("</table>", 1)[-1]
                ar = sorted({int(x) for x in re.findall(r'id="((?:19|20)\d\d)"\s+class="model-year-anchor"', fore)})
                if not ar:
                    continue
                fran, till = ar[0], ar[0]
                for y in ar[1:]:
                    if y == till + 1:
                        till = y
                if till >= int(time.strftime("%Y")):
                    till = None
                kol = [text(c).lower() for c in re.findall(r"<th[^>]*>(.*?)</th>", tabell, re.S)]
                for rad in re.findall(r"<tr[^>]*>(.*?)</tr>", tabell, re.S):
                    celler = re.findall(r"<td[^>]*>(.*?)</td>", rad, re.S)
                    if len(celler) < 2:
                        continue
                    stol = text(celler[0])
                    platser = set()
                    for j, c in enumerate(celler[1:], 1):
                        if "✓" not in c and "check" not in c.lower():
                            continue
                        h = kol[j] if j < len(kol) else ""
                        if "front" in h:
                            platser.add(1)
                        elif "middle" in h:
                            platser.add(3)
                        elif "side" in h:
                            platser.update({2, 4})
                    if not stol or not platser:
                        continue
                    post = baser.setdefault(stol, {"marke": "Axkid", "kalla": mod,
                                                   "typ": "babyskydd" if stol in BABYSKYDD else "bilbarnstol", "bilar": []})
                    post["bilar"].append([bilmarke, modell, fran, till, sorted(platser), 0])
        print(mu, "klart, modellsidor", sidor)
    for v in baser.values():
        v["kalla"] = LISTA
    skydd = {vart: [ax] for ax, vart in BABYSKYDD.items() if ax in baser}
    (UT / "axkid.json").write_text(json.dumps({"hamtad": time.strftime("%Y-%m-%d"), "baser": baser, "skydd": skydd},
                                              ensure_ascii=False), encoding="utf-8")
    print(len(baser), "stolar,", sum(len(v["bilar"]) for v in baser.values()), "rader")


if __name__ == "__main__":
    main()
