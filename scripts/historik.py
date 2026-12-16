"""Bygger upp en historik över Tradera-annonserna, en ögonblicksbild per körning.

Läser site/data.json (aktiva annonser just nu) och katalogen med historik (standard: ./historik,
som i GitHub Actions är grenen "historik"). Skriver:

  aktiva.json              alla annonser som syns just nu, med första och senaste observation
  avslutade/ÅÅÅÅ-MM.jsonl  annonser som har försvunnit, med trolig utgång och slutpris
  korningar.jsonl          en rad per körning: tid och antal annonser (visar luckor i insamlingen)
  statistik.json           sammanställning per modell och kategori (se README_HISTORIK.md)

Inga säljarnamn eller andra personuppgifter sparas.

Utgången för en annons som försvinner är en bedömning, eftersom sökningen bara visar aktiva annonser:
  såld_auktion     sluttiden har passerat och annonsen hade bud: slutpris = högsta bud vi såg
  osåld            sluttiden har passerat utan bud
  såld_köp_nu      försvann före sluttiden och hade Köp nu-pris: troligen köpt för det priset
  borttagen        försvann före sluttiden utan Köp nu-pris (såld utanför Tradera eller borttagen)
"""
import re
import json
import os
import statistics as st
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HIST = Path(os.environ.get("HISTORIK_DIR", ROOT / "historik"))
MARGINAL = timedelta(minutes=90)   # sluttiden räknas som passerad med lite marginal för glesa körningar


def tid(s):
    if not s:
        return None
    try:
        t = datetime.fromisoformat(str(s).replace("Z", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def iso(t):
    return t.astimezone(timezone.utc).isoformat(timespec="seconds")


def last(path, default):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def utgang(a, borta):
    slut = tid(a.get("slut"))
    if slut and slut <= borta + MARGINAL:
        return ("såld_auktion", a.get("hogsta_bud")) if a.get("bud", 0) > 0 else ("osåld", None)
    if a.get("kop_nu"):
        return "såld_köp_nu", a["kop_nu"]
    return "borttagen", None


def median(v):
    v = [x for x in v if isinstance(x, (int, float)) and x > 0]
    return round(st.median(v)) if v else None


def sammanstall(alla_avslutade, aktiva, nu):
    def grupp():
        return {"aktiva": 0, "aktiva_pris": [], "avslutade": 0, "salda": 0, "slutpris": [], "dagar_till_salj": [],
                "utrop": [], "minst": 0}
    per = defaultdict(grupp)
    for a in aktiva.values():
        for nyckel in nycklar(a):
            g = per[nyckel]
            g["aktiva"] += 1
            # För modellerna räknas bara fast pris (köp nu). Ett pågående auktionsbud säger lite om vad vagnen är värd.
            modell = nyckel.startswith(("vagn:", "babyskydd:"))
            pris = a.get("kop_nu") if modell else a.get("pris")
            if modell and pris and pris < MINPRIS[nyckel.split(":")[0]]:
                pris = None  # orimligt lågt för en hel vagn eller ett helt babyskydd
            g["aktiva_pris"].append(pris)
    for a in alla_avslutade:
        for nyckel in nycklar(a):
            g = per[nyckel]
            g["avslutade"] += 1
            g["utrop"].append(a.get("forsta_pris"))
            if a["utgang"] in ("såld_auktion", "såld_köp_nu"):
                g["salda"] += 1
                g["slutpris"].append(a.get("slutpris"))
                if a.get("slutpris_minst"):
                    g["minst"] += 1
                start, slut = tid(a.get("forst_sedd")), tid(a.get("borta"))
                if start and slut:
                    g["dagar_till_salj"].append((slut - start).total_seconds() / 86400)
    ut = {}
    for nyckel, g in sorted(per.items()):
        ut[nyckel] = {
            "aktiva_nu": g["aktiva"],
            "median_pris_aktiva": median(g["aktiva_pris"]),
            "antal_priser_aktiva": sum(1 for x in g["aktiva_pris"] if isinstance(x, (int, float)) and x > 0),
            "avslutade": g["avslutade"],
            "salda": g["salda"],
            "andel_salda": round(g["salda"] / g["avslutade"], 2) if g["avslutade"] else None,
            "median_slutpris": median(g["slutpris"]),
            "slutpriser_som_ar_minstvarden": g["minst"],
            "median_utropspris": median(g["utrop"]),
            "median_dagar_till_salj": round(st.median(g["dagar_till_salj"]), 1) if g["dagar_till_salj"] else None,
        }
    return {"uppdaterad": iso(nu), "aktiva_totalt": len(aktiva), "avslutade_totalt": len(alla_avslutade),
            "per_grupp": ut}


DEL = re.compile(r"\bdelar\b|\bdel\b|hjul|däck|fälg|chassi|\bram\b|sufflett|solskydd|solsk|bricka|tray|\bsele|selar|"
                 r"remmar|clips|navkaps|handtag|grepp|fotstöd|liggdel|sittdel|tyg|stoff|vegg|överdrag|klädsel|adapter|"
                 r"regnskydd|myggnät|åkpåse|kapell|madrass|insats|\bbas\b|\bbase\b|textil|reservdel|spare|parts|"
                 r"cover|canopy|wheel|bumper|bygel|korg|varukorg|mugghållare|parasoll|vantar|vante|muff|fotsack|organiser", re.I)
HEL = re.compile(r"komplett (barn)?vagn|full set|\bmed (liggdel|sittdel|babylift|babyskydd|bas|adapter|tillbehör)|"
                 r"\binkl|paket|\bduo\b|kombi|syskonvagn|sittvagn|stroller\b(?! (tray|bricka|clips))", re.I)
MINPRIS = {"vagn": 400, "babyskydd": 150}


def hel_produkt(a) -> bool:
    """Grov koll av att annonsen gäller en hel vagn eller ett helt babyskydd, inte delar eller tillbehör."""
    rubrik = a.get("rubrik") or ""
    if (a.get("under") or "").lower() == "delar":
        return False
    if re.search(r"\bför (barn)?vagn|till (barn)?vagn", rubrik, re.I):
        return False
    return not DEL.search(rubrik) or bool(HEL.search(rubrik))


def nycklar(a):
    k = [f"kategori:{a.get('sektion') or 'övrigt'}"]
    # Priser per modell räknas bara på hela vagnar och babyskydd, inte på delar och tillbehör till dem.
    if a.get("vagn"):
        k.append(f"vagn:{a['vagn']}" if a.get("sektion") == "vagnar" and hel_produkt(a) else f"tillbehor_vagn:{a['vagn']}")
    if a.get("skydd"):
        k.append(f"babyskydd:{a['skydd']}" if a.get("sektion") == "babyskydd" and hel_produkt(a) else f"tillbehor_babyskydd:{a['skydd']}")
    return k


def main():
    data_fil = ROOT / "site" / "data.json"
    if not data_fil.exists():
        sys.exit("Saknar site/data.json – kör fetch_tradera.py först.")
    data = json.loads(data_fil.read_text(encoding="utf-8"))
    nu = tid(data.get("updated")) or datetime.now(timezone.utc)
    HIST.mkdir(parents=True, exist_ok=True)
    (HIST / "avslutade").mkdir(exist_ok=True)
    aktiva = last(HIST / "aktiva.json", {})

    synliga = {}
    for l in data.get("listings", []):
        if l.get("id") is None:
            continue
        i = str(l["id"])
        pris = l.get("price")
        a = aktiva.get(i) or {
            "id": l["id"], "forst_sedd": iso(nu), "forsta_pris": pris, "rubrik": l.get("title"),
            "sektion": l.get("section"), "under": l.get("sub"), "vagn": l.get("vagn"), "skydd": l.get("skydd"),
            "skick": l.get("condition"), "url": l.get("url"), "prisandringar": 0,
        }
        if a.get("pris") is not None and pris is not None and pris != a["pris"] and not l.get("bids"):
            a["prisandringar"] = a.get("prisandringar", 0) + 1
        a.update({"senast_sedd": iso(nu), "pris": pris, "kop_nu": l.get("buyNow"), "bud": l.get("bids") or 0,
                  "slut": l.get("endDate")})
        if l.get("bids"):
            a["hogsta_bud"] = max(a.get("hogsta_bud") or 0, pris or 0)
        for extra in ("ort", "typ"):
            if l.get(extra):
                a[extra] = l[extra]
        synliga[i] = a

    nya_avslutade = []
    for i, a in aktiva.items():
        if i not in synliga:
            # Försvann mellan förra och den här körningen: räkna med mittpunkten som tidpunkt.
            senast = tid(a.get("senast_sedd")) or nu
            borta = senast + (nu - senast) / 2
            utg, slutpris = utgang(a, borta)
            post = {**a, "borta": iso(borta), "utgang": utg, "slutpris": slutpris}
            slut = tid(a.get("slut"))
            if utg == "såld_auktion" and slut and senast < slut - timedelta(hours=1):
                # Vi såg inte auktionen den sista timmen: det riktiga slutpriset är troligen högre.
                post["slutpris_minst"] = True
            nya_avslutade.append(post)

    for a in nya_avslutade:
        fil = HIST / "avslutade" / f"{a['borta'][:7]}.jsonl"
        with fil.open("a", encoding="utf-8") as f:
            f.write(json.dumps(a, ensure_ascii=False) + "\n")

    (HIST / "aktiva.json").write_text(json.dumps(synliga, ensure_ascii=False), encoding="utf-8")
    with (HIST / "korningar.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps({"tid": iso(nu), "aktiva": len(synliga), "nya": len(set(synliga) - set(aktiva)),
                            "avslutade": len(nya_avslutade)}) + "\n")

    alla = []
    for fil in sorted((HIST / "avslutade").glob("*.jsonl")):
        alla += [json.loads(r) for r in fil.read_text(encoding="utf-8").splitlines() if r.strip()]
    (HIST / "statistik.json").write_text(json.dumps(sammanstall(alla, synliga, nu), ensure_ascii=False, indent=1),
                                         encoding="utf-8")
    print(f"Historik: {len(synliga)} aktiva, {len(set(synliga) - set(aktiva))} nya, "
          f"{len(nya_avslutade)} avslutade nu, {len(alla)} avslutade totalt")


if __name__ == "__main__":
    main()
