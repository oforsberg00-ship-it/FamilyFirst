"""Anmäler sajtens sidor till Bing och andra sökmotorer via IndexNow. Körs efter publicering när
commit-meddelandet innehåller [indexnow], alltså bara när många sidor faktiskt har ändrats."""
import json
import re
import urllib.request
from pathlib import Path

NYCKEL = "3334deec7e516b48666f4dcbaa203ae8"
karta = (Path(__file__).resolve().parent.parent / "site/sitemap.xml").read_text(encoding="utf-8")
adresser = re.findall(r"<loc>(.*?)</loc>", karta)
for i in range(0, len(adresser), 10000):
    data = json.dumps({"host": "oobilo.se", "key": NYCKEL, "keyLocation": f"https://oobilo.se/{NYCKEL}.txt",
                       "urlList": adresser[i:i + 10000]}).encode()
    r = urllib.request.Request("https://api.indexnow.org/indexnow", data=data,
                               headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(r, timeout=60) as svar:
        print("IndexNow:", svar.status, len(adresser[i:i + 10000]), "sidor")
