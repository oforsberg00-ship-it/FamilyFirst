"""Bevakar källorna bakom passformen och faktarutorna.

Hämtar varje källa (adapterlistor i site/compat.json, faktarutornas källor i data/specs.json och
återkallelserna i site/index.html), räknar ett fingeravtryck och jämför med förra körningen.

- PDF: fingeravtryck av hela filen.
- Webbsida: fingeravtryck av siffrorna med enhet (cm, kg, mm, månader, år) och raderna med
  modellnamn i texten. Då slår bevakningen larm när mått, vikter eller listor ändras, men inte
  när en kampanjbanner byts.

Läser och skriver kallor.json (förra körningens läge). Skriver rapport.md med det som ändrats.
Avslutar med kod 0 även när något ändrats; arbetsflödet läser rapporten.
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

ROT = pathlib.Path(__file__).resolve().parent.parent
LAGE = pathlib.Path("kallor.json")
RAPPORT = pathlib.Path("rapport.md")
HDR = {"User-Agent": "Mozilla/5.0 (Oobilo källbevakning; github.com/oforsberg00-ship-it/FamilyFirst)",
       "Accept-Language": "sv,en;q=0.8"}


def kallor() -> dict[str, str]:
    """url -> vad källan används till."""
    ut: dict[str, str] = {}
    for r in json.loads((ROT / "site/compat.json").read_text(encoding="utf-8")):
        if r.get("u"):
            ut.setdefault(r["u"], f"Adapterlista: {r.get('v', '')}")
    for n, s in json.loads((ROT / "data/specs.json").read_text(encoding="utf-8"))["produkter"].items():
        if s.get("kalla"):
            ut.setdefault(s["kalla"], f"Faktaruta: {n}")
    index = (ROT / "site/index.html").read_text(encoding="utf-8")
    m = re.search(r"/\*RECALLS\*/(.*?)/\*/RECALLS\*/", index, re.S)
    for r in json.loads(m.group(1)) if m else []:
        ut.setdefault(r[3], f"Återkallelse: {r[1]}")
    return ut


class Text(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.delar: list[str] = []
        self.hoppa = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "svg"):
            self.hoppa += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "svg") and self.hoppa:
            self.hoppa -= 1

    def handle_data(self, data):
        if not self.hoppa and data.strip():
            self.delar.append(data.strip())


ENHET = re.compile(r"\d+(?:[.,]\d+)?\s*(?:[-–x×]\s*\d+(?:[.,]\d+)?\s*)?(?:cm|kg|mm|mån|months?|år|years?|lbs?)\b", re.I)


def fingeravtryck(url: str, data: bytes, typ: str) -> str:
    if "pdf" in typ or url.lower().split("?")[0].endswith(".pdf"):
        return "pdf:" + hashlib.sha256(data).hexdigest()
    p = Text()
    try:
        p.feed(data.decode("utf-8", "replace"))
    except Exception:
        pass
    text = " ".join(p.delar)
    fakta = sorted(set(re.sub(r"\s+", " ", x.lower()) for x in ENHET.findall(text)))
    return "txt:" + hashlib.sha256("\n".join(fakta).encode()).hexdigest() + f":{len(fakta)}"


def hamta(url: str) -> tuple[str, dict]:
    for forsok in range(2):
        try:
            req = urllib.request.Request(url, headers=HDR)
            with urllib.request.urlopen(req, timeout=40) as svar:
                data = svar.read(30_000_000)
                return url, {"status": svar.status, "fp": fingeravtryck(url, data, svar.headers.get("Content-Type", ""))}
        except urllib.error.HTTPError as fel:
            if forsok:
                return url, {"status": fel.code}
        except Exception as fel:
            if forsok:
                return url, {"status": 0, "fel": type(fel).__name__}
        time.sleep(3)
    return url, {"status": 0}


def main() -> None:
    k = kallor()
    forra = json.loads(LAGE.read_text(encoding="utf-8")) if LAGE.exists() else {}
    with ThreadPoolExecutor(8) as pool:
        nu = dict(pool.map(hamta, sorted(k)))
    idag = time.strftime("%Y-%m-%d")
    andrade, borta, nya_fel = [], [], []
    lage = {}
    for url, r in nu.items():
        gammal = forra.get(url, {})
        post = {**gammal, "status": r["status"], "kontrollerad": idag, "anvands": k[url]}
        if r.get("fp"):
            if gammal.get("fp") and gammal["fp"] != r["fp"]:
                andrade.append(url)
                post["andrad"] = idag
            post["fp"] = r["fp"]
        elif gammal.get("status") == 200:
            (borta if r["status"] in (404, 410) else nya_fel).append(url)
        lage[url] = post
    LAGE.write_text(json.dumps(lage, ensure_ascii=False, indent=1), encoding="utf-8")

    rad = lambda u: f"- [{k[u]}]({u})"
    delar = []
    if andrade:
        delar.append("## Innehållet har ändrats\nKontrollera att våra uppgifter fortfarande stämmer.\n" + "\n".join(map(rad, andrade)))
    if borta:
        delar.append("## Sidan finns inte längre (404)\nByt källa eller ta bort uppgiften.\n" + "\n".join(map(rad, borta)))
    if nya_fel:
        delar.append("## Gick inte att hämta i dag (fungerade förra gången)\nOfta tillfälligt.\n" + "\n".join(map(rad, nya_fel)))
    ok = sum(1 for r in nu.values() if r.get("fp"))
    sammanf = f"{len(k)} källor kontrollerade {idag}. {ok} gick att läsa, övriga blockerar automatisk hämtning."
    RAPPORT.write_text((f"{sammanf}\n\n" + "\n\n".join(delar)) if delar else "", encoding="utf-8")
    print(sammanf, f"Ändrade: {len(andrade)}, borta: {len(borta)}, fel: {len(nya_fel)}")


if __name__ == "__main__":
    sys.exit(main())
