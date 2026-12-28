"""Packar och packar upp bilar.json.

Uppackat (det alla skript arbetar med):  baser[bas]["bilar"] = [[märke, modell, från, till, platser, golvfack, (anmärkning)], ...]
Packat (det som publiceras):             bilar = [[märke, modell, från, till], ...]  (varje bil en gång)
                                         baser[bas]["rader"] = [[bilindex, platser, golvfack, (anmärkning)], ...]
Maxi-Cosi listar samma 2 000 bilar för ett 50-tal baser, så packningen gör filen ungefär tio gånger mindre.
"""
import re

# Bilar som inte säljs i Sverige och interna testbilar. Recaro skriver chassikoder inom parentes, så de räknas inte.
ANNAN_MARKNAD = re.compile(r"\(\s*(NA|US|CN|China|JDM|JP|LADM|MX|CIS|RU|SA|ZA|ME|GCC|AS|UK|Test Vehicle|Test Series)\s*\)")
# Gamla Cabriofix och Cabriofix i-Size är två olika babyskydd med olika baser.
GAMLA_CABRIOFIX = "Maxi-Cosi Cabriofix"
NYA_CABRIOFIX = "Maxi-Cosi Cabriofix i-Size"
# Cybex skickar fotnoter som nummer. Texterna står i samma tjänst (fältet footnotes).
CYBEX_NOT = {
    "129664": "bilbarnstolen kan inte vridas i den här bilen",
    "129667": "godkänd för längd upp till 1,35 m",
    "129668": "bilen har förvaringsfack i golvet, läs bilens instruktionsbok om stödben",
    "129670": "bilsätets branta ryggstöd kan göra det mindre bekvämt för barnet",
    "129671": "den övre remmen måste lossas innan stolen lutas bakåt, och fästas igen innan ni kör",
    "166590": "hatthyllan måste tas bort för att den övre remmen ska få plats",
}


def cybex_not(text: str) -> str:
    return "; ".join(CYBEX_NOT.get(x.strip(), "läs villkoret hos Cybex") if x.strip().isdigit() else x.strip() for x in str(text).split(";"))


def rensa(d: dict) -> dict:
    """Tar bort rader som inte gäller här och skiljer på babyskydd som bara liknar varandra i namnet."""
    for v in d.get("baser", {}).values():
        if v.get("bilar"):
            v["bilar"] = [r for r in v["bilar"]
                          if not (r[2] and r[3] and r[3] < r[2])
                          and (v.get("marke") == "Recaro" or not ANNAN_MARKNAD.search(r[1]))]
            for r in v["bilar"]:
                # Joie och Nuna: "SB!" efter modellen betyder förvaringsfack i golvet, fråga bilens tillverkare. Det är en varning, ingen modell.
                if "SB!" in r[1]:
                    r[1] = re.sub(r"\s*SB!\s*", " ", r[1]).strip()
                    if len(r) > 5:
                        r[5] = 1
                    else:
                        r.append(1)
                if v.get("marke") == "Cybex" and len(r) > 6 and r[6]:
                    r[6] = cybex_not(r[6])
    skydd = d.get("skydd", {})
    alla = sorted(set(skydd.get(NYA_CABRIOFIX, [])) | set(skydd.get(GAMLA_CABRIOFIX, [])))
    if alla:
        skydd[NYA_CABRIOFIX] = [b for b in alla if "i-size" in b.lower()]
        skydd[GAMLA_CABRIOFIX] = [b for b in alla if "i-size" not in b.lower()]
    return d


def packa(d: dict) -> dict:
    bilar, index = [], {}
    ut = {k: v for k, v in d.items() if k not in ("baser", "bilar")}
    ut["baser"] = {}
    for bas, v in d.get("baser", {}).items():
        rader = []
        for r in v.get("bilar", []):
            k = (r[0], r[1], r[2], r[3])
            if k not in index:
                index[k] = len(bilar)
                bilar.append(list(k))
            rader.append([index[k], r[4], r[5] if len(r) > 5 else 0] + ([r[6]] if len(r) > 6 and r[6] else []))
        ut["baser"][bas] = {kk: vv for kk, vv in v.items() if kk != "bilar"} | {"rader": rader}
    ut["bilar"] = bilar
    return ut


def packa_upp(d: dict) -> dict:
    if "bilar" not in d:  # redan uppackad (äldre format)
        return d
    bilar = d["bilar"]
    ut = {k: v for k, v in d.items() if k not in ("baser", "bilar")}
    ut["baser"] = {}
    for bas, v in d.get("baser", {}).items():
        ut["baser"][bas] = {kk: vv for kk, vv in v.items() if kk != "rader"} | {
            "bilar": [bilar[r[0]] + r[1:] for r in v.get("rader", [])]}
    return ut
