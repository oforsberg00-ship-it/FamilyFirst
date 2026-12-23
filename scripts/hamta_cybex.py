"""Hämtar Cybex egen "Kompatibilitet med bil" (samma tjänst som rutan på cybex-online.com använder).

Per stol: kompatibiliteter (t.ex. "Cloud T i-Size + Base T i-Size") -> biltillverkare -> modeller med
årsmodeller och godkända platser. Tjänsten svarar på svenska (sv_se). En fråga i taget med paus.
Resultat: <ut>/cybex.json med "baser" och "skydd" (vårt babyskydd -> baser).
"""
import json
import pathlib
import re
import sys
import time
import urllib.request

UT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "bilistor")
UT.mkdir(parents=True, exist_ok=True)
API = "https://pim.goodbabyprod.com/car-compatibility/api/"
SPRAK = "sv_se"
PAUS = 0.3
HDR = {"User-Agent": "Mozilla/5.0 (passar-det bilistor; kontakt via github.com/oforsberg00-ship-it)",
       "Accept": "application/json"}
# Produktkod (från Cybex produktsidor) -> typ och vårt namn på babyskyddet (None = bilbarnstol)
STOLAR = {
    "CS_PL_Cloud_T_i-Size_EN": ("babyskydd", "Cybex Cloud T"),
    "CS_GO_Cloud_G_i-Size_EN": ("babyskydd", "Cybex Cloud G"),
    "CS_GO_Base_G_EN": ("babyskydd", "Cybex Cloud G"),  # basens egna listor, vi tar bara Base G3 (se BARA)
    "cs-pl-cloud-s": ("babyskydd", None),
    "CS_PL_Sirona_T_i-Size_EN": ("bilbarnstol", None),
    "cs-go-sirona-g3": ("bilbarnstol", None),
    "cs-pl-sirona-s": ("bilbarnstol", None),
    "CS_PL_Anoris_T2_i-Size_EN": ("bilbarnstol", None),
    "cs-pl-anoris-s": ("bilbarnstol", None),
    "cs-go-pallas-g3": ("bilbarnstol", None),
}
# Cybex skriver på Base G3-sidan att basen passar Cloud G i-Size. Bilarna står på basens egen lista.
BARA = {"CS_GO_Base_G_EN": {"Base G3"}}
KALLA = "https://www.cybex-online.com/sv/se/bilbarnstolar/"
NORM = {"VW": "Volkswagen", "Mercedes": "Mercedes-Benz", "KIA": "Kia", "CHERY": "Chery", "Ssang Yong": "SsangYong",
        "DS Automobiles": "DS", "ZEEKR": "Zeekr", "Lynk Co": "Lynk & Co", "Lucid Motors": "Lucid"}


def hamta(sokvag):
    for i in range(3):
        try:
            time.sleep(PAUS)
            with urllib.request.urlopen(urllib.request.Request(API + sokvag, headers=HDR), timeout=40) as r:
                return json.loads(r.read().decode("utf-8") or "null")
        except Exception as e:  # noqa: BLE001
            if i == 2:
                print("misslyckades:", sokvag, e)
                return None
            time.sleep(3 * (i + 1))


def ar(text):
    y = [int(x) for x in re.findall(r"(?:19|20)\d\d", text or "")]
    if not y:
        return None, None
    return y[0], (y[1] if len(y) > 1 else None)


def main():
    baser, skydd = {}, {}
    for kod, (typ, vart) in STOLAR.items():
        for k in hamta(f"compatibilities/{SPRAK}/{kod}") or []:
            if kod in BARA and k["name"].strip() not in BARA[kod]:
                continue
            namn = "Cybex " + k["name"].strip()
            post = {"marke": "Cybex", "kalla": KALLA, "bilar": []}
            if typ == "bilbarnstol":
                post["typ"] = "bilbarnstol"
            for m in hamta(f"manufacturers/{k['id']}") or []:
                mk = NORM.get(m["name"], m["name"])
                if mk in ("Gerrys Car", "Sm"):  # testmärken i Cybex databas, inga riktiga bilar
                    continue
                d = hamta(f"tests/{SPRAK}/{k['id']}/{m['id']}") or {}
                for t in d.get("typelist", []):
                    fran, till = ar(t.get("year"))
                    platser = sorted({int(p) for p in t.get("position", []) if str(p).isdigit()})
                    if not fran or not platser:
                        continue
                    anm = "; ".join(str(n.get("text", n)) if isinstance(n, dict) else str(n) for n in t.get("note", []) or [])
                    post["bilar"].append([mk, t["model"].strip(), fran, till, platser, 0] + ([anm] if anm else []))
            print(namn, len(post["bilar"]), "bilar")
            if post["bilar"]:
                baser[namn] = post
                if vart:
                    skydd.setdefault(vart, []).append(namn)
    (UT / "cybex.json").write_text(json.dumps({"hamtad": time.strftime("%Y-%m-%d"), "baser": baser, "skydd": skydd},
                                              ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
