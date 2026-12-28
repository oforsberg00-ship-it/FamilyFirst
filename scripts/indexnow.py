"""Anmäler sajtens sidor till Bing och andra sökmotorer via IndexNow. Körs efter publicering när
commit-meddelandet innehåller [indexnow], alltså bara när många sidor faktiskt har ändrats."""
import json
import re
import urllib.error
import urllib.request

NYCKEL = "3334deec7e516b48666f4dcbaa203ae8"
HUVUD = {"Content-Type": "application/json; charset=utf-8", "User-Agent": "Mozilla/5.0 (compatible; Oobilo/1.0; +https://oobilo.se/)"}


def hamta(adress: str) -> str:
    with urllib.request.urlopen(urllib.request.Request(adress, headers=HUVUD), timeout=60) as svar:
        return svar.read().decode("utf-8")


assert hamta(f"https://oobilo.se/{NYCKEL}.txt").strip() == NYCKEL, "nyckelfilen ligger inte ute"
adresser = re.findall(r"<loc>(.*?)</loc>", hamta("https://oobilo.se/sitemap.xml"))
klart = False
for mal in ("https://api.indexnow.org/indexnow", "https://www.bing.com/indexnow"):
    data = json.dumps({"host": "oobilo.se", "key": NYCKEL, "keyLocation": f"https://oobilo.se/{NYCKEL}.txt",
                       "urlList": adresser[:10000]}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(mal, data=data, headers=HUVUD), timeout=60) as svar:
            print("IndexNow:", mal, svar.status, len(adresser), "sidor")
            klart = True
            break
    except urllib.error.HTTPError as fel:
        print("IndexNow:", mal, fel.code, fel.read()[:300])
if not klart:
    raise SystemExit(1)
