"""Packar och packar upp bilar.json.

Uppackat (det alla skript arbetar med):  baser[bas]["bilar"] = [[märke, modell, från, till, platser, golvfack, (anmärkning)], ...]
Packat (det som publiceras):             bilar = [[märke, modell, från, till], ...]  (varje bil en gång)
                                         baser[bas]["rader"] = [[bilindex, platser, golvfack, (anmärkning)], ...]
Maxi-Cosi listar samma 2 000 bilar för ett 50-tal baser, så packningen gör filen ungefär tio gånger mindre.
"""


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
