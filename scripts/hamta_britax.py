"""Hämtar Britax Römers egen Fit Finder (britax-romer.se) för en bas: vilka bilar och platser den är testad i.

Samma anrop som Fit Finder på britax-romer.se gör när en besökare väljer bil. Långsamt och artigt:
en fråga i taget med paus. Resultat: <ut>/britax.json i samma kompakta format som Joies listor.
"""
import html
import json
import pathlib
import re
import sys
import time
import urllib.parse
import urllib.request

UT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "bilistor")
UT.mkdir(parents=True, exist_ok=True)
SAJT = "https://www.britax-romer.se"
API = SAJT + "/on/demandware.store/Sites-Britax-EU-Site/sv_SE/FitFinder-SubmitForm"
BASER = [{"bas": "Britax Römer Vario Base 5Z", "pid": "1087",
          "kalla": SAJT + "/bilbarnstolar/baby/vario-base-5z/1087.html#fitfinder"},
         # Bakåtvända bilbarnstolar för småbarn
         {"bas": "Britax Römer Max-Safe Pro", "pid": "1754", "typ": "bilbarnstol",
          "kalla": SAJT + "/bilbarnstolar/smabarn/max-safe-pro/1754.html#fitfinder"},
         {"bas": "Britax Römer Dualfix Pro M", "pid": "1084", "typ": "bilbarnstol",
          "kalla": SAJT + "/bilbarnstolar/smabarn/dualfix-pro-m/1084.html#fitfinder"},
         {"bas": "Britax Römer Dualfix 5Z", "pid": "3047", "typ": "bilbarnstol",
          "kalla": SAJT + "/bilbarnstolar/smabarn/dualfix-5z/3047.html#fitfinder"},
         {"bas": "Britax Römer Dualfix M Plus", "pid": "9234", "typ": "bilbarnstol",
          "kalla": SAJT + "/bilbarnstolar/smabarn/dualfix-m-plus/9234.html#fitfinder"},
         {"bas": "Britax Römer Swingfix M Plus", "pid": "9237", "typ": "bilbarnstol",
          "kalla": SAJT + "/bilbarnstolar/smabarn/swingfix-m-plus/9237.html#fitfinder"},
         {"bas": "Britax Römer Swivel Grow Max Air", "pid": "9258", "typ": "bilbarnstol",
          "kalla": SAJT + "/bilbarnstolar/baby/swivel-grow-max-air/9258.html#fitfinder"},
         {"bas": "Britax Römer Swivel 2", "pid": "9252", "typ": "bilbarnstol",
          "kalla": SAJT + "/bilbarnstolar/smabarn/swivel-2/9252.html#fitfinder"},
         {"bas": "Britax Römer Safe-Way M", "pid": "1755", "typ": "bilbarnstol",
          "kalla": SAJT + "/bilbarnstolar/smabarn/safe-way-m/1755.html#fitfinder"}]
PAUS = 0.35
HDR = {"User-Agent": "Mozilla/5.0 (passar-det bilistor; kontakt via github.com/oforsberg00-ship-it)",
       "X-Requested-With": "XMLHttpRequest", "Accept": "application/json, text/html"}


def hamta(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=HDR)
            with urllib.request.urlopen(req, timeout=40) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            if i == tries - 1:
                raise
            print("försöker igen:", url[-80:], e)
            time.sleep(3 * (i + 1))


def fraga(**p):
    time.sleep(PAUS)
    return json.loads(hamta(API + "?" + urllib.parse.urlencode(p)))


def alternativ(data):
    """Svaret på getModels/getTypeYears innehåller en lista med värde och text (formatet kan variera)."""
    hittat = []

    def gå(x):
        if isinstance(x, dict):
            v = x.get("value") or x.get("id") or x.get("ID")
            t = x.get("label") or x.get("text") or x.get("name") or x.get("displayValue")
            if v and t:
                hittat.append((str(v), str(t)))
            for y in x.values():
                gå(y)
        elif isinstance(x, list):
            for y in x:
                gå(y)
        elif isinstance(x, str) and "<option" in x:
            for v, t in re.findall(r'<option[^>]*value="([^"]+)"[^>]*>([^<]+)', x):
                hittat.append((html.unescape(v), html.unescape(t).strip()))
    gå(data)
    sedda, ut = set(), []
    for v, t in hittat:
        if v not in sedda:
            sedda.add(v)
            ut.append((v, t))
    return ut


def marke_namn(t):
    t = t.strip()
    special = {"VW": "Volkswagen", "MERCEDES": "Mercedes-Benz", "OPEL / VAUXHALL": "Opel", "CITROEN": "Citroën",
               "DS Automobiles": "DS", "BMW": "BMW", "MG": "MG", "BYD": "BYD", "NIO": "NIO", "KIA": "Kia",
               "SEAT": "Seat", "SKODA": "Skoda", "MINI": "Mini", "LYNK & CO": "Lynk & Co", "SAIC MAXUS": "Maxus", "SSANGYONG": "SsangYong",
               "MERCEDES-MAYBACH": "Mercedes-Maybach", "ROLLS ROYCE": "Rolls-Royce"}
    return special.get(t, " ".join(w.capitalize() if len(w) > 2 else w for w in t.split()))


def ar(text):
    y = re.findall(r"(?:19|20)\d\d", text)
    return (int(y[0]) if y else None), (int(y[1]) if len(y) > 1 else None)


def main():
    sida = hamta(SAJT + "/fitfinder")
    sel = re.search(r'name="dwfrm_fitfinder_yourCar_brand".*?</select>', sida, re.S)
    marken = [(html.unescape(v), html.unescape(t).strip()) for v, t in
              re.findall(r'<option[^>]*value="([^"]+)"[^>]*>([^<]+)', sel.group(0))] if sel else []
    print("märken:", len(marken))
    if not marken:
        sys.exit("hittade inga märken")
    bilar = []  # (märke, modelltext, typtext, typvärde, modellvärde, märkesvärde)
    for mv, mt in marken:
        if not mv or mt.strip().lower() == "make":
            continue
        try:
            modeller = alternativ(fraga(dwfrm_fitfinder_yourCar_getModels="get models", dwfrm_fitfinder_yourCar_brand=mv))
        except Exception as e:  # noqa: BLE001
            print("modeller misslyckades", mv, e)
            continue
        for modv, modt in modeller:
            try:
                typer = alternativ(fraga(dwfrm_fitfinder_yourCar_getTypeYears="get type/years",
                                         dwfrm_fitfinder_yourCar_model=modv, dwfrm_fitfinder_yourCar_brand=mv))
            except Exception as e:  # noqa: BLE001
                print("typer misslyckades", modv, e)
                continue
            for tv, tt in typer:
                bilar.append((marke_namn(mt), modt, tt, tv, modv, mv))
        print(mt, "klart, totalt", len(bilar))
    resultat = {"hamtad": time.strftime("%Y-%m-%d"), "baser": {}}
    for B in BASER:
        rader = []
        for marke, modt, tt, tv, modv, mv in bilar:
            try:
                d = fraga(dwfrm_fitfinder_show="show", dwfrm_fitfinder_pid=B["pid"], dwfrm_fitfinder_yourCar_brand=mv,
                          dwfrm_fitfinder_yourCar_model=modv, dwfrm_fitfinder_yourCar_typeyear=tv).get("data") or {}
            except Exception as e:  # noqa: BLE001
                print("resultat misslyckades", tv, e)
                continue
            platser = sorted({int(s["seat"]) for s in d.get("seattests") or [] if str(s.get("seat", "")).isdigit()})
            kommentar = "; ".join(sorted({str(t).strip() for s in d.get("seattests") or [] if s.get("comments")
                                          for t in (s["comments"].values() if isinstance(s["comments"], dict) else [s["comments"]])}))
            fran, till = ar(tt)
            # "XC60, SUV" -> "XC60 SUV". Generationen väljs med årsmodellen.
            modell = re.sub(r"\s+", " ", modt.replace(",", " ")).strip()
            rader.append([marke, modell, fran, till, platser, 0] + ([kommentar] if kommentar else []))
        resultat["baser"][B["bas"]] = {"marke": "Britax Römer", "kalla": B["kalla"], "bilar": rader,
                                      **({"typ": B["typ"]} if B.get("typ") else {})}
        print(B["bas"], len(rader), "bilar,", sum(1 for r in rader if r[4]), "med godkända platser")
    (UT / "britax.json").write_text(json.dumps(resultat, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
