"""Bygger en statisk sida per kombination av vagn och babyskydd, så att de kan hittas på Google.

Läser site/compat.json och anmärkningarna (NOTES) i site/index.html och skriver:
  site/passar/index.html                       översikt över alla vagnar och babyskydd
  site/passar/<vagn>/index.html                vilka babyskydd passar vagnen
  site/passar/<vagn>/<babyskydd>/index.html    passar babyskyddet på vagnen
  site/babyskydd/<babyskydd>/index.html        vilka vagnar passar babyskyddet
  site/sitemap.xml och site/robots.txt

Körs i GitHub Actions före publicering. Adressen till sajten kan ändras med SITE_URL.
"""
import html
import json
import os
import re
import shutil
import unicodedata
from collections import OrderedDict
from datetime import date
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guide_innehall as G  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"
BASE = os.environ.get("SITE_URL", "https://oobilo.se/").rstrip("/") + "/"
NAMN = "Oobilo"
KONTROLLERAT = "december 2026"

D = json.loads((SITE / "compat.json").read_text(encoding="utf-8"))
PROD = json.loads((SITE / "produkter.json").read_text(encoding="utf-8"))
_ls = SITE / "lankstatus.json"
_dj = SITE / "data.json"
ANNONSER = json.loads(_dj.read_text(encoding="utf-8")).get("listings", []) if _dj.exists() else []
SEKT = {"vagn": "vagnar", "skydd": "babyskydd", "adapter": "adaptrar"}


def exakt(t: str, n: str) -> list:
    """Bara annonser där exakt den modellen är igenkänd, i rätt kategori."""
    return [l for l in ANNONSER if l.get("section") == SEKT[t] and (l.get("skydd") if t == "skydd" else l.get("vagn")) == n]


def beg_knapp(t: str, n: str, prim: bool) -> str:
    from urllib.parse import quote
    L = exakt(t, n)
    if not L:
        return ""
    pr = sorted(x["price"] for x in L if x.get("price"))
    fran = f', från {pr[0]:,} kr'.replace(",", " ") if pr else ""
    lbl = "Se begagnade adaptrar" if t == "adapter" else "Se begagnade"
    return f'<a class="btn{"" if prim else " ghost"}" href="{BASE}?beg={quote(t + "|" + n)}#salj">{lbl} ({len(L)}{fran})</a>'


def beg_lank(t: str, n: str) -> str:
    """Liten textlänk till begagnade annonser, för kompakta listor."""
    from urllib.parse import quote
    L = exakt(t, n)
    if not L:
        return ""
    pr = sorted(x["price"] for x in L if x.get("price"))
    fran = f' från {pr[0]:,} kr'.replace(",", " ") if pr else ""
    return f'<a href="{BASE}?beg={quote(t + "|" + n)}#salj">{len(L)} begagnade{fran}</a>'


def beg_text(t: str, n: str) -> str:
    if exakt(t, n):
        return ""
    vad = f"adapter till {e(n)}" if t == "adapter" else e(n)
    return f'<span class="kmeta">Ingen begagnad {vad} till salu just nu.</span>'


TRASIG = json.loads(_ls.read_text(encoding="utf-8")).get("trasiga", {}) if _ls.exists() else {}


def modell_sok(n: str) -> str:
    n = re.sub(r"^Stokke / Babyzen ", "Babyzen ", n)
    n = re.sub(r" / .*$", "", n)
    return re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", " ", n)).strip()


def beg_url(n: str) -> str:
    from urllib.parse import quote
    return "https://www.tradera.com/search?q=" + quote(modell_sok(n))


def ny_prod(typ: str, n: str):
    p = PROD.get(typ, {}).get(n)
    return p if p and p["u"] not in TRASIG else None


def prod_rad(typ: str, n: str) -> str:
    p = ny_prod(typ, n)
    t = "Barnvagn" if typ == "vagn" else "Babyskydd"
    info = (f'<p class="small">Säljs ny som {e(p["n"])}</p>' if p and re.sub(r"[^a-z0-9]", "", p["n"].lower()) != re.sub(r"[^a-z0-9]", "", n.lower())
            else "" if p else '<p class="small">Vi har inte hittat den ny i en svensk butik</p>')
    ny = f'<a class="btn" href="{e(p["u"])}" target="_blank" rel="sponsored noopener">Köp ny hos {e(butik(p["u"]))} ↗</a> ' if p else ""
    return (f'<div class="row"><b>{t}: {e(n)}</b></div>{info}<p>{ny}'
            f'<a class="btn ghost" href="{e(beg_url(n))}" target="_blank" rel="noopener">Begagnad på Tradera ↗</a></p>')
INDEX = (SITE / "index.html").read_text(encoding="utf-8")
NOTES = json.loads(re.search(r"/\*NOTES\*/(.*?)/\*/NOTES\*/", INDEX, re.S).group(1))
RECALLS = json.loads(re.search(r"/\*RECALLS\*/(.*?)/\*/RECALLS\*/", INDEX, re.S).group(1))


def aterkall_html(n: str) -> str:
    """Röd ruta för kända återkallelser som rör produkten."""
    return "".join(f'<div class="warn"><b>Återkallelse: {e(r[1])}.</b> {e(r[2])} '
                   f'<a href="{e(r[3])}" target="_blank" rel="noopener">Källa</a></div>'
                   for r in RECALLS if r[0] and n and re.search(r[0], n))

STATUS = {
    "Tillverkare": ("ok", "Tillverkarens egen lista"),
    "Återförsäljare – verifiera": ("mid", "Återförsäljarens uppgift, kontrollera med tillverkaren"),
    "Bara märke – verifiera modell": ("mid", "Tillverkaren anger bara märket, kontrollera modellen"),
}
BUTIKER = {"bonti.se": "Bonti", "jollyroom": "Jollyroom", "babyshop": "Babyshop", "babyv": "BabyV", "maxi-cosi": "Maxi-Cosi", "bugaboo": "Bugaboo", "cybex": "Cybex", "thule": "Thule", "stokke": "Stokke", "emmaljunga": "Emmaljunga",
           "silvercross": "Silver Cross", "joiebaby": "Joie",
           "uppababy": "UPPAbaby", "britax": "Britax Römer", "nunababy": "Nuna", "naturalbabyshower": "Natural Baby Shower", "mypram": "MyPram", "kindermaxx": "Kindermaxx", "samueljohnston": "Samuel Johnston", "myfavouritethingsshop": "My Favourite Things", "joolz": "Joolz", "elodiedetails": "Elodie", "hauck": "Hauck", "easywalker": "Easywalker", "kinderkraft": "Kinderkraft", "crescentbarnvagnar": "Crescent", "bumprider": "Bumprider"}


def s_rad(etikett: str, namn: str, meta: str, akt: str) -> str:
    return (f'<div class="srad"><div><small>{etikett}</small><b>{namn}</b>{f"<span>{meta}</span>" if meta else ""}</div>{akt}</div>')


def kop_rad(etikett: str, typ: str, n: str, tyst: bool = False) -> str:
    """En rad i köplistan: vagnen eller babyskyddet med en knapp."""
    p = ny_prod(typ, n)
    if p:
        lika = re.sub(r"[^a-z0-9]", "", p["n"].lower()) == re.sub(r"[^a-z0-9]", "", n.lower())
        return s_rad(etikett, e(n), "" if lika else "Säljs som " + e(p["n"]),
                     f'<a class="btn{" ghost" if tyst else ""}" href="{e(p["u"])}" target="_blank" rel="sponsored noopener">Köp hos {e(butik(p["u"]))} ↗</a>')
    beg = beg_knapp(typ, n, False)
    return s_rad(etikett, e(n), "Finns bara begagnad" if beg else "Vi har inte hittat den ny i butik", beg)


ORD_ADAPTER = ('<details class="ord"><summary>Vad är en adapter?</summary><p>En adapter är två små fästen som sätts på vagnens ram. '
               'Babyskyddet klickas sedan fast på dem, så att ni kan lyfta babyskyddet direkt från bilen till vagnen. '
               'Olika vagnar och babyskydd behöver olika adaptrar, därför är det viktigt att köpa rätt.</p></details>')


def slug(s: str) -> str:
    s = s.replace("+", " plus ").replace("&", " och ")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def marke(s: str) -> str:
    for m in ("Bébé Confort", "Silver Cross", "Britax Römer", "Baby Jogger"):
        if s.startswith(m.split(" ")[0]):
            return m
    return s.split(" ")[0]


def butik(u: str) -> str:
    host = re.sub(r"^https?://", "", u).split("/")[0]
    for k, v in BUTIKER.items():
        if k in host:
            return v
    return "återförsäljaren"


def anm(v: str, s: str) -> list[str]:
    return [t for vr, sr, t in NOTES if (not vr or re.search(vr, v)) and (not sr or re.search(sr, s))]


def generisk(s: str) -> bool:
    return bool(re.match(r"^(Alla |Modeller från)", s))


def sv_sort(x: str) -> str:
    return x.lower().replace("é", "e")


# Alla kombinationer med en källa. "Alla Cybex babyskydd" blir en sida per Cybex-babyskydd i databasen.
# "Modeller från ..." (bara märken) får ingen egen sida.
SKYDD = sorted({r["s"] for r in D if not generisk(r["s"])}, key=sv_sort)
PAR: "OrderedDict[tuple[str, str], dict]" = OrderedDict()
for r in D:
    if not generisk(r["s"]):
        PAR.setdefault((r["v"], r["s"]), r)
for r in D:
    m = re.match(r"^Alla (\S+) babyskydd$", r["s"])
    if m:
        for s in SKYDD:
            if marke(s) == m.group(1):
                PAR.setdefault((r["v"], s), r)

VAGNAR = sorted({v for v, _ in PAR}, key=sv_sort)
SKYDD_MED_PAR = sorted({s for _, s in PAR}, key=sv_sort)

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#0c1d1b);--alt:light-dark(#f3f8f7,#102624);--ink:light-dark(#12201e,#e8f0ee);
--soft:light-dark(#4d5e5b,#a9bbb7);--band:#12403c;--line:light-dark(#dfe7e5,#24403c);--acc:#ff6b4a;--accd:light-dark(#c4421f,#ff8c70);
--ok:light-dark(#1f7a4d,#5fd19b);--okbg:light-dark(#e3f4ea,#16382a);--warnbg:light-dark(#fff4e0,#3a2a10)}
*{box-sizing:border-box}html,body{margin:0}
body{background:var(--bg);color:var(--ink);font:17px/1.6 'DM Sans',Arial,sans-serif}
h1,h2,h3{font-family:Familjen Grotesk,'DM Sans',sans-serif;line-height:1.15;margin:0 0 12px}
h1{font-size:clamp(28px,4.5vw,42px)}h2{font-size:24px;margin-top:32px}
a{color:inherit}
header{background:var(--band);padding:12px max(5vw,16px)}
header .w{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}
.logo{font:800 22px Familjen Grotesk,sans-serif;color:#fff;text-decoration:none;display:flex;align-items:center;gap:10px}
header nav a{color:#cfe3de;text-decoration:none;padding:8px 12px;font-weight:500}
.w{max-width:860px;margin:0 auto}
main{padding:28px max(5vw,16px) 56px}
.crumbs{font-size:15px;color:var(--soft);margin-bottom:16px}.crumbs a{color:var(--soft)}
.answer{display:flex;gap:18px;align-items:center;background:var(--okbg);border-radius:20px;padding:22px;margin:18px 0}
.answer .mark{flex:none;width:64px;height:64px;border-radius:50%;background:var(--ok);display:grid;place-items:center}
.answer h2{margin:0 0 4px;font-size:28px}.answer p{margin:0}
.box{border:1px solid var(--line);border-radius:18px;padding:20px;margin:16px 0}
.row{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;font-size:18px}
.btn{display:inline-flex;align-items:center;gap:8px;min-height:52px;padding:0 22px;border-radius:14px;background:var(--acc);color:#fff;font-weight:700;text-decoration:none;margin-top:14px}
.btn.ghost{background:transparent;border:2px solid var(--line);color:var(--ink)}
.badge{display:inline-block;padding:2px 10px;border-radius:999px;font-size:14px;font-weight:700}
.badge.ok{background:var(--okbg);color:var(--ok)}.badge.mid{background:var(--warnbg);color:light-dark(#8a4b00,#ffc27a)}
.warn{background:var(--warnbg);border-radius:12px;padding:12px 14px;margin:8px 0}
.ftab{border-collapse:collapse;width:100%;margin:8px 0 12px}.ftab th,.ftab td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}.ftab th{width:42%;font-weight:600}
.tabwrap{overflow-x:auto}
.beg-sak summary{cursor:pointer}.beg-sak ul{margin:12px 0 0;padding-left:20px}.beg-sak li{margin:6px 0}
.small{font-size:15px;color:var(--soft)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:10px;padding:0;list-style:none}
.grid a{display:block;padding:12px 14px;border:1px solid var(--line);border-radius:12px;text-decoration:none;min-height:48px}
.grid a:hover{border-color:var(--acc)}
.grid small{display:block;color:var(--soft);font-size:14px}
.src{font-size:14px;color:var(--soft);margin:-4px 0 14px}.src a{color:var(--soft)}
.ingress{font-size:20px;color:var(--soft)}
ul.punkter{padding-left:22px}ul.punkter li{margin:8px 0}
.kort{display:block;padding:18px;border:1px solid var(--line);border-radius:16px;text-decoration:none;margin:12px 0}
.kort:hover{border-color:var(--acc)}.kort b{font:800 20px Familjen Grotesk,sans-serif;display:block;margin-bottom:4px}
.kort span{color:var(--soft)}
.faq h3{font-size:19px;margin:26px 0 6px}.faq p{margin:0 0 6px}
footer{background:var(--alt);padding:24px max(5vw,16px);font-size:15px;color:var(--soft)}
.kop{border:2px solid var(--band);border-radius:20px;padding:20px;margin:18px 0}
.kop h3{font-size:24px;margin:0 0 4px}
.krad{display:grid;grid-template-columns:auto minmax(0,1fr) auto;gap:6px 16px;align-items:center;padding:16px 0;border-top:1px solid var(--line)}
.knr{width:40px;height:40px;border-radius:50%;display:grid;place-items:center;background:var(--band);color:#fff;font:800 18px Familjen Grotesk,sans-serif;align-self:start}
.knr.ok{background:var(--ok)}
.kinfo{display:grid;gap:2px}.kinfo small{color:var(--soft);font-size:15px}.kinfo b{font:800 21px/1.25 Familjen Grotesk,sans-serif}
.kmeta{color:var(--soft);font-size:16px}.kpris{font:800 20px Familjen Grotesk,sans-serif;color:var(--accd)}
.kacts{display:flex;flex-direction:column;gap:8px}.kacts .btn{margin:0;justify-content:center;white-space:nowrap}
@media(max-width:700px){.krad{grid-template-columns:auto minmax(0,1fr)}.kacts{grid-column:1/-1}.kacts .btn{width:100%;white-space:normal;text-align:center}}
details.ord{margin-top:8px;border-top:1px solid var(--line);padding-top:10px}
details.ord summary{cursor:pointer;font-weight:700;min-height:44px;display:flex;align-items:center}
details.ord p{margin:4px 0 0;color:var(--soft)}
header nav a{min-height:44px;display:inline-flex;align-items:center}
.bilbas h3{margin:0 0 4px}details.bilbas{padding:12px 16px;margin:8px 0}details.bilbas summary{cursor:pointer}.arlista{list-style:none;padding:0;margin:10px 0;display:grid;gap:8px}
.arlista li{padding:10px 12px;border-radius:10px;border-left:4px solid #2e8b57;background:light-dark(#eef7f2,#12302a)}
.arlista li.nej{border-left-color:#c0392b;background:light-dark(#fbefed,#33201e)}.arlista li b{display:block}

/* Fräsch 2026 */
:root{--bg:light-dark(#faf9f6,#0c1d1b);--panel:light-dark(#fff,#132a27);--alt:light-dark(#f1f5f3,#102624);--line:light-dark(#e6ebe9,#24403c);--ink:light-dark(#14211f,#e8f0ee);--soft:light-dark(#5b6b68,#a9bbb7);--sh:0 1px 2px #0000000a,0 8px 24px -12px #0000001f}
body{background:var(--bg);font-size:16.5px;letter-spacing:-.005em}
h1,h2,h3{letter-spacing:-.02em}
h1{font-size:clamp(28px,7vw,44px);line-height:1.08;margin-bottom:10px}
h2{font-size:22px;margin:0 0 6px}
header{position:sticky;top:0;z-index:10;background:light-dark(#ffffffe6,#0c1d1be6);backdrop-filter:saturate(1.4) blur(12px);-webkit-backdrop-filter:saturate(1.4) blur(12px);border-bottom:1px solid var(--line);padding:10px max(5vw,16px)}
header .w{flex-wrap:nowrap;position:relative}
.logo{color:var(--ink);font-size:20px}
header nav{display:flex;gap:2px}
header nav a{color:var(--soft);border-radius:10px;padding:8px 12px;font-weight:600;font-size:15.5px}
header nav a:hover{background:var(--alt);color:var(--ink)}
.menyknapp{display:none;align-items:center;gap:8px;min-height:44px;padding:0 14px;border-radius:12px;border:1px solid var(--line);background:var(--panel);color:var(--ink);font:600 16px 'DM Sans',sans-serif;cursor:pointer}
@media(max-width:760px){.menyknapp{display:inline-flex}
 header nav{display:none;position:absolute;right:0;top:calc(100% + 10px);flex-direction:column;min-width:220px;background:var(--panel);border:1px solid var(--line);border-radius:16px;padding:6px;box-shadow:0 20px 40px -16px #0004}
 header nav.open{display:flex}header nav a{color:var(--ink);font-size:17px;min-height:48px}}
main{padding:20px max(5vw,16px) 64px}
.crumbs{font-size:14px;margin-bottom:12px}.crumbs a{text-decoration:none}
.ingress{font-size:18px;color:var(--soft);margin:0 0 18px}
.box{background:var(--panel);border:1px solid var(--line);border-radius:18px;box-shadow:var(--sh)}
.grid{gap:8px;grid-template-columns:repeat(auto-fill,minmax(min(100%,160px),1fr))}h3+.grid,h2+.grid{margin-top:8px}main h3{margin-top:22px}.grid a{padding:11px 14px;font-size:15.5px;line-height:1.3;background:var(--panel);border:1px solid var(--line);border-radius:14px;box-shadow:var(--sh);font-weight:600}
.grid a:hover{border-color:var(--ink)}.grid small{font-weight:400}
.kort{background:var(--panel);box-shadow:var(--sh)}
.warn{border-radius:14px;padding:14px 16px;font-size:15.5px}
.btn{border-radius:14px;min-height:48px;box-shadow:0 6px 16px -8px #ff6b4a99}.btn.ghost{box-shadow:none;border-width:1px}
footer{background:transparent;border-top:1px solid var(--line);font-size:14px}
.hopp{display:flex;gap:8px;overflow-x:auto;margin:0 -4px 22px;padding:2px 4px;scrollbar-width:none}
.hopp a{flex:none;display:flex;align-items:baseline;gap:6px;text-decoration:none;background:var(--panel);border:1px solid var(--line);border-radius:999px;padding:9px 16px;font-size:15px;color:var(--soft);box-shadow:var(--sh)}
.hopp b{font:800 17px Familjen Grotesk,sans-serif;color:var(--ink)}
.sekt{margin:28px 0;scroll-margin-top:80px}
.sekt h2{display:flex;align-items:center;gap:10px}
.antal{font:700 14px 'DM Sans',sans-serif;background:var(--alt);color:var(--soft);border-radius:999px;padding:2px 10px}
.lista{list-style:none;margin:12px 0;padding:0;background:var(--panel);border:1px solid var(--line);border-radius:18px;box-shadow:var(--sh);overflow:hidden}
.lista li{display:flex;align-items:center;gap:12px;padding:13px 16px;border-top:1px solid var(--line)}
.lista li:first-child{border-top:0}
.bock{flex:none;width:28px;height:28px;border-radius:50%;background:var(--okbg);color:var(--ok);display:grid;place-items:center;font-weight:800;font-size:14px}
.namn{flex:1;display:grid;gap:1px;font-weight:700;line-height:1.3}
.namn a{text-decoration:none}.namn a:hover{text-decoration:underline}
.namn small{font-weight:400;font-size:14px;color:var(--soft)}
.namn small a{color:var(--soft);text-decoration:underline;text-decoration-color:var(--line)}
.namn .badge{justify-self:start;font-size:12px;padding:1px 8px;margin:2px 0}
details.fler{margin-top:10px}details.fler>summary{list-style:none;cursor:pointer;text-align:center;font-weight:700;padding:13px;border-radius:14px;background:var(--panel);border:1px solid var(--line);box-shadow:var(--sh)}
details.fler>summary::-webkit-details-marker{display:none}details.fler[open]>summary{display:none}
.kopa{flex:none;text-decoration:none;font-weight:700;font-size:14.5px;color:var(--accd);background:light-dark(#fff2ee,#2a1d18);border-radius:999px;padding:8px 14px;white-space:nowrap}
.kopa:hover{background:var(--acc);color:#fff}
@media(max-width:420px){.kopa span{display:none}}
.radlista{background:var(--panel);border:1px solid var(--line);border-radius:18px;box-shadow:var(--sh);overflow:hidden;margin-top:12px}
details.rad{border-top:1px solid var(--line)}details.rad:first-child{border-top:0}
details.rad summary{list-style:none;cursor:pointer;display:flex;align-items:center;gap:12px;padding:13px 16px}
details.rad summary::-webkit-details-marker,details.fall summary::-webkit-details-marker,details.info summary::-webkit-details-marker{display:none}
details.rad summary::after,details.fall>summary::after{content:"";flex:none;width:9px;height:9px;border-right:2px solid var(--soft);border-bottom:2px solid var(--soft);transform:rotate(45deg);transition:transform .2s;margin-right:4px}
details.rad[open] summary::after,details.fall[open]>summary::after{transform:rotate(-135deg)}
details.rad[open]{background:var(--alt)}
details.rad .arlista,details.rad p{margin:0 16px 12px}
.arlista li{background:var(--panel);border-left-width:3px;font-size:15px;padding:9px 12px}
details.fall>summary{list-style:none;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:16px 18px;background:var(--panel);border:1px solid var(--line);border-radius:18px;box-shadow:var(--sh)}
details.fall>summary h2{margin:0;font-size:19px}
details.fall[open]>summary{margin-bottom:12px}
details.bilbas{background:var(--panel)}
details.info{margin:4px 0 0;font-size:14.5px;color:var(--soft)}details.info summary{cursor:pointer;text-decoration:underline;text-decoration-color:var(--line);display:inline}
details.info p{margin:6px 0 0}
.answer{border-radius:22px}
.kop{border:1px solid var(--line);background:var(--panel);box-shadow:var(--sh)}
"""
LOGO = ('<svg width="30" height="30" viewBox="0 0 30 30" aria-hidden="true"><circle cx="15" cy="15" r="15" fill="#ff6b4a"/>'
        '<path d="M8.5 15.5l4.2 4.2 8.8-9" fill="none" stroke="#fff" stroke-width="3.2" stroke-linecap="round" '
        'stroke-linejoin="round"/></svg>')
BOCK = ('<svg width="34" height="34" viewBox="0 0 40 40" aria-hidden="true"><path d="M10 21l7 7 14-15" stroke="#fff" '
        'stroke-width="5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>')
e = html.escape
VAGNBILD = (ROOT / "scripts/vagnbild.svg").read_text(encoding="utf-8")
FOT = """<footer class="sidfot"><div class="fotw">
<div class="fotom"><a class="logo" href="{u}#hem">""" + LOGO + """Oobilo</a><p>Barnvagn, babyskydd och bil som passar ihop.</p></div>
<nav aria-label="Kolla"><b>Kolla</b><a href="{u}passar/">Vagn och babyskydd</a><a href="{u}bil/">Babyskydd i bilen</a><a href="{u}bilbarnstol/">Bilbarnstolar</a><a href="{u}marke/">Alla märken</a></nav>
<nav aria-label="Köpa"><b>Köpa</b><a href="{u}mina-saker/">Mina saker</a><a href="{u}onskelista/">Bygg ett startpaket</a><a href="{u}#salj">Köp begagnat</a><a href="{u}#present">Köpa present</a><a href="{u}#sakerhet">Säkerhet och återkallelser</a><a href="{u}guide/">Guide</a></nav>
<nav aria-label="Om Oobilo"><b>Om Oobilo</b><a href="{u}#om">Om oss</a><a href="{u}#integritet">Integritet</a><a href="{u}cookies/">Cookies</a></nav>
<nav class="fotkon" aria-label="Kontakt"><b>Kontakt</b><a href="mailto:oscar@oobilo.com">oscar@oobilo.com</a><a href="mailto:filip@oobilo.com">filip@oobilo.com</a><a href="{u}kontakt/">Kontaktsidan</a></nav>
</div><p class="fotfin">Oobilo ersätter inte bruksanvisningen. Följ alltid viktgränser och anvisningar för vagn, adapter och babyskydd. Uppgifterna kontrollerades december 2026. Länkar till butiker kan vara annonslänkar: köper ni något kan vi få en liten provision. Det påverkar aldrig vad vi visar.</p></footer>"""


CSS += """
.pgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,290px),1fr));gap:12px;list-style:none;padding:0;margin:12px 0 20px}
.pkort{display:flex;gap:14px;background:var(--panel,#fff);border:1px solid var(--line);border-radius:16px;padding:12px;align-items:flex-start}
.pbild{flex:0 0 84px;height:84px;border-radius:12px;background:var(--alt);display:grid;place-items:center;overflow:hidden;color:var(--soft)}
.pbild img{width:100%;height:100%;object-fit:contain;background:#fff}
.pinfo{min-width:0;flex:1}
.pmarke{font-size:12px;color:var(--soft);text-transform:uppercase;letter-spacing:.04em}
.pinfo h3{font-size:15.5px;margin:2px 0 6px;line-height:1.3}.pinfo h3 a{color:inherit;text-decoration:none}.pinfo h3 a:hover{text-decoration:underline}
.ptag{display:inline-block;font-size:12.5px;font-weight:600;color:var(--ok);background:var(--okbg);border-radius:999px;padding:2px 9px}
.psub{font-size:12.5px;color:var(--soft);margin:6px 0 0}
.ppris{font-size:13.5px;margin:8px 0 0}.ppris b{font-weight:700}
.pknapp{display:flex;flex-wrap:wrap;gap:6px;margin-top:8px}
.pknapp a{font-size:13px;padding:5px 11px;border-radius:999px;border:1px solid var(--line);text-decoration:none;color:inherit;background:var(--panel,#fff)}
.pknapp a.ny{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600}
.pkort.stor{padding:16px;margin:16px 0}
@media(max-width:600px){.pbild{flex-basis:64px;height:64px}.pkort{padding:10px;gap:10px}.pkort.stor .pbild{flex-basis:96px;height:96px}}.pkort.stor .pbild{flex-basis:132px;height:132px}.pkort.stor h3{font-size:18px}
"""


# Sökruta som ersätter långa rullistor: skriv några bokstäver, välj bland träffarna.
SOK_CSS = """
.sok{position:relative;margin:6px 0 4px}
.sok input{font:inherit;font-size:16px;width:100%;box-sizing:border-box;padding:13px 14px 13px 42px;border:1px solid var(--line);border-radius:14px;background:var(--panel,#fff) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' viewBox='0 0 20 20'%3E%3Ccircle cx='9' cy='9' r='6' stroke='%235b6b68' stroke-width='2' fill='none'/%3E%3Cpath d='M14 14l4 4' stroke='%235b6b68' stroke-width='2' stroke-linecap='round'/%3E%3C/svg%3E") no-repeat 14px center;color:inherit}
.sok input:focus{outline:2px solid var(--acc);outline-offset:1px}
.sok ul{list-style:none;margin:6px 0 0;padding:4px;border:1px solid var(--line);border-radius:14px;background:var(--panel,#fff);box-shadow:var(--sh,0 8px 24px -12px #0003)}
.sok ul:empty{display:none}
.sok li{padding:10px 12px;border-radius:10px;cursor:pointer;display:flex;justify-content:space-between;gap:10px;align-items:baseline}
.sok li small{color:var(--soft);font-size:12.5px;white-space:nowrap}
.sok li.akt,.sok li:hover{background:var(--alt)}
.sok li.tom{cursor:default;color:var(--soft)}.sok li.tom:hover{background:none}
.sok .valt{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:11px 14px;border:1px solid var(--ok);background:var(--okbg);border-radius:14px}
.sok .valt b{font-weight:600}
.sok .valt button{font:inherit;font-size:14px;border:0;background:none;color:inherit;text-decoration:underline;cursor:pointer;padding:4px}
"""

SOK_JS = r"""<script>
window.sokruta=function(rot,items,valj,o){o=o||{};
 var esc=function(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})};
 var norm=function(s){return String(s).toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-z0-9]+/g,' ').trim()};
 items.forEach(function(x){x.n=norm(x.t+' '+(x.alias||''))});
 if(o.valt){rot.innerHTML='<div class="valt"><span><b>'+esc(o.valt)+'</b>'+(o.valtSub?' <small>'+esc(o.valtSub)+'</small>':'')+'</span><button type="button">Ändra</button></div>';
  rot.querySelector('button').onclick=function(){valj(null)};return}
 rot.innerHTML='<input type="search" autocomplete="off" placeholder="'+esc(o.placeholder||'Sök')+'" aria-label="'+esc(o.placeholder||'Sök')+'"><ul role="listbox"></ul>';
 var inp=rot.querySelector('input'),ul=rot.querySelector('ul'),akt=0,trf=[];
 function visa(){var q=norm(inp.value),ord=q?q.split(' '):[];
  if(!q){trf=o.tomma?items.filter(o.tomma).slice(0,o.max||8):[]}
  else{trf=items.filter(function(x){return ord.every(function(w){return x.n.indexOf(w)>=0})});
   trf.sort(function(a,b){var pa=a.n.indexOf(q)===0?0:(' '+a.n).indexOf(' '+ord[0])>=0?1:2,pb=b.n.indexOf(q)===0?0:(' '+b.n).indexOf(' '+ord[0])>=0?1:2;return pa-pb||(a.p||0)-(b.p||0)});
   trf=trf.slice(0,o.max||8)}
  akt=0;
  ul.innerHTML=trf.map(function(x,i){return '<li role="option" data-i="'+i+'"'+(i===akt?' class="akt"':'')+'><span>'+esc(x.t)+'</span>'+(x.s?'<small>'+esc(x.s)+'</small>':'')+'</li>'}).join('')+(q&&!trf.length?'<li class="tom">Hittar inget. Prova ett annat ord.</li>':'')}
 function markera(){Array.prototype.forEach.call(ul.children,function(li,i){li.classList.toggle('akt',i===akt)})}
 inp.addEventListener('input',visa);inp.addEventListener('focus',visa);
 inp.addEventListener('keydown',function(e){if(e.key==='ArrowDown'){akt=Math.min(akt+1,trf.length-1);markera();e.preventDefault()}else if(e.key==='ArrowUp'){akt=Math.max(akt-1,0);markera();e.preventDefault()}else if(e.key==='Enter'&&trf[akt]){e.preventDefault();valj(trf[akt].v)}else if(e.key==='Escape'){inp.value='';visa()}});
 ul.addEventListener('mousedown',function(e){var li=e.target.closest('li[data-i]');if(li){e.preventDefault();valj(trf[+li.dataset.i].v)}});
 if(o.fokus)inp.focus();
};
</script>"""

CSS += SOK_CSS

IKON = {
    "vagn": '<svg width="44" height="44" viewBox="0 0 32 32" aria-hidden="true"><path d="M5 18c0-6 4.5-10.5 11-10.5h3c1.6 0 2.6 1.6 1.8 3.1L18 18z" fill="currentColor" opacity=".45"/><path d="M7 18h18v2.5A3.5 3.5 0 0 1 21.5 24h-11A3.5 3.5 0 0 1 7 20.5z" fill="currentColor" opacity=".7"/><circle cx="10" cy="27" r="2.3" fill="currentColor"/><circle cx="22" cy="27" r="2.3" fill="currentColor"/></svg>',
    "skydd": '<svg width="44" height="44" viewBox="0 0 32 32" aria-hidden="true"><path d="M4 14h20l-2.6 8.5H7z" fill="currentColor" opacity=".7"/><path d="M14.5 14a9.5 9.5 0 0 1 9.5-9.5V14" fill="currentColor" opacity=".45"/><path d="M6 14c2-6 7-9 14-9" stroke="currentColor" stroke-width="2.2" fill="none" stroke-linecap="round"/></svg>',
}


def sak_knapp(*saker: str) -> str:
    """Knappen som sparar saken i besökarens egen lista, se site/saker.js. En sak är t.ex. "v:bugaboo-fox-5"."""
    txt = "Vi har båda, spara i Mina saker" if len(saker) > 1 else "Vi har bilen, spara i Mina saker" if saker[0][0] == "b" else "Vi har den, spara i Mina saker"
    return f'<div class="sparsak" data-sak="{" ".join(saker)}"><button type="button"><svg width="20" height="20" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 4v12M4 10h12" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/></svg>{txt}</button></div>'


def kort_ordning(typ: str, namn: str) -> tuple:
    """Det som går att köpa först: pris från butik, sedan köplänk, sedan begagnade, sedan bokstavsordning."""
    p = (PRISER.get(typ) or {}).get(namn)
    return (bool(aterkall_html(namn)), p is None and ny_prod(typ, namn) is None, -len(exakt(typ, namn)), sv_sort(namn))


def produktkort(typ: str, namn: str, href: str = "", tagg: str = "", under: str = "", stor: bool = False) -> str:
    """En lugn rad: namn, det viktigaste i en mening och en enda knapp. Bild bara när butikens flöde har en."""
    from urllib.parse import quote
    p = (PRISER.get(typ) or {}).get(namn)
    np_ = ny_prod(typ, namn)
    bild = p[4] if p and len(p) > 4 and p[4] else ""
    L = exakt(typ, namn)
    beg = sorted(x["price"] for x in L if x.get("price"))
    beg_url = f'{BASE}?beg={quote(typ + "|" + namn)}#salj'
    beg_txt = f'{len(L)} {"begagnad" if len(L) == 1 else "begagnade"}' + (f', från {beg[0]:,} kr'.replace(",", " ").replace("  från", ", från") if beg else "")
    meta = [x for x in (f"✓ {e(tagg)}" if tagg else "", "<b>Återkallelse, läs mer innan köp</b>" if aterkall_html(namn) else "") if x]
    if p or np_:
        u, b = (p[2], p[1] or butik(p[2])) if p else (np_["u"], butik(np_["u"]))
        if p:
            meta.append(f"{p[0]:,} kr".replace(",", " "))
        meta.append(f"Säljs hos {e(b)}")
        if L:
            meta.append(f'<a href="{beg_url}">{beg_txt}</a>')
        knapp = f'<a class="ny" href="{e(u)}" target="_blank" rel="sponsored nofollow noopener" aria-label="Köp {e(namn)} hos {e(b)}">Köp ↗</a>'
    elif L:
        meta.append("Vi har inte hittat den ny i butik")
        meta[-1] = f"Säljs inte ny · {beg_txt}"
        knapp = f'<a class="beg" href="{beg_url}">Se begagnade</a>'
    else:
        meta.append("Vi har inte hittat den ny i butik")
        knapp = f'<a class="beg" href="{beg_url}">Sök begagnad</a>'
    rubrik = f'<a href="{e(href)}">{e(namn)}</a>' if href else e(namn)
    img = f'<img src="{e(bild)}" alt="" loading="lazy" referrerpolicy="no-referrer">' if bild else ""
    return (f'<article class="vrad{" ensam" if stor else ""}">{img}<div><h3>{rubrik}</h3>'
            f'{f"<p>{e(under)}</p>" if under else ""}{("<p>" + " · ".join(meta) + "</p>") if meta else ""}</div>{knapp}</article>')


LISTA_CSS = """
button.btn{border:0;font-family:inherit;font-size:16px;cursor:pointer}button.btn.ghost,.btn.ghost{border:1px solid var(--line)}
.pgrid{display:block;background:var(--panel);border:1px solid var(--line);border-radius:20px;overflow:hidden;padding:0;margin:0}
details.fler .pgrid{margin-top:12px}
.vrad{display:flex;align-items:center;gap:14px 20px;padding:16px 20px;border-top:1px solid var(--line)}.vrad:first-child{border-top:0}
.vrad.ensam{background:var(--panel);border:1px solid var(--line);border-radius:20px;margin:18px 0}
.vrad>img{width:64px;height:64px;object-fit:contain;border-radius:12px;background:#fff;flex:none}
.vrad>div{flex:1;min-width:0}.vrad h3{font:800 18.5px/1.25 Familjen Grotesk,sans-serif;margin:0}.vrad h3 a{color:inherit;text-decoration:none}.vrad h3 a:hover{text-decoration:underline;text-underline-offset:4px}
.vrad p{margin:3px 0 0;font-size:15.5px;line-height:1.4;color:var(--soft)}.vrad p a{color:inherit;text-underline-offset:3px}
.vrad>a.ny,.vrad>a.beg{flex:none;display:inline-flex;align-items:center;justify-content:center;min-height:46px;box-sizing:border-box;padding:8px 18px;border-radius:13px;font-weight:700;font-size:16px;text-decoration:none;white-space:nowrap}
.vrad>a.ny{background:#ff6b4a;color:#fff}.vrad>a.ny:hover{background:#f05a38}.vrad>a.beg{border:1.5px solid var(--line);color:var(--ink);font-weight:600}.vrad>a.beg:hover{border-color:var(--ink)}
.valda{list-style:none;display:grid;grid-template-columns:repeat(4,minmax(0,1fr));margin:0 0 28px;padding:0;background:var(--panel);border:1px solid var(--line);border-radius:18px;overflow:hidden}
.valda li{min-width:0;position:relative;border-left:1px solid var(--line)}.valda li:first-child{border-left:0}
.valda li>*{all:unset;box-sizing:border-box;display:grid;align-content:start;gap:1px;width:100%;height:100%;padding:12px 14px 13px}
.valda button{cursor:pointer}.valda button:hover{background:light-dark(#f1f5f3,#102624)}.valda button:focus-visible{outline:3px solid #0E3B36;outline-offset:-3px}
.valda small{font-size:14px;color:var(--soft)}.valda b{font:700 16px/1.3 'DM Sans',sans-serif;color:var(--soft);overflow-wrap:anywhere}.valda .klar b,.valda .nu b,.valda .nu small{color:var(--ink)}
.valda em{font-style:normal;font-size:14px;font-weight:600;text-decoration:underline;text-underline-offset:3px;color:var(--ink)}
.valda .nu{background:light-dark(#e3f4ea,#16382a)}.valda .nu::after{content:"";position:absolute;inset:auto 0 0;height:4px;background:#0E3B36}
.vallista{background:var(--panel);border:1px solid var(--line);border-radius:20px;overflow:hidden}
.valrad{all:unset;box-sizing:border-box;cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:16px;width:100%;padding:16px 20px;border-top:1px solid var(--line)}.valrad:first-child{border-top:0}
.valrad:hover{background:light-dark(#f1f5f3,#102624)}.valrad:focus-visible{outline:3px solid #0E3B36;outline-offset:-3px}.valrad span{display:grid;gap:1px;min-width:0}.valrad b{font:800 19px/1.25 Familjen Grotesk,sans-serif}.valrad small{font-size:15.5px;color:var(--soft)}.valrad .rc{color:var(--ink);font-weight:600}
.valrad i{flex:none;font-style:normal;font-weight:700;font-size:16px;padding:10px 18px;border-radius:12px;border:1.5px solid var(--line)}
.tvaval{display:grid;grid-template-columns:1fr 1fr;gap:4px;padding:4px;margin:20px 0 22px;background:light-dark(#edf2f0,#102624);border-radius:16px}
.tvaval button{all:unset;box-sizing:border-box;cursor:pointer;text-align:center;min-height:52px;display:grid;place-items:center;padding:8px 10px;border-radius:13px;font:700 17px/1.25 'DM Sans',sans-serif;color:var(--soft)}
.tvaval button[aria-pressed=true]{background:#0E3B36;color:#fff}.tvaval button:focus-visible{outline:3px solid #ff6b4a;outline-offset:2px}
.sekt[hidden]{display:none}
@media(max-width:560px){.vrad{padding:15px 16px;gap:12px}.vrad>a.ny,.vrad>a.beg{padding:8px 14px;white-space:normal;max-width:45%;text-align:center}.valda li>*{padding:10px 8px 12px}.valda b{font-size:14px}.valda small,.valda em{font-size:13px}.valrad{padding:15px 16px}.valrad i{padding:10px 14px}}
"""
REKLAM_CSS = ('a[href*="jollyroom.se/"]::after,a[href*="babyshop.com/"]::after,a[href*="babyv.se/"]::after,a[href*="lekmer.se/"]::after,a.btn[href*="axkid."]::after,a.ny[href*="axkid."]::after,a.btn[href*="emmaljunga.com/"]::after,a.btn[href*="crescentbarnvagnar.se/"]::after,a.ny[href*="crescentbarnvagnar.se/"]::after,a.btn[href*="bumprider.com/"]::after,a.ny[href*="bumprider.com/"]::after,a.btn[href*="babyonline.se/"]::after,a.ny[href*="babyonline.se/"]::after,a.ny[href*="emmaljunga.com/"]::after'
              '{content:"Reklam";font-size:11px;line-height:1;font-weight:700;margin-left:8px;padding:3px 6px;border-radius:6px;border:1px solid currentColor;white-space:nowrap}'
              '.reklamrad{font-size:13px;color:#4b5d59;margin:0 0 12px}')
LUGN_CSS = LISTA_CSS + ('.fotnav{display:flex;flex-wrap:wrap;gap:4px 18px;margin-top:12px}.fotnav a{padding:8px 0}'
                        'a[href*="jollyroom.se/"]::after,a[href*="babyshop.com/"]::after,a[href*="babyv.se/"]::after,a[href*="lekmer.se/"]::after,a.btn[href*="axkid."]::after,a.ny[href*="axkid."]::after,a.btn[href*="emmaljunga.com/"]::after,a.btn[href*="crescentbarnvagnar.se/"]::after,a.ny[href*="crescentbarnvagnar.se/"]::after,a.btn[href*="bumprider.com/"]::after,a.ny[href*="bumprider.com/"]::after,a.btn[href*="babyonline.se/"]::after,a.ny[href*="babyonline.se/"]::after,a.ny[href*="emmaljunga.com/"]::after{border:0!important;padding:0!important;font-weight:600!important;font-size:12px!important}'
            'details.allabil{margin-top:18px}details.allabil>summary{cursor:pointer;font-weight:700;padding:14px 0;min-height:44px}'
            '.filt{width:100%;max-width:520px;box-sizing:border-box;min-height:52px;border:1.5px solid #cfd8d5;border-radius:14px;padding:0 16px;font:inherit;background:transparent;color:inherit;margin:4px 0 16px}'
            '.svarhuvud{text-align:center;max-width:640px;margin:0 auto;padding:6px 0 28px}.svarhuvud h1{font-size:clamp(22px,4vw,28px);margin:0 0 22px;color:light-dark(#4d5e5b,#a9bbb7);font-weight:700}'
            '.svarhuvud .mark{width:76px;height:76px;margin:0 auto 14px;border-radius:50%;background:#1f7a4d;display:grid;place-items:center}.svarhuvud h2{font-size:clamp(32px,7vw,46px);line-height:1.05;margin:0}'
            '.slista{max-width:640px;margin:0 auto;box-sizing:border-box;background:light-dark(#fff,#132a27);border:1px solid light-dark(#e6ebe9,#24403c);border-radius:20px;padding:4px 24px}'
            '.srad{display:flex;align-items:center;justify-content:space-between;gap:12px 24px;padding:20px 0}.srad+.srad,.slista .slas{border-top:1px solid light-dark(#e6ebe9,#24403c)}'
            '.srad>div{display:grid;gap:2px;min-width:0}.srad small,.srad span{color:light-dark(#5b6b68,#a9bbb7);font-size:15.5px}.srad b{font:800 20px/1.25 Familjen Grotesk,sans-serif}.srad .btn{flex:none;margin:0;white-space:nowrap;justify-content:center;text-align:center}'
            '.sbock{flex:none;width:32px;height:32px;border-radius:50%;background:light-dark(#e3f4ea,#16382a);color:light-dark(#1f7a4d,#6fd3a0);display:grid;place-items:center;font-style:normal;font-weight:800}'
            '.slas{padding:16px 0}.slas>summary{cursor:pointer;font-weight:600;min-height:28px}.slas p{margin:8px 0 0}.slas.mer{max-width:640px;margin:0 auto;padding:16px 24px;box-sizing:border-box}'
            '.svarfot{text-align:center;font-size:15px;color:light-dark(#5b6b68,#a9bbb7);margin:16px auto}.svarfot>a:not(.btn){color:inherit}'
            '@media(max-width:560px){.slista{padding:2px 18px}.srad{flex-wrap:wrap}.srad>div{flex:1 1 180px}.srad>.btn{width:100%;box-sizing:border-box}}'
            '.tankpa{border-left:3px solid #cfd8d5;padding:2px 0 2px 14px;margin:14px 0}.tankpa p{margin:4px 0}')
REKLAM_RAD = '<p class="reklamrad">Sidan innehåller reklam genom annonslänkar till butiker.</p>'
HAR_REKLAM = re.compile(r'(jollyroom\.se/|babyshop\.com/|babyv\.se/|(class="(btn|ny)" href="https://(emmaljunga\.com|crescentbarnvagnar\.se|bumprider\.com|babyonline\.se)))')


def sida(path: str, title: str, desc: str, body: str, crumbs: list[tuple[str, str]], ld: dict | None = None) -> None:
    if len(title) > 62 and title.endswith(f" – {NAMN}"):
        title = title[:-len(f" – {NAMN}")]
    djup = path.count("/")
    up = "../" * djup
    stig = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": t, "item": BASE + (h if h is not None else path)} for i, (t, h) in enumerate(crumbs, 1)]}
    url = BASE + path
    c = " › ".join(f'<a href="{up}{h}">{e(t)}</a>' if h is not None else e(t) for t, h in crumbs)
    bak = up + next((h for _, h in reversed(crumbs[:-1]) if h is not None), "") or "./"
    doc = f"""<!DOCTYPE html>
<html lang="sv">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">{GOOGLE_META}
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{e(url)}">
<meta property="og:locale" content="sv_SE">
<meta property="og:image" content="{BASE}delning.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}favicon-192.png" sizes="192x192" type="image/png">
<link rel="icon" href="{up}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{up}favicon-48.png" sizes="48x48" type="image/png">
<link rel="apple-touch-icon" href="{up}apple-touch-icon.png">
<link rel="stylesheet" href="{up}fonts/fonts.css">
<style>{CSS}{REKLAM_CSS}{LUGN_CSS}</style>
<link rel="stylesheet" href="{up}stil.css">
<script type="application/ld+json">{json.dumps(stig, ensure_ascii=False)}</script>
{'<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>' if ld else ''}
{STATS}
</head>
<body>
<header><div class="w"><a class="logo" href="{up}">{LOGO}{NAMN}</a><button type="button" class="menyknapp" aria-expanded="false" aria-controls="meny" onclick="var n=document.getElementById('meny'),o=n.classList.toggle('open');this.setAttribute('aria-expanded',o)"><svg width="20" height="20" viewBox="0 0 22 22" aria-hidden="true"><path d="M3 6h16M3 11h16M3 16h16" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>Meny</button><nav id="meny"><a href="{up}passar/">Vagn och babyskydd</a><a href="{up}bil/">I bilen</a><a href="{up}onskelista/">Startpaket</a><a href="{up}#salj">Begagnat</a><a href="{up}guide/">Guide</a><a href="{up}mina-saker/">Mina saker</a></nav></div></header>
<main><div class="w">
<a class="tillbaka" href="{bak}"><svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M11 3L5 9l6 6" stroke="currentColor" stroke-width="2.5" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>Tillbaka</a>
<div class="crumbs">{c}</div>
{REKLAM_RAD if path in ("onskelista/", "mina-saker/") or HAR_REKLAM.search(body) else ""}
{body}
<p style="margin-top:28px"><button class="btn ghost" type="button" onclick="if(navigator.share){{navigator.share({{title:document.title,url:location.href}}).catch(function(){{}})}}else{{var b=this;navigator.clipboard.writeText(location.href).then(function(){{b.textContent='Länken är kopierad'}})}}">Dela sidan</button></p>
</div></main>
{FOT.replace("{u}", up)}
<script src="{up}partner.js" defer></script>
<script src="{up}saker.js"></script>
<script>var steg=0;addEventListener("hashchange",function(){{steg++}});document.addEventListener("click",function(e){{var a=e.target.closest(".tillbaka");if(a&&history.length>1&&(steg>0||document.referrer.indexOf(location.origin+"/")===0)){{e.preventDefault();history.back()}}}})</script>
</body>
</html>
"""
    out = SITE / path / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")
    URLS.append(url)


URLS: list[str] = []
_pj = SITE / "partner.json"
_gv = json.loads(_pj.read_text(encoding="utf-8")).get("google_verifiering", "") if _pj.exists() else ""
GOOGLE_META = f'\n<meta name="google-site-verification" content="{html.escape(_gv)}">' if _gv else ""

# Besöksstatistik (GoatCounter, utan cookies) + räkna klick på köpknappar
STATS = ('<script data-goatcounter="https://oobilo.goatcounter.com/count" async src="https://gc.zgo.at/count.js"></script>'
         '<script>document.addEventListener("click",function(e){var a=e.target.closest&&e.target.closest("a[rel~=sponsored],a[href*=tradera]");'
         'if(!a||!window.goatcounter||!window.goatcounter.count)return;var h="";try{h=new URL(a.href).hostname.replace(/^www\\./,"")}catch(x){}'
         'window.goatcounter.count({path:"klick-"+h,title:location.pathname,event:true})});</script>')


# Priser för nya produkter, från butikernas egna produktflöden (scripts/priser.py). Tomt utan flöden.
_pf = ROOT / "site" / "priser.json"
PRISER = json.loads(_pf.read_text(encoding="utf-8")) if _pf.exists() else {}


def pris_html(typ: str, namn: str, kort: bool = False) -> str:
    p = (PRISER.get(typ) or {}).get(namn)
    if not p:
        return ""
    pris, butik_namn, url, antal = p[:4]
    kr = f"{pris:,}".replace(",", " ")
    lank = f'<a href="{e(url)}" target="_blank" rel="sponsored nofollow noopener">{e(butik_namn)}</a>'
    if kort:
        return f' <span class="small">Ny från <b>{kr} kr</b> hos {lank}</span>'
    fler = f" Vi har priser från {antal} butiker." if antal > 1 else ""
    return (f'<div class="box pris"><p>Ny från <b>{kr} kr</b> hos {lank}.{fler}</p>'
            f'<p class="small">Från butikens eget produktflöde, uppdateras varje timme.</p></div>')


def kop_stol(namn: str) -> str:
    """Köpknapp för bilbarnstol när flödespris saknas. Länken är kontrollerad i data/kopkoll.json."""
    p = ny_prod("stol", namn)
    if not p or (PRISER.get("stol") or {}).get(namn):
        return ""
    return (f'<p class="kopstol"><a class="btn" href="{e(p["u"])}" target="_blank" rel="sponsored noopener">Köp ny hos {e(butik(p["u"]))} ↗</a>'
            f'<br><span class="small">Säljs som {e(p["n"])}.</span></p>')


def kop_basen(namn: str) -> str:
    """Köpknapp för själva Isofix-basen."""
    p = ny_prod("bas", namn)
    return (f'<p class="kopstol"><a class="btn" href="{e(p["u"])}" target="_blank" rel="sponsored noopener">Köp basen hos {e(butik(p["u"]))} ↗</a>'
            f'<br><span class="small">Säljs som {e(p["n"])}.</span></p>') if p else ""


def kop_bas(namn: str) -> str:
    """På en bas-sida: köpknappar för basen och babyskydden som den används med."""
    ut = [(x, ny_prod("skydd", x)) for x in SKYDD_FOR_BAS.get(namn, [])]
    return kop_basen(namn) + "".join(f'<p class="kopstol"><a class="btn" href="{e(p["u"])}" target="_blank" rel="sponsored noopener">Köp {e(x)} hos {e(butik(p["u"]))} ↗</a>'
                   f'<br><span class="small">Säljs som {e(p["n"])}.</span></p>' for x, p in ut if p)


def adapter_klar(r: dict) -> int:
    """2 = ingen adapter att köpa, 1 = adaptern säljs ny, 0 = adaptern finns bara begagnad."""
    if r["a"].startswith("Ingen adapter") or re.match(r"(?i)medföljande", r["a"]) or "följer med" in r["a"].lower():
        return 2
    u = r.get("k") or r["u"]
    return 0 if (r.get("ingen_ny") or u in TRASIG or re.search(r"\.pdf|scene7\.com|support\.|/faq|storyblok|googleapis\.com|tradera\.com", u)) else 1


def saljs_nu(v: str, s: str) -> str:
    """När babyskyddet inte säljs nytt: upp till tre babyskydd som säljs nu och står på tillverkarens lista för vagnen."""
    if ny_prod("skydd", s):
        return ""
    kand = [(x, r) for (vv, x), r in PAR.items() if vv == v and x != s and not generisk(r["s"]) and ny_prod("skydd", x)]
    kand.sort(key=lambda k: (bool(aterkall_html(k[0])), -adapter_klar(k[1]), sv_sort(k[0])))
    if not kand:
        return ""
    text = {2: "Ingen extra adapter", 1: "Behöver en adapter", 0: "Adaptern finns bara begagnad"}
    rader = "".join(s_rad("Babyskydd", f'<a href="../{slug(x)}/">{e(x)}</a>', text[adapter_klar(r)],
                          f'<a class="btn" href="{e(ny_prod("skydd", x)["u"])}" target="_blank" rel="sponsored noopener">Köp hos {e(butik(ny_prod("skydd", x)["u"]))} ↗</a>')
                    for x, r in kand[:3])
    return f'<h2 style="margin-top:34px">Säljs nya och passar {e(v)}</h2><div class="slista">{rader}</div>'


def bygg_par(v: str, s: str, r: dict) -> None:
    from urllib.parse import quote
    kl, kt = STATUS.get(r["st"], ("mid", r["st"]))
    via_marke = generisk(r["s"])
    rubrik = f"Passar {s} på {v}?"
    svar = "Ja, märket passar" if via_marke else "Ja, det passar"
    pris = f'{r["p"]} kr' if r.get("p") else ""
    utan = r['a'].startswith('Ingen adapter')
    medf = bool(re.match(r'(?i)medföljande', r['a'])) or 'följer med' in r['a'].lower()
    kop = r.get('k') or r['u']
    if r.get('ingen_ny') or kop in TRASIG or re.search(r"\.pdf|scene7\.com|support\.|/faq|storyblok|googleapis\.com", kop):
        kop = 'https://www.tradera.com/search?q=' + quote(modell_sok(v) + ' adapter')
    kopt = ('Sök adaptern begagnad på Tradera' if 'tradera.com/search' in kop
            else 'Se adaptern' if re.search(r"\.pdf|support\.|/faq|storyblok", kop)
            else 'Köp adaptern hos ' + butik(kop))
    andra = [x for (vv, x) in PAR if vv == v and x != s and marke(x) == marke(s)][:12]
    andra_html = ""
    if andra:
        andra_html = (f'<h2>Fler {e(marke(s))}-babyskydd som passar {e(v)}</h2><ul class="grid">'
                      + "".join(f'<li><a href="../{slug(x)}/">{e(x)}</a></li>' for x in andra) + "</ul>")
    kort = "ingen adapter behövs" if utan else "adaptern följer med" if medf else f"med {r['a']}" + (f" ({pris})" if pris else "")
    desc = f"{svar}, {kort}. {s} på {v}: var ni köper delarna, viktgräns och länk till {'tillverkarens lista' if r['st'] == 'Tillverkare' else 'källan'}."
    n_text = r.get("n") or ""
    m_pris = re.match(r"(\d[\d ]*) kr på \S+\.(?:\s+|$)", n_text) if not pris else None
    if m_pris:
        pris, n_text = m_pris.group(1) + " kr", n_text[m_pris.end():]
    alla_n = [n_text] + anm(v, s)
    kg = next((m.group(1) for t in alla_n for m in [re.search(r"(?:[Mm]ax|upp till) (\d+) kg", t)] if m), "")
    maxkg = f"Max {kg} kg" if kg else ""
    las = [t for t in alla_n if t and not re.fullmatch(r"Max \d+ kg\.?|(?:Adaptern är godkänd för barn upp till|Easywalker anger max) \d+ kg[^.]*\.", t.strip())]
    if medf:
        las.append(f"Köper ni {'babyskyddet' if 'Swandoo' in r['a'] else 'vagnen'} begagnad, fråga säljaren om adaptrarna finns med.")
    bock = '<i class="sbock" aria-hidden="true">✓</i>'
    if utan:
        a_rad = s_rad("Adapter", "Behövs inte", "", bock)
    elif medf:
        a_rad = s_rad("Adapter", "Följer med babyskyddet" if "Swandoo" in r["a"] else "Följer med vagnen", maxkg, bock)
    elif 'tradera.com' in kop:
        a_rad = s_rad("Adapter", e(r["a"]), " · ".join(x for x in (maxkg, "Finns bara begagnad") if x),
                      beg_knapp("adapter", v, True) or f'<a class="btn ghost" href="{e(kop)}" target="_blank" rel="noopener">Sök begagnad ↗</a>')
    else:
        a_rad = s_rad("Adapter", e(r["a"]), " · ".join(x for x in (e(pris), maxkg) if x),
                      f'<a class="btn" href="{e(kop)}" target="_blank" rel="sponsored noopener">{e(kopt.replace("Köp adaptern hos", "Köp hos"))} ↗</a>')
    varning = aterkall_html(v) + aterkall_html(s)
    if via_marke:
        varning += f'<div class="warn">{e(marke(s))} anger att adaptern passar {e(r["s"].lower())}. Kontrollera ändå att just er modell finns med.</div>'
    body = f"""<div class="svarhuvud ja"><div class="svt"><h1>{e(rubrik)}</h1><div class="mark">{BOCK}</div><h2>{svar}{', utan adapter' if utan else ''}</h2></div><div class="tb ja">{VAGNBILD}</div></div>
{varning}
<div class="slista">
{kop_rad('Babyskydd', 'skydd', s)}
{a_rad}
{kop_rad('Barnvagn', 'vagn', v, True)}
{('<details class="slas"><summary>Läs innan ni köper</summary>' + ''.join(f'<p>{e(t)}</p>' for t in las) + '</details>') if las else ''}
</div>
{sak_knapp("v:" + slug(v), "s:" + slug(s))}
{saljs_nu(v, s)}
<details class="slas mer"><summary>Mer</summary>
<p>Gäller vagnmodellerna: {e(r['m'])}.</p>
<p><a href="../../../?beg=vagn%7C{quote(v)}#salj">Begagnade annonser</a></p>
<p><a href="../">Alla babyskydd som passar {e(v)}</a></p>
<p><a href="../../../babyskydd/{slug(s)}/">Alla vagnar som passar {e(s)}</a></p>
{andra_html}
{'' if utan else ORD_ADAPTER}
</details>
<p class="svarfot">Källa: <a href="{e(r['u'])}" target="_blank" rel="noopener">{'tillverkarens egen lista' if r['st'] == 'Tillverkare' else e(kt)}</a>. Följ alltid bruksanvisningen och viktgränserna.</p>
<p class="svarfot"><a class="btn ghost" href="../../">Kolla en annan kombination</a></p>"""
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{
        "@type": "Question", "name": rubrik,
        "acceptedAnswer": {"@type": "Answer", "text": f"{svar}, {kort}."}}]}
    sida(f"passar/{slug(v)}/{slug(s)}/", f"{rubrik} {'Ja, utan adapter' if utan else 'Ja, adaptern följer med' if medf else 'Ja, med adapter'} – {NAMN}", desc, body,
         [("Start", ""), ("Alla vagnar", "passar/"), (v, f"passar/{slug(v)}/"), (s, None)], ld)


def gruppera(namn: list[str]) -> "OrderedDict[str, list[str]]":
    g: "OrderedDict[str, list[str]]" = OrderedDict()
    for n in sorted(namn, key=lambda x: (sv_sort(marke(x)), sv_sort(x))):
        g.setdefault(marke(n), []).append(n)
    return g


def korta_listan(kort: list[str], ord_: str, n: int = 6) -> str:
    """De första raderna syns direkt, resten bakom en knapp. Samma upplägg som på bilsidorna."""
    return ('<div class="pgrid">' + "".join(kort[:n]) + "</div>"
            + (f'<details class="fler"><summary>Visa alla {len(kort)} {ord_}</summary><div class="pgrid">' + "".join(kort[n:]) + "</div></details>" if len(kort) > n else ""))


def bygg_vagn(v: str) -> None:
    skydd = [s for (vv, s) in PAR if vv == v]
    rader = [r for r in D if r["v"] == v]
    adaptrar = list(OrderedDict.fromkeys(r["a"] for r in rader))
    g = gruppera(skydd)
    vanlig = max(adaptrar, key=lambda a: sum(1 for x in skydd if PAR[(v, x)]["a"] == a)) if skydd else ""
    kort_ = [produktkort("skydd", x, f"{slug(x)}/", "", "" if PAR[(v, x)]["a"] == vanlig else PAR[(v, x)]["a"])
             for x in sorted(skydd, key=lambda x: kort_ordning("skydd", x))]
    lista = korta_listan(kort_, "babyskydd")
    extra = "".join(f'<div class="tankpa">{e(t)}</div>' for t in anm(v, ""))
    marken = [r["s"] for r in rader if r["s"].startswith("Modeller från")]
    if marken:
        extra += f'<div class="warn">Tillverkaren anger bara märken: {e(marken[0].replace("Modeller från ", ""))}. Kontrollera er modell med tillverkaren.</div>'
    per_a: "OrderedDict[str, list[str]]" = OrderedDict()
    for x in sorted(skydd, key=sv_sort):
        per_a.setdefault(PAR[(v, x)]["a"], []).append(x)
    def a_rad(a, xs):
        r0 = next((PAR[(v, x)] for x in xs if PAR[(v, x)].get("p")), None)
        return (f'<tr><td><b>{e(a)}</b>{f"<br>{r0["p"]} kr" if r0 else ""}</td><td>'
                + ", ".join(f'<a href="{slug(x)}/">{e(x)}</a>' for x in xs) + "</td></tr>")
    adaptertab = (f'<h2>Vilken adapter behövs till {e(v)}?</h2><div class="tabwrap"><table class="ftab atab"><tr><th>Adapter</th><th>Babyskydd</th></tr>'
                  + "".join(a_rad(a, xs) for a, xs in sorted(per_a.items(), key=lambda q: -len(q[1]))) + "</table></div>") if skydd else ""
    rubrik = f"Vilka babyskydd passar {v}?"
    desc = f"Babyskydd som passar {v}: {len(skydd)} modeller enligt tillverkarna, bland annat " + ", ".join(skydd[:3]) + ". Se vilken adapter ni behöver och vad den kostar."
    tillv = all(r["st"] == "Tillverkare" for r in rader)
    body = f"""<h1>{e(rubrik)}</h1>
<p class="ingress">{'Godkända enligt tillverkarnas egna listor' if tillv else 'Enligt våra källor'}. Tryck på ett babyskydd för att se vilken adapter ni behöver.</p>
{sak_knapp("v:" + slug(v))}
{aterkall_html(v)}{extra}
{f'<h2>{len(skydd)} babyskydd passar</h2>{lista}' if skydd else ''}
<p class="small">Gäller vagnmodellerna: {e(rader[0]['m'])}. Saknas ert babyskydd har vi ingen källa som visar att det passar. Fråga tillverkaren innan ni köper.</p>
{adaptertab}
<h2>Om vagnen</h2>
{produktkort("vagn", v, "", "", "", True)}
{spec_html(v)}
<p><a href="../../marke/{slug(marke(v))}/barnvagn/">Alla {e(marke(v))}-barnvagnar</a></p>"""
    ld = faq_ld([(rubrik, f"{len(skydd)} babyskydd passar, bland annat " + ", ".join(skydd[:8]) + ".", []),
                 (f"Vilken adapter behövs till {v}?", " ".join(f"{a}: {', '.join(xs[:6])}." for a, xs in list(per_a.items())[:4]), [])]) if skydd else None
    sida(f"passar/{slug(v)}/", f"{v}: babyskydd och adapter som passar – {NAMN}", desc, body,
         [("Start", ""), ("Alla vagnar", "passar/"), (v, None)], ld)


def bygg_skydd(s: str) -> None:
    vagnar = [v for (v, ss) in PAR if ss == s]
    g = gruppera(vagnar)
    lista = korta_listan([produktkort("vagn", v, f"../../passar/{slug(v)}/{slug(s)}/", "", PAR[(v, s)]["a"])
                          for v in sorted(vagnar, key=lambda v: kort_ordning("vagn", v))], "vagnar")
    extra = "".join(f'<div class="tankpa">{e(t)}</div>' for t in anm("", s) if not re.search("Otter|i-Snug|Mico", t))
    rubrik = f"Vilka barnvagnar passar {s}?"
    desc = f"Barnvagnar som passar {s}: {len(vagnar)} vagnar enligt tillverkarna, bland annat " + ", ".join(vagnar[:3]) + ". Se vilken adapter som behövs."
    body = f"""<h1>{e(rubrik)}</h1>
<p class="ingress">Enligt våra källor. Tryck på en vagn för att se vilken adapter ni behöver.</p>
{sak_knapp("s:" + slug(s))}
{aterkall_html(s)}{extra}
<h2>{len(vagnar)} {'vagn' if len(vagnar) == 1 else 'vagnar'} passar</h2>
{lista}
<p class="small">Saknas er vagn har vi ingen källa som visar att den passar. Fråga tillverkaren innan ni köper.</p>
<h2>Om babyskyddet</h2>
{produktkort("skydd", s, "", "", "", True)}
{spec_html(s)}
{SAKERHET_BEG}
<p><a href="../../marke/{slug(marke(s))}/babyskydd/">Alla {e(marke(s))}-babyskydd</a></p>"""
    sida(f"babyskydd/{slug(s)}/", f"{s}: adapter och barnvagnar som passar – {NAMN}", desc, body,
         [("Start", ""), ("Alla vagnar", "passar/"), (s, None)],
         faq_ld([(rubrik, f"{len(vagnar)} {'vagn' if len(vagnar) == 1 else 'vagnar'} enligt våra källor, bland annat " + "; ".join(f"{v} ({PAR[(v, s)]['a']})" for v in vagnar[:6]) + ".", [])]))


def bygg_oversikt() -> None:
    gv = gruppera(VAGNAR)
    gs = gruppera(SKYDD_MED_PAR)
    vl = "".join(f'<h3>{e(m)}</h3><ul class="grid">' + "".join(
        f'<li><a href="{slug(v)}/">{e(v)}<small>{sum(1 for (x, _) in PAR if x == v)} babyskydd passar</small></a></li>'
        for v in vs) + "</ul>" for m, vs in gv.items())
    sl = "".join(f'<h3>{e(m)}</h3><ul class="grid">' + "".join(
        f'<li><a href="../babyskydd/{slug(s)}/">{e(s)}</a></li>' for s in ss) + "</ul>" for m, ss in gs.items())
    body = f"""<h1>Vad passar ihop?</h1>
<p class="ingress">Välj det ni redan har, så ser ni vad som passar till.</p>
<div class="valjruta"><form id="valjare" data-bas="../" autocomplete="off">
<fieldset class="harval"><legend>Vad har ni?</legend><label><input type="radio" name="har" value="vagn" checked><span>Barnvagnen</span></label><label><input type="radio" name="har" value="skydd"><span>Babyskyddet</span></label><label><input type="radio" name="har" value="inget"><span>Inget än</span></label></fieldset>
<div class="bilval"><label>Märke<select name="marke"><option value="">Välj märke</option></select></label><label>Modell<select name="modell" disabled><option value="">Välj modell</option></select></label><button class="btn">Se babyskydd som passar</button></div>
<div class="vrd" id="valjInget" hidden><p>Välj vagn, babyskydd och bil, så får ni en lista där allt passar ihop. Med pris.</p><a class="btn" href="../onskelista/">Bygg ert startpaket</a></div>
<p class="valfel" role="status"></p>
</form></div>
<p>Har ni både vagn och babyskydd? <a href="../#bada">Kolla om de passar ihop</a></p>
<details class="allabil"><summary>Alla {len(VAGNAR)} barnvagnar</summary>{vl}</details>
<details class="allabil"><summary>Alla {len(SKYDD_MED_PAR)} babyskydd</summary>{sl}</details>
<script src="../sokval.js"></script>
<script src="../valj.js"></script>"""
    sida("passar/", f"Vilket babyskydd passar vilken barnvagn? – {NAMN}",
         f"Se vilka babyskydd som passar {len(VAGNAR)} barnvagnar, vilken adapter som behövs och vad den kostar.",
         body, [("Start", ""), ("Alla vagnar", None)])


def kallor_html(nycklar: list[str]) -> str:
    if not nycklar:
        return ""
    return '<p class="src">Källor: ' + " · ".join(
        f'<a href="{e(G.KALLOR[k][1])}" target="_blank" rel="noopener">{e(G.KALLOR[k][0])}</a>' for k in nycklar) + "</p>"


def faq_html(faq: list[tuple]) -> str:
    return '<div class="faq">' + "".join(
        f"<h3>{e(q)}</h3><p>{e(a)}</p>{kallor_html(k)}" for q, a, k in faq) + "</div>"


def faq_ld(faq: list[tuple]) -> dict:
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a, _ in faq]}


def bygg_guide() -> None:
    alla_faq: list[tuple] = []
    for a in G.ARTIKLAR:
        andra = [x for x in G.ARTIKLAR if x is not a]
        delar = []
        for rubrik, stycken, k in a["avsnitt"]:
            h = f"<h2>{e(rubrik)}</h2>"
            for st in stycken:
                if isinstance(st, list):
                    h += '<ul class="punkter">' + "".join(f"<li>{e(x)}</li>" for x in st) + "</ul>"
                else:
                    h += f"<p>{e(st)}</p>"
            delar.append(h + kallor_html(k))
        mer = "".join(f'<a class="kort" href="../{x["slug"]}/"><b>{e(x["titel"])}</b><span>{e(x["kort"])}</span></a>' for x in andra)
        body = f"""<h1>{e(a['titel'])}</h1>
<p class="ingress">{e(a['ingress'])}</p>
{''.join(delar)}
<h2>Vanliga frågor</h2>
{faq_html(a['faq'])}
<h2>Kolla om ert babyskydd passar vagnen</h2>
<p>Välj vagn och babyskydd, så ser du vilken adapter ni behöver och var uppgiften kommer ifrån.</p>
<a class="btn" href="../../passar/">Kolla passform</a>
<h2>Läs mer</h2>{mer}
<p class="small">Uppdaterad {G.UPPDATERAD}. Allmän information som ersätter inte tillverkarens bruksanvisning eller råd från barnavårdscentralen.</p>"""
        ld = [{"@context": "https://schema.org", "@type": "Article", "headline": a["titel"], "description": a["desc"],
               "inLanguage": "sv", "dateModified": date.today().isoformat(),
               "publisher": {"@type": "Organization", "name": NAMN}}, faq_ld(a["faq"])]
        sida(f"guide/{a['slug']}/", f"{a['titel']} – {NAMN}", a["desc"], body,
             [("Start", ""), ("Guide", "guide/"), (a["titel"], None)], ld)
        alla_faq += a["faq"]
    alla_faq += G.EXTRA_FAQ
    kort = "".join(f'<a class="kort" href="{a["slug"]}/"><b>{e(a["titel"])}</b><span>{e(a["kort"])}</span></a>' for a in G.ARTIKLAR)
    body = f"""<h1>Guide: babyskydd, barnvagn och säkerhet</h1>
<p class="ingress">Svar på det man undrar när man ska köpa babyskydd och barnvagn, med källor så att du kan kontrollera själv.</p>
<div class="mer"><a class="kort" href="babyskydd-vanligaste-bilarna/"><b>Babyskydd i Sveriges vanligaste bilar</b><span>Så många är godkända i bilarna svenskarna kör</span></a><a class="kort" href="barnvagnar-som-passar-flest-babyskydd/"><b>Barnvagnarna som passar flest babyskydd</b><span>Rankade efter tillverkarnas listor</span></a><a class="kort" href="hur-lange-babyskydd/"><b>Hur länge kan man använda babyskyddet?</b><span>Längd- och viktgränser per modell</span></a><a class="kort" href="bakatvand-bilbarnstol/"><b>Bakåtvänd bilbarnstol</b><span>Hur länge och upp till vilken längd, per modell</span></a><a class="kort" href="resevagn-handbagage/"><b>Resevagn som handbagage</b><span>Mått hopfälld och vikt per vagn</span></a><a class="kort" href="../marke/"><b>Alla märken</b><span>Cybex, Britax Römer, Maxi-Cosi, Axkid med flera</span></a></div>
<h2>Det här bör du tänka på</h2>
<ul class="punkter">
<li>Passar babyskyddet vagnen? Det avgörs av exakt modell och adapter, inte av märket.</li>
<li>Köper du begagnat? Ett krockat babyskydd ska bytas, och ett skydd har en livslängd.</li>
<li>Barnet ska sitta bakåtvänt minst fyra år, och krockkudden måste vara avstängd.</li>
<li>Kontrollera om modellen är återkallad innan du köper.</li>
</ul>
<h2>Läs guiderna</h2>
{kort}
<h2>Vanliga frågor</h2>
{faq_html(alla_faq)}
<h2>Redo att kolla?</h2>
<a class="btn" href="../passar/">Kolla om det passar</a>
<p class="small">Uppdaterad {G.UPPDATERAD}. Allmän information som ersätter inte tillverkarens bruksanvisning.</p>"""
    sida("guide/", f"Guide: babyskydd, barnvagn och säkerhet – {NAMN}",
         "Svar på vanliga frågor om babyskydd och barnvagn: passform och adapter, köpa begagnat, bakåtvänt i bilen och i-Size. Med källor.",
         body, [("Start", ""), ("Guide", None)], faq_ld(alla_faq))


# ---------- Sidor per bil: vilka babyskydd (och baser) tillverkarna har godkänt i bilen ----------
_bj = ROOT / "data" / "bilar_alla.json"
if not _bj.exists():
    _bj = SITE / "bilar.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from bilformat import packa_upp, rensa  # noqa: E402
BILAR = rensa(packa_upp(json.loads(_bj.read_text(encoding="utf-8")))) if _bj.exists() else {"baser": {}}
# Tillverkarna stavar bilmärken olika. Samma lista (MARKFIX) finns i site/index.html.
MARKFIX = json.loads(re.sub(r"([{,])(\w+):", r'\1"\2":', re.search(r"const MARKFIX=(\{.*?\});", INDEX).group(1)).replace("'", '"'))
for _v in BILAR.get("baser", {}).values():
    for _r in _v.get("bilar", []):
        _r[0] = MARKFIX.get(_r[0], _r[0])
BILBAS = json.loads(re.search(r"/\*BILBAS\*/(.*?)/\*/BILBAS\*/", INDEX, re.S).group(1))
for _s, _bb in BILAR.get("skydd", {}).items():
    BILBAS.setdefault(_s, [])
    BILBAS[_s] += [b for b in _bb if b not in BILBAS[_s]]
KAROSS = r"suv|sedan|kombi|halvkombi|cabriolet|cabrio|coup[ée]|convertible|minibus|compact-suv|crossover/cuv|crossover|cuv|mpv|fastback|pickup|van|hatch|hatchback|estate|saloon|limousine|\d ?dr|mk ?\d+"


# Modeller där siffran eller bokstaven efter namnet är en generation. Ioniq 5, Model 3 och ID 3 är egna bilar och får inte stå här.
GEN_SIFFRA = (r"golf(?: plus| variant)?|polo|caddy|jetta|octavia|fabia|superb|megane|scenic|grand scenic|twingo|espace|laguna|captur|duster|sandero|"
              r"cr-v|hr-v|civic|city|discovery|freelander|fortwo|countryman|giulietta|range rover velar")
GEN_BOKSTAV = {"astra": "FGHJKL", "corsa": "ABCDEF", "zafira": "ABC", "vectra": "ABC", "insignia": "AB", "meriva": "AB", "mokka": "AB",
               "agila": "AB", "omega": "AB", "vivaro": "ABC", "combo": "BCDE"}
ROMERSK = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "x": 10, "xi": 11}


def bil_utan_generation(m: str, mk: str) -> tuple[str, str]:
    """(modellen utan generation, generationen). Maxi-Cosi skriver Golf 7, Joie Golf och Swandoo Golf VII. Det är samma bil."""
    t, gen = re.sub(r"\s+", " ", m).strip(), ""
    enkel = lambda x: unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode()  # noqa: E731
    t = re.sub(r"(?i)\bfreelander2\b", "Freelander 2", t)
    if g := re.search(rf"(?i)^((?:{GEN_SIFFRA}))\s+(\d{{1,2}})(?:th gen\.?)?(?![\w-])", enkel(t)):
        t, gen = t[:g.end(1)] + t[g.end():], g.group(2)
    elif mk in ("Opel", "Vauxhall") and (g := re.search(r"\b([A-L])(?=$|[ *(])", t)) and g.group(1) in GEN_BOKSTAV.get(t.split(" ")[0].lower(), ""):
        t, gen = t[:g.start()] + t[g.end():], g.group(1)
    elif mk in ("Audi", "Volkswagen") and (g := re.search(r"(?i)(?<=[\s(])([BCD]\d)(?=$|[ )*-])", t)) and re.match(r"(?i)(a[3-8]|s[4-8]|rs ?[4-7]|passat)\b", t):
        t, gen = t[:g.start()] + t[g.end():], g.group(1).upper()
    elif (g := re.search(r"(?i)(?<=\s)(ii|iii|iv|vi|vii|viii|ix|xi|v|x|i)(?=$|[ (*])", t)) and not re.search(r"(?i)\b(model|serie|series|mokka|crossland|grandland|tiguan|aygo|corolla)\b", t[:g.start()]) and (
            g.group(1).lower() != "x" or re.match(r"(?i)civic\b", t)):  # C5 X, 500 X och Mark X är egna bilar
        gen = str(ROMERSK[g.group(1).lower()])
        t = t[:g.start()] + t[g.end():]
    return re.sub(r"\s+", " ", t).strip(), gen


# Modeller som bara finns som elbil: "ID3 EV" och "ID.3" är samma bil. Focus EV och Focus är däremot olika bilar.
BARA_EL = {"BYD": r"atto 3", "Chevrolet": r"bolt", "Lynk & Co": r"(?:lynk )?(?:& co )?02", "MG": r"4|s5", "Nissan": r"leaf", "Skoda": r"enyaq", "Volkswagen": r"id\.? ?\d"}
# Ordet för kombi skiljer mellan listorna. (märke, modell) -> ordet vi använder.
KOMBIORD = {("Alfa Romeo", "156"): "Sportswagon", ("Chevrolet", "Cruze"): "Station Wagon", ("Citroën", "C5"): "Touring", ("Fiat", "Tipo"): "Station Wagon",
            ("Ford", "Escort"): "Combi", ("Ford", "Focus"): "Combi", ("Ford", "Mondeo"): "Combi", ("Kia", "Optima"): "Sportswagon",
            ("Opel", "Astra"): "Wagon", ("Subaru", "Legacy"): "Wagon", ("Toyota", "Avensis"): "Touring", ("Mercedes-Benz", "E-Class"): "Combi"}


def bil_stavning(m: str, mk: str) -> str:
    """Samma bil med olika stavning i tillverkarnas listor får ett namn."""
    t = m
    if mk in BARA_EL:
        t = re.sub(rf"(?i)^((?:{BARA_EL[mk]}))\s+(?:b?ev)\b", r"\1", t)
    for (mm, mod), ordet in KOMBIORD.items():
        if mm == mk:
            t = re.sub(rf"(?i)^({re.escape(mod)}(?: [A-L])?)\b((?:(?!cross).)*?)\s(?:station ?wagon|sports? ?wagon|stw|sw|wagon|combi|touring)\b", rf"\1\2 {ordet}", t)
    if mk == "Hyundai":
        t = re.sub(r"(?i)^kona elektro\b", "Kona Electric", t)
    if mk == "Mini":
        t = re.sub(r"(?i)^(?:mini )?(?:hatch hatchback|hatchback)\b", "Hatch", t)
    if mk == "Nissan":
        t = re.sub(r"(?i)^micra c ?\+ ?c\b", "Micra CC", t)
    if mk == "Polestar":  # "Polestar 2" och "2"
        t = re.sub(r"(?i)^polestar (?=\d)", "", t)
    if mk == "Saab":  # "93" och "9-3"
        t = re.sub(r"^(New )?9([357])(?=$| )", r"\g<1>9-\2", t)
    if mk in ("Nissan", "Toyota"):  # "2013 Verso"
        t = re.sub(r"^(?:19|20)\d\d (?=[A-Z])", "", t)
    if mk == "DS":
        t = t.replace("Nº", "N°")
    if mk == "Volkswagen":
        t = re.sub(r"(?i)\bmaxilife\b", "Maxi Life", t)
        t = re.sub(r"(?i)^id[. ]?\s?(\d)\b", r"ID.\1", t)  # Volkswagen skriver ID.3
    if mk == "Audi":  # "A4/S4 Avant", "A4, S4, RS4 Limousine", "A4 Limo"
        t = re.sub(r"(?i)^(A\d|Q\d|TT)\s*[/,].*?(?=\s(?:avant|sportback|allroad|limousine|saloon|cabriolet|coup)|$)", r"\1", t)
        t = re.sub(r"(?i)\s(l?imo)\b", "", t)
        t = re.sub(r"(?i)\ballroad quattro\b", "Allroad", t)
    if mk == "BMW":
        t = re.sub(r"(?i)^([1-8])er\b", r"\1 Serie", t)
        t = re.sub(r"(?i)^([1-8])(?= ?(?:$|gt\b|\d ?door|touring|active|gran|phev|hybrid))\s?", r"\1 Serie ", t)
        t = re.sub(r"(?i)\bgran turismo\b", "GT", t)
    if mk == "Mercedes-Benz":
        t = re.sub(r"(?i)^([abcegrsvx])(?:-| )?(?:class|klasse)\b", lambda g: g.group(1).upper() + "-Class", t)
        t = re.sub(r"^([ABCEGRSVX])(?=$| \()", r"\1-Class", t)
    if mk == "Kia":
        t = re.sub(r"(?i)\bcee[^a-z0-9]{0,3}d\b", "Ceed", t)
        t = re.sub(r"(?i)\bceed sw\b", "Ceed Sportswagon", t)
    if mk == "Opel":  # Corsa/Corsa-e och Mokka/Mokka-e gäller båda
        t = re.sub(r"(?i)^(corsa|mokka)\s*/.*$", r"\1", t)
    t = re.sub(r"(?i)^(espace)\s*/\s*grand espace", r"\1", t)
    t = re.sub(r"(?i)(?<=\S)[ -]\(?\b[2-5][ -]?(?:doors?|drs?)\b\)?", " ", t)
    t = re.sub(r"\s+", " ", t)
    t = re.sub(r"(?i)(?<=\S)[ -]\(?\b[2-9] ?-?(?:seats?|seaters?)\b\)?", " ", t)
    t = re.sub(r"(?i)\s(?:fl\d?|flii|new manual|new user manual)\b", " ", t)
    # Årtal efter namnet är årsmodellen, men Peugeot 2008 är en bil.
    t = re.sub(r"(?<=\S)\s(?:19|20)\d\d\b" if mk != "Peugeot" else r"(?<=\S)\s(?:199\d|20[012][0-79]|2018|2028)\b", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def bil_stada(m: str, mk: str = "") -> str:
    if mk:
        m = bil_utan_generation(bil_stavning(m, mk), mk)[0] or m
    t = bil_stada_namn(m)
    return STAVNING.get((mk, slug(t)), t) if mk else t


STAVNING: dict[tuple[str, str], str] = {}  # (märke, nyckel) -> vanligaste stavningen när bara mellanslag och bindestreck skiljer


def lar_stavning() -> None:
    antal: dict = {}
    for v in BILAR["baser"].values():
        for r in v.get("bilar", []):
            t = bil_stada(r[1], r[0])
            d = antal.setdefault((r[0], slug(t).replace("-", "")), {})
            d[t] = d.get(t, 0) + 1
    # 9-3 och 93 är samma Saab, men för andra märken måste det finnas en bokstav.
    for (mk, k), d in antal.items():
        nycklar = {slug(t) for t in d}
        if len(nycklar) > 1 and (re.search("[a-z]", k) or mk == "Saab"):
            bast = max(d, key=lambda t: (d[t], t))
            for n in nycklar:
                STAVNING[(mk, n)] = bast


def bil_stada_namn(m: str) -> str:
    """Modellnamn utan kaross och generation, så att samma bil från olika listor hamnar på samma sida."""
    t = re.sub(r"\(.*?\)", " ", m)
    t = re.sub(rf"(?i)\b({KAROSS})\b", " ", t)
    t = re.sub(r"(?i)\bseries\b", "serie", t)
    t = re.sub(r"(?i)cross[- ]count(r)?y", "Cross Country", t)
    t = re.sub(r"(?i)\b(facelift|lci|fl|phase \d)\b", " ", t)
    t = re.sub(r"(?i)\b([a-z]{3,})-class\b", r"\1", t)
    ord_ = re.sub(r"\s+", " ", t.replace(" - ", " ")).strip(" ,-/").split(" ")
    ut = ord_[:1]
    for i, w in enumerate(ord_[1:], 1):
        # Chassikoder (W 205, F30, X 247) och romerska generationer (Golf VII) slås ihop med modellen.
        # Årsmodellerna på sidan skiljer generationerna åt.
        if re.fullmatch(r"(?i)[a-z]{1,2}-?\d{2,3}", w) or re.fullmatch(r"(?i)[a-z](/[a-z0-9 ]+)+|\S*\d{3}/\S*", w):
            continue
        if w.lower() == "class" and len(ord_[i - 1]) >= 3:
            continue
        if re.fullmatch(r"\d{3}", w):
            continue
        if re.fullmatch(r"(?i)[a-z]{1,2}", w) and i + 1 < len(ord_) and re.fullmatch(r"\d{3}", ord_[i + 1]):
            continue
        if re.fullmatch(r"(?i)ii|iii|iv|vi|vii|viii|ix|v|i", w) and ord_[i - 1].lower() != "model":
            continue
        ut.append(w)
    return re.sub(r"\s+", " ", " ".join(ut)).strip(" ,-/") or m


def bil_nyckel(m: str, mk: str = "") -> str:
    return slug(bil_stada(m, mk))


lar_stavning()


def plats_text(p: list) -> str:
    h = set(p).__contains__
    t = []
    if h(1):
        t.append("framsätet")
    if h(2) and h(4):
        t.append("båda ytterplatserna i baksätet")
    elif h(2) or h(4):
        t.append("en av ytterplatserna i baksätet")
    if h(3):
        t.append("mittplatsen i baksätet")
    if h(5) and h(7):
        t.append("båda ytterplatserna i tredje raden")
    elif h(5) or h(7):
        t.append("en av ytterplatserna i tredje raden")
    if h(6):
        t.append("mittplatsen i tredje raden")
    return (", ".join(t[:-1]) + " och " + t[-1]) if len(t) > 1 else (t[0] if t else "")


def ar_text(f, t) -> str:
    if not f:
        return "årsmodell anges inte i listan"
    return f"{f}–{t}" if t else f"{f} och senare"


# Stolar som klarat Plustestet enligt VTI:s egen lista (bara exakta namn, inga gissningar på varianter).
PLUSTEST_KALLA = "https://www.vti.se/en/services/laboratory-and-testing/crash-safety-testing/child-restraint-systems/the-plus-test/plus-tested-models"
PLUSTEST = {"Axkid ONE 2": "VTI-0037", "Axkid ONE+ 2": "VTI-0037", "Axkid ONE 3": "VTI-0037", "Axkid ONE+ 3": "VTI-0037",
            "Axkid Minikid 3": "VTI-0041", "Axkid Minikid 4": "VTI-0041", "Axkid Minikid 2": "VTI-0008",
            "Axkid Minikid 1": "VTI-0008", "Axkid Movekid": "VTI-0046", "Axkid Spinkid": "VTI-0049",
            "Axkid Spinkid 2": "VTI-0049", "Axkid Wolmax": "VTI-0018", "Britax Römer Max-Safe Pro": "VTI-0044", "Britax Römer Safe-Way M": "VTI-0044",
            "BeSafe Stretch² och Stretch B": "VTI-0040, VTI-0042", "BeSafe Beyond² med Beyond Base": "VTI-0045"}

# Råd vid begagnatköp. Källor: NTF (köp av någon du litar på, aldrig krockad, prova i bilen),
# Forbrugerrådet Tænk (kolla godkännandeetikett och sprickor), NTF via Dagens PS (R44 får användas men säljs inte nya sedan sept 2024).
SAKERHET_BEG = (
    '<details class="box beg-sak"><summary><b>Köper ni babyskydd eller bilbarnstol begagnat?</b> Gå igenom det här först</summary><ul>'
    '<li><b>Fråga om stolen har varit med i en krock.</b> En stol som varit med i en krock ska inte användas, även om den ser hel ut. Köp helst av någon ni litar på.</li>'
    '<li><b>Leta upp godkännandeetiketten.</b> Den ska visa R129 (i-Size) eller R44/04. R44-stolar får fortfarande användas, men har inte fått säljas nya i butik sedan september 2024.</li>'
    '<li><b>Kolla tillverkningsåret.</b> Tillverkaren anger i bruksanvisningen eller på stolen hur länge den får användas. Är stolen äldre än så, köp inte.</li>'
    '<li><b>Titta efter sprickor och skador</b>, även under klädseln. Kontrollera att selen och spännet fungerar.</li>'
    '<li><b>Se till att den passar er bil</b> enligt tillverkarens lista, och prova den i bilen före köp. Saknas bruksanvisningen kan den oftast laddas ner från tillverkaren.</li>'
    '</ul><p class="small">Källor: <a href="https://fyrbodal.ntf.se/media/39065/bibtipsweb.pdf" target="_blank" rel="noopener">NTF</a>, '
    '<a href="https://taenk.dk/forbrugerliv/familieliv/brugte-autostole-er-de-sikre" target="_blank" rel="noopener">Forbrugerrådet Tænk</a>, '
    '<a href="https://www.dagensps.se/motor/nya-regler-for-bilbarnstolar-sa-valjer-du-ratt/" target="_blank" rel="noopener">NTF via Dagens PS</a>.</p></details>')

_sp = ROOT / "data" / "specs.json"
SPECS = json.loads(_sp.read_text(encoding="utf-8")).get("produkter", {}) if _sp.exists() else {}


def cm(r):
    return f"{r[0]}–{r[1]} cm"


def spec_kort(n: str) -> str:
    s = SPECS.get(n)
    if not s:
        return ""
    d = []
    if s.get("lang"):
        d.append(f"Barnets längd {cm(s['lang'])}")
    if s.get("vikt"):
        d.append(f"max {str(s['vikt']).replace('.', ',')} kg")
    return ", ".join(d)


def spec_html(n: str) -> str:
    """Faktaruta från tillverkaren och hur länge produkten kan användas."""
    s = SPECS.get(n)
    if not s:
        return ""
    if s["typ"] == "vagn":
        rad = [(a_, b_) for a_, b_ in (("Gäller", s.get("galler")), ("Mått hopfälld", s.get("ihop")), ("Vagnens vikt", (str(s["vikt_vagn"]).replace(".", ",") + " kg") if s.get("vikt_vagn") else None),
               ("Total produktvikt", (str(s["vikt_total"]).replace(".", ",") + " kg") if s.get("vikt_total") else None),
               ("Ramens vikt", (str(s["ram"]).replace(".", ",") + " kg") if s.get("ram") else None),
               ("Barnets vikt", f"max {s['barn_max']} kg" if s.get("barn_max") else None), ("Ålder", s.get("alder")), ("Handbagage på flyg", s.get("kabin"))) if b_]
        tab = "".join(f"<tr><th>{e(a_)}</th><td>{e(b_)}</td></tr>" for a_, b_ in rad)
        not_ = f'<p class="small">{e(s["not"])}</p>' if s.get("not") else ""
        return (f'<div class="box fakta"><h2>Mått och vikt enligt tillverkaren</h2><table class="ftab">{tab}</table>{not_}'
                f'<p class="small">Kolla alltid ert flygbolags mått för handbagage. Källa: <a href="{e(s["kalla"])}" target="_blank" rel="noopener">{e(marke(n))}</a>.</p></div>')
    rad = []
    if s.get("galler"):
        rad.append(("Gäller", s["galler"]))
    if s.get("lang"):
        rad.append(("Barnets längd", cm(s["lang"])))
    if s.get("vikt"):
        v = str(s["vikt"]).replace(".", ",")
        rad.append(("Barnets vikt", f"{str(s['vikt_min']).replace('.', ',')}–{v} kg" if s.get("vikt_min") else f"max {v} kg"))
    if s.get("alder"):
        rad.append(("Ålder, ungefär", s["alder"]))
    riktn = []
    if s.get("bak"):
        riktn.append(f"bakåtvänt {cm(s['bak'])}")
    if s.get("bak_kg"):
        riktn.append(f"bakåtvänt {s['bak_kg'][0]}–{s['bak_kg'][1]} kg")
    if s.get("fram"):
        riktn.append(f"framåtvänt {cm(s['fram'])}")
    if riktn:
        rad.append(("Åkriktning", ", ".join(riktn)))
    if s.get("egen_vikt"):
        rad.append(("Produktens vikt", str(s["egen_vikt"]).replace(".", ",") + " kg"))
    if s.get("matt"):
        rad.append(("Mått", s["matt"]))
    for k, t in (("montering", "Montering"), ("godk", "Godkänd enligt"), ("livslangd", "Livslängd enligt tillverkaren")):
        if s.get(k):
            rad.append((t, s[k]))
    tab = "".join(f"<tr><th>{e(a)}</th><td>{e(b)}</td></tr>" for a, b in rad)
    hur = ""
    if s.get("lang") or s.get("vikt"):
        gr = " eller ".join(x for x in (f"{s['lang'][1]} cm långt" if s.get("lang") else "",
                                           f"väger {str(s['vikt']).replace('.', ',')} kg" if s.get("vikt") else "") if x)
        hur = (f'<p><b>Hur länge kan den användas?</b> Tills barnet {"är " if s.get("lang") else ""}{e(gr)}'
               f'{", det som kommer först" if s.get("lang") and s.get("vikt") else ""}. Det är tillverkarens gräns.</p>')
    if s.get("fram"):
        hur += f'<p class="small">Framåtvänt först från {s["fram"][0]} cm enligt tillverkaren. NTF rekommenderar att barn åker bakåtvänt till 4–5 års ålder.</p>'
    elif s.get("bak") and s["bak"][1] >= 105:
        hur += '<p class="small">Stolen är bara bakåtvänd. NTF rekommenderar bakåtvänt åkande till 4–5 års ålder.</p>'
    not_ = f'<p class="small">{e(s["not"])}</p>' if s.get("not") else ""
    return (f'<div class="box fakta"><h2>Fakta från tillverkaren</h2><table class="ftab">{tab}</table>{hur}{not_}'
            f'<p class="small">Källa: <a href="{e(s["kalla"])}" target="_blank" rel="noopener">{e(marke(n))}</a>. Följ alltid bruksanvisningen.</p></div>')


# Vanliga bilar i Sverige, visas först på stolarnas sidor. (märke, modellens nyckel)
VANLIGA_MODELLER = [("Volvo", x) for x in ("v60", "xc60", "v90", "xc40", "ex30", "ex40", "v70", "xc90")] + [
    ("Volkswagen", x) for x in ("golf", "id-4", "id4", "id-3", "id3", "id-7", "passat", "tiguan", "polo")] + [
    ("Tesla", "model-y"), ("Tesla", "model-3"), ("Toyota", "rav4"), ("Toyota", "rav-4"), ("Toyota", "corolla"), ("Toyota", "yaris"), ("Kia", "niro"), ("Kia", "ceed"),
    ("Skoda", "octavia"), ("Skoda", "enyaq"), ("Audi", "a4"), ("Audi", "a6"), ("Audi", "q4-e-tron"), ("BMW", "3-serie"), ("BMW", "x3"), ("BMW", "i4"), ("Mercedes-Benz", "c-class"),
    ("Polestar", "2"), ("Nissan", "qashqai"), ("Peugeot", "3008"), ("Ford", "focus"), ("Hyundai", "kona")]


# BIL_SIDOR[(märke, nyckel)] = {"namn": visningsnamn, "baser": {bas: [rader]}}
BIL_SIDOR: "OrderedDict[tuple[str, str], dict]" = OrderedDict()
SKYDD_FOR_BAS: dict[str, list[str]] = {}
GAMLA_BILAR: dict[tuple[str, str], str] = {}  # sidor som har slagits ihop med en annan
for _s, _bb in BILBAS.items():
    for _b in _bb:
        SKYDD_FOR_BAS.setdefault(_b, []).append(_s)
for _bas, _v in BILAR.get("baser", {}).items():
    _stol = _v.get("typ") == "bilbarnstol"
    if _bas not in SKYDD_FOR_BAS and not _stol:
        continue
    for _r in _v.get("bilar", []):
        _k = (_r[0], bil_nyckel(_r[1], _r[0]))
        if not _k[1]:
            continue
        _sd = BIL_SIDOR.setdefault(_k, {"namn": [], "baser": {}, "stolar": {}})
        _gammal = bil_nyckel(_r[1])
        if _gammal and _gammal != _k[1]:
            GAMLA_BILAR[(_k[0], _gammal)] = _k[1]
        _sd["namn"].append(bil_stada(_r[1], _r[0]))
        _sd["stolar" if _stol else "baser"].setdefault(_bas, []).append(_r)
# "Berlingo SB!" var en varning som blev en egen sida. De adresserna skickas till rätt bil.
for _mk, _n in (("Citroën", "berlingo berlingo-multispace c3-picasso c4-g-picasso c4-picasso xsara-picasso"), ("Ford", "c-max edge"), ("Kia", "carens"),
                ("Peugeot", "3008 5008 partner-teepee"), ("Renault", "megane scenic"), ("Seat", "alhambra"), ("Toyota", "2013-verso verso"),
                ("Volkswagen", "sharan touran caddy-maxilife")):
    for _x in _n.split():
        _ny = {"2013-verso": "verso", "caddy-maxilife": "caddy-maxi-life"}.get(_x, _x)
        if (_mk, _ny) in BIL_SIDOR:
            GAMLA_BILAR[(_mk, _x + "-sb")] = _ny
for _sd in BIL_SIDOR.values():
    # Kortaste vanliga stavningen blir sidans namn ("XC60" före "XC60 Recharge").
    _sd["namn"] = sorted(_sd["namn"], key=lambda n: (-_sd["namn"].count(n), len(n)))[0]


def bil_variant(modell: str, mk: str) -> dict:
    """Kaross, antal säten och dörrar när tillverkaren skriver ut det. Sidan slår ihop varianterna, så de måste gå att skilja åt."""
    m, ut = modell.lower(), {}
    if gen := bil_utan_generation(bil_stavning(modell, mk), mk)[1]:
        ut["generation"] = f"generation {gen}"
    for ordet, namn in ((r"coup[eé]", "coupé"), (r"cabrio(let)?|convertible", "cabriolet"), (r"kombi|estate", "kombi"),
                        (r"sedan|saloon|limousine", "sedan"), (r"halvkombi|hatch(back)?", "halvkombi"),
                        (r"[a-z-]*suv|crossover|mpv|van|minibus", "suv eller minibuss")):
        if re.search(rf"(?<![a-zé]){ordet}(?![a-zé])" if "|" not in ordet else rf"(?<![a-zé])(?:{ordet})(?![a-zé])", m):
            ut["kaross"] = namn
            break
    if t := re.search(r"(?<!\d)([2-9])\s*-?\s*seat", m):
        ut["säten"] = f"{t.group(1)}-sitsig"
    if t := re.search(r"(?<![\d.])([2-5])[\s-]?d(?:oo)?rs?\b", m):
        ut["dörrar"] = f"{t.group(1)}-dörrars"
    if "(verso)" in m:
        ut["modell"] = "Verso"
    return ut


VARIANT: dict[int, str] = {}  # id(rad) -> "kombi", när godkännandet bara gäller den varianten


def markera_varianter(sd: dict) -> None:
    """Märker godkända rader som bara gäller en variant av bilen, när samma lista (eller en annan) har fler varianter samma år."""
    alla = set()
    for grupp in ("baser", "stolar"):
        for b, rs in sd[grupp].items():
            for r in rs:
                for dim, x in bil_variant(r[1], r[0]).items():
                    alla.add((BILAR["baser"][b].get("marke", ""), dim, x, r[2] or 0, r[3] or 9999))
    per_dim: dict[str, list] = {}
    for q in alla:
        per_dim.setdefault(q[1], []).append(q)
    smal = {"coupé", "cabriolet"}
    for grupp in ("baser", "stolar"):
        for b, rs in sd[grupp].items():
            mk = BILAR["baser"][b].get("marke", "")
            ja = [(r, bil_variant(r[1], r[0])) for r in rs if r[4]]
            for r, v in ja:
                f, t = r[2] or 0, r[3] or 9999
                ord_ = [v["modell"]] if "modell" in v else []
                mjuk = []  # en vanlig kaross när bara cabriolet eller coupé saknas: skrivs ut, men stoppar inte svaret
                for dim in ("generation", "kaross", "säten", "dörrar"):
                    x = v.get(dim)
                    if not x:
                        continue
                    for m2, _, y, f2, t2 in per_dim.get(dim, []):
                        a, z = max(f, f2), min(t, t2)
                        if y == x or a > z:
                            continue
                        if dim == "kaross" and not {x, y} & smal and (mk != m2 or "suv eller minibuss" in (x, y)):
                            continue
                        if dim != "kaross" and mk != m2:
                            continue
                        if not any((v2.get(dim) or y) == y and (q[2] or 0) <= a and (q[3] or 9999) >= z for q, v2 in ja):
                            if dim == "kaross" and y in smal and x not in smal:
                                mjuk = [x]
                                continue
                            ord_.append(x)
                            break
                if ord_:
                    VARIANT[id(r)] = " ".join(ord_)
                elif mjuk:
                    VARIANT[id(r)] = "~" + mjuk[0]


for _sd in BIL_SIDOR.values():
    markera_varianter(_sd)


def variant_txt(r: list) -> str:
    return f". Gäller {VARIANT[id(r)].lstrip('~')}" if id(r) in VARIANT else ""


def bil_godkand(sd: dict) -> list[str]:
    ok = [s for s, bb in BILBAS.items() if any(any(r[4] for r in sd["baser"].get(b, [])) for b in bb)]
    return sorted(ok, key=lambda s: (ny_prod("skydd", s) is None, sv_sort(s)))


def godkanda_ar(sd: dict, s: str) -> str:
    """Årsmodellerna som babyskyddet är godkänt för i bilen, hopslagna när de hänger ihop."""
    return ar_spann([r for b in BILBAS.get(s, []) for r in sd["baser"].get(b, [])])


def ar_spann(rader: list) -> str:
    sp = sorted((r[2], r[3] or 9999) for r in rader if r[4] and r[2])
    ut: list[list[int]] = []
    for f, t in sp:
        if ut and f <= ut[-1][1] + 1:
            ut[-1][1] = max(ut[-1][1], t)
        else:
            ut.append([f, t])
    return ", ".join(f"{f} och senare" if t == 9999 else str(f) if f == t else f"{f}–{t}" for f, t in ut)


def bygg_bil(mk: str, nyckel: str, sd: dict) -> None:
    bil = f"{mk} {sd['namn']}"
    ok = bil_godkand(sd)
    marken = sorted({marke(s) for s in ok}, key=sv_sort)
    delar = []
    for bas in sorted(sd["baser"], key=lambda b: (sv_sort(BILAR["baser"][b].get("marke", "")), sv_sort(b))):
        rader = sorted(sd["baser"][bas], key=lambda r: (r[2] or 0, r[1]))
        kalla = BILAR["baser"][bas].get("kalla", "")
        skydd = SKYDD_FOR_BAS[bas]
        li = []
        sedda = set()
        for r in rader:
            k = (r[1] if r[4] else "", r[2], r[3], tuple(r[4]), VARIANT.get(id(r)))
            if k in sedda:
                continue
            sedda.add(k)
            namn = r[1] if bil_stada_namn(r[1]) != sd["namn"] else ""
            txt = ("Godkänd i bilen. Tillverkaren anger inte vilka platser, se bilens instruktionsbok" if r[4] == [0]
                   else f"Godkänd på {plats_text(r[4])}" if r[4] else "Inte godkänd i den här bilen")
            extra = (". Har bilen förvaringsfack i golvet, fråga bilens tillverkare först" if len(r) > 5 and r[5] else "")
            extra += (f". Tillverkarens anmärkning: {r[6]}" if len(r) > 6 and r[6] else "")
            extra = variant_txt(r) + extra
            li.append(f'<li class="{"ja" if r[4] else "nej"}"><b>{e(ar_text(r[2], r[3]))}{(" · " + e(namn)) if namn else ""}</b>{e(txt + extra)}.</li>')
        lankar = ", ".join(
            (f'<a href="../../../babyskydd/{slug(x)}/">{e(x)}</a>' if x in SKYDD_MED_PAR else e(x)) for x in skydd)
        status = "godkänd" if any(r[4] for r in rader) else "inte godkänd"
        delar.append((BILAR["baser"][bas].get("marke", ""), f'<details class="box bilbas"><summary><b>{e(bas)}</b> <span class="small">{status}</span></summary>'
                     f'<p class="small">Används med: {lankar}. <a href="../../../stol/{slug(bas)}/">Alla bilar för {e(bas)}</a></p>'
                     f'<ul class="arlista">{"".join(li)}</ul><p class="small">Källa: <a href="{e(kalla)}" target="_blank" rel="noopener">'
                     f'{e(BILAR["baser"][bas].get("marke", ""))}s lista över bilar</a></p>{kop_basen(bas) if any(r[4] for r in rader) else ""}</details>'))
    kop = []
    for s in sorted(ok, key=lambda x: kort_ordning("skydd", x)):
        href = f"../../../babyskydd/{slug(s)}/" if s in SKYDD_MED_PAR else ""
        ar = godkanda_ar(sd, s)
        kop.append(produktkort("skydd", s, href, "", f"Årsmodell {ar}" if ar else "Listan anger ingen årsmodell"))
    delar_html, forra = "", None
    for m, d in delar:
        if m != forra:
            delar_html += f"<h3>{e(m)}</h3>"
            forra = m
        delar_html += d
    stolar = []
    antal_pt = sum(1 for x in sd["stolar"] if x in PLUSTEST)
    for stol in sorted(sd["stolar"], key=lambda x: (x not in PLUSTEST, ny_prod("stol", x) is None, sv_sort(x))):
        li, sedda = [], set()
        for r in sorted(sd["stolar"][stol], key=lambda r: (r[2] or 0, r[1])):
            if not r[4]:
                continue
            anm6 = r[6] if len(r) > 6 and r[6] else ""
            k = (r[2], r[3], tuple(r[4]), anm6, VARIANT.get(id(r)))
            if k in sedda:
                continue
            sedda.add(k)
            ptxt = ("Godkänd i bilen. Tillverkaren anger inte vilka platser, se bilens instruktionsbok" if r[4] == [0]
                    else f"Godkänd på {plats_text(r[4])}") + variant_txt(r) + (f" ({anm6})" if anm6 else "")
            li.append(f'<li class="ja"><b>{e(ar_text(r[2], r[3]))}</b>{e(ptxt)}.</li>')
        kalla = BILAR["baser"][stol].get("kalla", "")
        pt = PLUSTEST.get(stol)
        pt_html = (f' <a class="badge ok" href="{PLUSTEST_KALLA}" target="_blank" rel="noopener" title="Godkänd i VTI:s Plustest, nr {pt}">Plustestad</a>' if pt else "")
        pris_txt = pris_html("stol", stol, True).replace('<span class="small">', " · ").replace("</span>", "").strip()
        np_ = ny_prod("stol", stol)
        spann = ar_spann(sd["stolar"][stol])
        ar_txt = (f"Årsmodell {spann}" if spann else "Listan anger ingen årsmodell") + (f' · Säljs hos {e(butik(np_["u"]))}' if np_ else "")
        stolar.append(f'<details class="rad"><summary><span class="namn">{e(stol)}{pt_html}<small>{ar_txt}{pris_txt}</small></span></summary>'
                      f'<ul class="arlista">{"".join(li)}</ul>{kop_stol(stol)}'
                      f'<p class="small">Källa: <a href="{e(kalla)}" target="_blank" rel="noopener">{e(BILAR["baser"][stol].get("marke", ""))}s fordonslista</a> · <a href="../../../stol/{slug(stol)}/">Alla bilar för stolen</a></p></details>')
    stol_html = (f'<section class="sekt" id="stolar"><h2>{len(stolar)} {'bilbarnstol är godkänd' if len(stolar) == 1 else 'bilbarnstolar är godkända'}</h2><p class="small">För barn som har vuxit ur babyskyddet. Tryck på en stol för årsmodeller, platser och köplänk.</p>'
                 f'<div class="radlista">' + "".join(stolar[:8]) + '</div>'
                 + (f'<details class="fler"><summary>Visa {len(stolar) - 8} till</summary><div class="radlista">' + "".join(stolar[8:]) + '</div></details>' if len(stolar) > 8 else '')
                 + ('<details class="info"><summary>Vad betyder Plustestad?</summary><p>Stolen har klarat VTI:s Plustest, ett frivilligt svenskt krocktest med högre krav på skydd av barnets nacke än lagkravet.</p></details>' if antal_pt else "")
                 + '</section>') if stolar else ""
    rubrik = f"Vilka babyskydd och bilbarnstolar passar i {bil}?"
    if ok:
        ingress = "Godkända enligt tillverkarnas egna listor. Kolla att er årsmodell står med."
        desc = (f"{len(ok)} babyskydd och {len(sd['stolar'])} bilbarnstolar är godkända i {bil} enligt tillverkarnas listor: "
                + ", ".join(ok[:4]) + ". Se Isofix-bas, platser i bilen och årsmodeller.")
    elif not sd["baser"]:
        ingress = f"Vi har inga babyskyddslistor för {e(bil)} än, men tillverkarnas listor över bilbarnstolar finns nedanför."
        desc = f"Vilka bilbarnstolar som får sitta i {bil}, och på vilka platser, enligt tillverkarens lista."
    else:
        ingress = (f"{e(bil)} finns med på tillverkarnas listor, men ingen av baserna är godkänd i den. "
                   "Kolla bilens instruktionsbok eller fråga tillverkaren av babyskyddet.")
        desc = f"Tillverkarnas listor för babyskydd i {bil}: vilka baser som är godkända och vilka som inte är det."
    flikar = ('<div class="tvaval" id="flikar" role="group" aria-label="Vad letar ni efter?"><button type="button" data-f="babyskydd" aria-pressed="true">Babyskydd</button><button type="button" data-f="stolar" aria-pressed="false">Bilbarnstol</button></div>'
              if ok and stolar else "")
    flikjs = ("""<script>(function(){var f=document.getElementById('flikar');function v(k){['babyskydd','stolar'].forEach(function(x){document.getElementById(x).hidden=x!==k});f.querySelectorAll('button').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.f===k)})}
f.addEventListener('click',function(e){var b=e.target.closest('button');if(b){v(b.dataset.f);history.replaceState(null,'','#'+b.dataset.f)}});v(location.hash==='#stolar'?'stolar':'babyskydd')})()</script>""" if flikar else "")
    body = f"""<h1>{e(rubrik)}</h1>
<p class="ingress">{ingress}</p>
{sak_knapp(f"b:{slug(mk)}/{nyckel}")}
{flikar}
{('<section class="sekt" id="babyskydd"><h2>' + str(len(kop)) + ' babyskydd är ' + ('godkänt' if len(kop) == 1 else 'godkända') + '</h2><div class="pgrid">' + ''.join(kop[:6]) + '</div>' + (f'<details class="fler"><summary>Visa alla {len(kop)} babyskydd</summary><div class="pgrid">' + ''.join(kop[6:]) + '</div></details>' if len(kop) > 6 else '') + '<p class="small">Basen köps oftast separat. Babyskyddet ska alltid sitta bakåtvänt, och aldrig framför en aktiverad krockkudde.</p></section>') if kop else ''}
{stol_html}
{flikjs}
{('<details class="sekt fall" id="baser"><summary><h2>Baser, platser och årsmodeller</h2></summary><p class="small">Tryck på en bas för att se platser och årsmodeller.</p>' + delar_html + '</details>') if delar else ''}
<div class="tankpa">Hittar ni inte ert babyskydd här betyder det inte att det inte passar, bara att vi inte har tillverkarens lista för det. Kolla bilens instruktionsbok: står det att en plats är i-Size-godkänd fungerar en i-Size-bas där.</div>
<h2>Ska babyskyddet sitta på en barnvagn också?</h2>
<p>Kolla vilken adapter som behövs för er vagn. <a href="../../../passar/">Kolla passform med vagnen</a></p>
<p><a href="../">Alla {e(mk)}-modeller</a> · <a href="../../">Alla bilmärken</a></p>"""
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{
        "@type": "Question", "name": rubrik,
        "acceptedAnswer": {"@type": "Answer", "text": (
            f"Enligt tillverkarnas listor är bland annat {', '.join(ok[:6])} godkända i {bil} med rätt bas." if ok
            else f"Ingen av baserna i tillverkarnas listor är godkänd i {bil}.")}}]}
    sida(f"bil/{slug(mk)}/{nyckel}/", f"{bil}: babyskydd, bilbarnstol och Isofix – {NAMN}", desc, body,
         [("Start", ""), ("Bilar", "bil/"), (mk, f"bil/{slug(mk)}/"), (sd["namn"], None)], ld)


FILTER = ('<input class="filt" type="search" placeholder="Skriv modellen" aria-label="Filtrera modeller" '
          'oninput="var q=this.value.toLowerCase();document.querySelectorAll(\'#lista li\').forEach(function(l){l.hidden=l.textContent.toLowerCase().indexOf(q)<0})">')
VANLIGA_BILAR = ["Volvo", "Volkswagen", "Toyota", "Kia", "Tesla", "BMW", "Audi", "Skoda", "Mercedes-Benz", "Ford", "Hyundai", "Peugeot"]


def bygg_bilar() -> None:
    marken = OrderedDict()
    for (mk, k), sd in sorted(BIL_SIDOR.items(), key=lambda x: (sv_sort(x[0][0]), sv_sort(x[1]["namn"]))):
        marken.setdefault(mk, []).append((k, sd))
        bygg_bil(mk, k, sd)
    for mk, mods in marken.items():
        def bilantal(sd):
            a = len(bil_godkand(sd))
            b = sum(1 for rs in sd["stolar"].values() if any(r[4] for r in rs))
            return ", ".join(x for x in (f"{a} babyskydd" if a else "", f"{b} {'bilbarnstol' if b == 1 else 'bilbarnstolar'}" if b else "") if x) or "inget godkänt"
        lista = "".join(f'<li><a href="{k}/">{e(sd["namn"])}<small>{bilantal(sd)}</small></a></li>' for k, sd in mods)
        body = (f"<h1>Vilka babyskydd och bilbarnstolar passar i {e(mk)}?</h1><p>Välj er modell, så ser ni vad tillverkarna har godkänt."
                f"</p>{FILTER if len(mods) > 20 else ''}<ul class=\"grid\" id=\"lista\">{lista}</ul>"
                f'<p><a href="../">Alla bilmärken</a></p>')
        sida(f"bil/{slug(mk)}/", f"{mk}: babyskydd och bilbarnstol som passar – {NAMN}",
             f"Babyskydd och bilbarnstolar som är godkända i {mk} " + ", ".join(sd["namn"] for _, sd in sorted(mods, key=lambda x: -len(bil_godkand(x[1])))[:4]) + f" och {len(mods)} modeller totalt, med årsmodell och plats i bilen.",
             body, [("Start", ""), ("Bilar", "bil/"), (mk, None)])
    lista = "".join(f'<li><a href="{slug(mk)}/">{e(mk)}<small>{len(m)} modeller</small></a></li>' for mk, m in marken.items())
    kallor = ", ".join(sorted({BILAR["baser"][b].get("marke", "") for b in BILAR.get("baser", {}) if b in SKYDD_FOR_BAS}, key=sv_sort))
    vanliga = "".join(f'<li><a href="{slug(mk)}/">{e(mk)}</a></li>' for mk in VANLIGA_BILAR if mk in marken)
    sokdata = json.dumps(OrderedDict((mk, [[sd["namn"], f"{slug(mk)}/{k}"] for k, sd in m]) for mk, m in marken.items()), ensure_ascii=False, separators=(",", ":"))
    for (mk, gammal), ny_k in GAMLA_BILAR.items():
        if (mk, gammal) in BIL_SIDOR:
            continue
        d = SITE / "bil" / slug(mk) / gammal
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(f'<!DOCTYPE html><meta charset="utf-8"><title>{e(mk)}</title><link rel="canonical" href="{BASE}bil/{slug(mk)}/{ny_k}/"><meta http-equiv="refresh" content="0;url=../{ny_k}/"><a href="../{ny_k}/">Till bilen</a>', encoding="utf-8")
    for gammal, ny_mk in MARKFIX.items():
        if slug(gammal) != slug(ny_mk) and ny_mk in marken:
            d = SITE / "bil" / slug(gammal)
            d.mkdir(parents=True, exist_ok=True)
            (d / "index.html").write_text(f'<!DOCTYPE html><meta charset="utf-8"><title>{e(ny_mk)}</title><link rel="canonical" href="{BASE}bil/{slug(ny_mk)}/"><meta http-equiv="refresh" content="0;url=../{slug(ny_mk)}/"><a href="../{slug(ny_mk)}/">{e(ny_mk)}</a>', encoding="utf-8")
    body = (f"""<h1>Vad passar i er bil?</h1><p>Skriv er bil, så ser ni vilka babyskydd och bilbarnstolar tillverkarna har godkänt i den.</p>
<div class="sok" id="bilsok"></div>
<h2 style="margin-top:34px">Eller välj märke</h2><ul class="grid">{vanliga}</ul>
{SOK_JS}
<script>
const D={sokdata};const B=[];Object.keys(D).forEach(m=>D[m].forEach(([n,u])=>B.push({{t:m+' '+n,v:u,p:-D[m].length}})));
sokruta(document.getElementById('bilsok'),B,u=>{{if(u)location.href=u+'/'}},{{placeholder:'Till exempel Volvo XC60',fokus:false}});
</script>"""
            f"<details class=\"allabil\"><summary>Alla {len(marken)} bilmärken</summary><p>Uppgifterna kommer från tillverkarnas egna listor "
            f"över bilar ({e(kallor.rsplit(', ', 1)[0] + ' och ' + kallor.rsplit(', ', 1)[1] if ', ' in kallor else kallor)}) och uppdateras varje vecka. {len(BIL_SIDOR)} bilmodeller.</p><ul class=\"grid\">{lista}</ul></details>"
            + '<p><a href="../stol/">Börja med stolen i stället</a></p>')
    sida("bil/", f"Vilket babyskydd och vilken bilbarnstol passar i er bil? – {NAMN}",
         f"Se vilka babyskydd som är godkända i {len(BIL_SIDOR)} bilmodeller enligt tillverkarnas egna listor ({kallor}).",
         body, [("Start", ""), ("Bilar", None)])


def bygg_stol(namn: str, v: dict, typ: str) -> None:
    """En sida per stol eller bas: i vilka bilar den är godkänd, enligt tillverkarens lista."""
    rader = [r for r in v.get("bilar", []) if r[4]]
    if not rader:
        return
    per_marke = OrderedDict()
    for r in sorted(rader, key=lambda r: (sv_sort(r[0]), sv_sort(r[1]), r[2] or 0)):
        per_marke.setdefault(r[0], []).append(r)
    pt = PLUSTEST.get(namn)
    pt_html = (f' <a class="badge ok" href="{PLUSTEST_KALLA}" target="_blank" rel="noopener">Plustestad ({e(pt)})</a>' if pt else "")
    anvands = SKYDD_FOR_BAS.get(namn, [])
    delar = []
    for mk, rs in per_marke.items():
        li, sedda = [], set()
        for r in rs:
            anm6 = r[6] if len(r) > 6 and r[6] else ""
            k = (r[1], r[2], r[3], tuple(r[4]), anm6)
            if k in sedda:
                continue
            sedda.add(k)
            ptxt = ("godkänd, se bilens instruktionsbok för plats" if r[4] == [0] else plats_text(r[4])) + (f" ({anm6})" if anm6 else "")
            sida_bil = BIL_SIDOR.get((mk, bil_nyckel(r[1], mk)))
            lank = f'../../bil/{slug(mk)}/{bil_nyckel(r[1], mk)}/' if sida_bil else ""
            namn_html = f'<a href="{lank}">{e(r[1])}</a>' if lank else e(r[1])
            li.append(f"<li><b>{namn_html} ({e(ar_text(r[2], r[3]))})</b>{e(ptxt)}</li>")
        delar.append(f'<details class="box bilbas"><summary><b>{e(mk)}</b> <span class="small">{len({x[1] for x in rs})} modeller</span></summary>'
                     f'<ul class="arlista">{"".join(li)}</ul></details>')
    vrad = []
    for vmk, vnyckel in VANLIGA_MODELLER:
        traff = [r for r in rader if r[0] == vmk and bil_nyckel(r[1], vmk) == vnyckel]
        if traff and (ar := ar_spann(traff)):
            vrad.append(f'<tr><td><a href="../../bil/{slug(vmk)}/{vnyckel}/">{e(vmk)} {e(BIL_SIDOR[(vmk, vnyckel)]["namn"])}</a></td><td>{ar}</td></tr>')
    vanliga_html = (f'<h2>{e(namn)} i vanliga bilar</h2><div class="tabwrap"><table class="ftab"><tr><th>Bil</th><th>Godkänd för årsmodell</th></tr>{"".join(vrad)}</table></div>'
                    '<p class="small">Tryck på bilen för platser och eventuella villkor.</p><h2>Alla bilar</h2>') if len(vrad) > 2 else ""
    antal = len({(r[0], r[1], r[2], r[3]) for r in rader})
    vad = "babyskyddet" if typ == "babyskydd" else "bilbarnstolen"
    rubrik = f"I vilka bilar passar {namn}?"
    om_bas = (f"<p>Basen används med: {', '.join(e(x) for x in anvands)}.</p>" if anvands else "")
    body = f"""<h1>{e(rubrik)}{pt_html}</h1>
<p>Enligt {e(v.get('marke', ''))}s egen lista är {e(namn)} godkänd i {antal} bilmodeller och årsmodeller från {len(per_marke)} bilmärken. Tryck på ett märke för att se modeller, årsmodeller och platser.</p>
{sak_knapp("t:" + slug(namn)) if typ == "bilbarnstol" else ""}
{pris_html("stol", namn) if typ == "bilbarnstol" else ""}{kop_stol(namn) or kop_bas(namn)}
{aterkall_html(namn)}{spec_html(namn)}
{om_bas}
{vanliga_html}
{''.join(delar)}
{SAKERHET_BEG}
<div class="tankpa">Står er bil inte med betyder det inte att {vad} inte passar, bara att tillverkaren inte har testat den. Kolla bilens instruktionsbok: en i-Size-märkt plats fungerar för i-Size-stolar.</div>
<p class="small">Källa: <a href="{e(v.get('kalla', ''))}" target="_blank" rel="noopener">{e(v.get('marke', ''))}s lista över bilar</a>. Uppdateras varje vecka.</p>
<p><a href="../../marke/{slug(v.get('marke') or marke(namn))}/{'bilbarnstol' if typ == 'bilbarnstol' else 'babyskydd'}/">Alla {e(v.get('marke') or marke(namn))}-{'bilbarnstolar' if typ == 'bilbarnstol' else 'babyskydd'}</a></p>
<p><a href="../">Alla stolar och baser</a> · <a href="../../bil/">Välj bil i stället</a></p>"""
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{
        "@type": "Question", "name": rubrik, "acceptedAnswer": {"@type": "Answer", "text":
            f"Enligt {v.get('marke', '')}s lista är {namn} godkänd i {antal} bilmodeller, bland annat "
            + ", ".join(f"{r[0]} {r[1]}" for r in rader[:5]) + "."}}]}
    sida(f"stol/{slug(namn)}/", f"{namn}: bilar den passar i, årsmodell och plats – {NAMN}",
         f"{namn} är godkänd i {antal} bilmodeller enligt {v.get('marke', '')}s egen lista. Se modeller, årsmodeller och platser.",
         body, [("Start", ""), ("Stolar", "stol/"), (namn, None)], ld)


def bygg_stolar() -> None:
    grupper = {"bilbarnstol": [], "babyskydd": []}
    for namn, v in sorted(BILAR.get("baser", {}).items(), key=lambda x: sv_sort(x[0])):
        typ = "bilbarnstol" if v.get("typ") == "bilbarnstol" else ("babyskydd" if namn in SKYDD_FOR_BAS else None)
        if not typ or not any(r[4] for r in v.get("bilar", [])):
            continue
        bygg_stol(namn, v, typ)
        grupper[typ].append(namn)
    def lista(ns):
        return "".join(f'<li><a href="{slug(n)}/">{e(n)}{" <small>Plustestad</small>" if n in PLUSTEST else ""}</a></li>'
                       for n in sorted(ns, key=lambda n: (n not in PLUSTEST, sv_sort(n))))
    body = (f"<h1>I vilka bilar passar stolen?</h1><p>Välj bilbarnstol eller bas för babyskydd. Vi visar i vilka bilar tillverkaren har godkänt den, enligt tillverkarens egen lista.</p>"
            f"<h2>Bilbarnstolar</h2><p class='small'>Plustestade stolar är bakåtvända och visas först.</p><ul class=\"grid\">{lista(grupper['bilbarnstol'])}</ul>"
            f"<h2>Baser och babyskydd</h2><ul class=\"grid\">{lista(grupper['babyskydd'])}</ul>")
    sida("stol/", f"I vilka bilar passar bilbarnstolen? – {NAMN}",
         "Se i vilka bilar varje bilbarnstol och babyskyddsbas är godkänd, enligt tillverkarnas egna listor.",
         body, [("Start", ""), ("Stolar", None)])


def bygg_valj_stol() -> None:
    """Snabbväljare: bil -> bilbarnstolar (öppnar bilsidan vid rätt avsnitt)."""
    idx = OrderedDict()
    for (mk, k), sd in sorted(BIL_SIDOR.items(), key=lambda x: (sv_sort(x[0][0]), sv_sort(x[1]["namn"]))):
        if sd["stolar"]:
            idx.setdefault(mk, []).append([sd["namn"], f"{slug(mk)}/{k}"])
    data = json.dumps(idx, ensure_ascii=False, separators=(",", ":"))
    body = f"""<h1>Vilken bilbarnstol passar i vår bil?</h1>
<p>Skriv er bil. Ni ser direkt vilka bilbarnstolar tillverkarna har godkänt i den, och på vilka platser. Stolar som klarat Plustestet visas först.</p>
<div class="box"><b>Er bil</b><div class="sok" id="bilsok"></div><p class="small">Till exempel Volvo XC60, Tesla Model Y eller Kia Ceed.</p></div>
<p><a href="../stol/">Eller välj stolen först</a></p>
{SOK_JS}
<script>
const D={data};const B=[];Object.keys(D).forEach(m=>D[m].forEach(([n,u])=>B.push({{t:m+' '+n,v:u,p:-D[m].length}})));
sokruta(document.getElementById('bilsok'),B,u=>{{if(u)location.href='../bil/'+u+'/#stolar'}},{{placeholder:'Sök bil, t.ex. Volvo XC60',fokus:false}});
</script>"""
    sida("bilbarnstol/", f"Vilken bilbarnstol passar i vår bil? – {NAMN}",
         "Välj bil och se vilka bilbarnstolar tillverkarna har godkänt, med Plustestade stolar först.",
         body, [("Start", ""), ("Bilbarnstol", None)])


def erbjudanden() -> dict:
    """Var varje vara går att köpa: {"vagn": {namn: [[adress, pris, i lager, ev. babyskyddsmärken]]}, ..., "adapter": {köplänk: [...]}}.
    Högst en sida per butik: den billigaste som finns i lager. Sidor utan läst pris tas bara med om det är länken vi själva har kontrollerat."""
    f = SITE / "koppriser.json"
    K = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"uppdaterad": None, "u": {}}
    val = json.loads((ROOT / "data" / "butiksval.json").read_text(encoding="utf-8"))
    host = lambda u: re.sub(r"^www\.", "", re.search(r"//([^/]+)", u)[1])  # noqa: E731
    def lista(egen, andra):
        per: dict[str, list] = {}
        for u, mk in ([(egen, None)] if egen else []) + [(x["u"], x.get("marken")) for x in andra]:
            k = K["u"].get(u)
            if u in TRASIG or (not k and u != egen):
                continue
            rad = [u, k[0] if k else None, k[1] if k else 1] + ([mk] if mk else [])
            nu = per.get(host(u))
            if not nu or (rad[2], rad[1] is not None, -(rad[1] or 0)) > (nu[2], nu[1] is not None, -(nu[1] or 0)):
                per[host(u)] = rad
        return list(per.values())
    ut = {"d": K["uppdaterad"], "adapter": {}}
    # Babyskydd och bas i samma köp, bara sådant som finns i lager
    ut["paket"] = {}
    for s, d in val.get("paket", {}).items():
        for b, lst in d.items():
            if b not in BILBAS.get(s, []):
                raise SystemExit(f"Paket med en bas som inte är bekräftad: {s} + {b}")
            if o := [x for x in lista(None, lst) if x[2]]:
                ut["paket"].setdefault(s, {})[b] = o
    for t in ("vagn", "skydd", "bas"):
        ut[t] = {n: lista(p["u"], val.get(t, {}).get(n, [])) for n, p in PROD.get(t, {}).items() if ny_prod(t, n)}
    for r in PAR.values():
        u = r.get("k") or r["u"]
        if u not in ut["adapter"] and (u in K["u"] or r["a"] in val.get("adapter", {})):
            ut["adapter"][u] = lista(u, val.get("adapter", {}).get(r["a"], []))
    return ut


def bygg_onskelista() -> None:
    """Önskelista: föräldern väljer vagn, babyskydd och bil. Hela listan ligger i länken, inget sparas hos oss."""
    skydd = sorted(BILBAS, key=sv_sort)
    idx = {s: i for i, s in enumerate(skydd)}
    baser = sorted(SKYDD_FOR_BAS, key=sv_sort)
    bidx = {b: i for i, b in enumerate(baser)}
    bilar = OrderedDict()
    for (mk, k), sd in sorted(BIL_SIDOR.items(), key=lambda x: (sv_sort(x[0][0]), sv_sort(x[1]["namn"]))):
        if not sd["baser"]:
            continue
        # En rad per bas och årsspann i tillverkarens lista: [bas, från, till, platser som bitar (0 = inte godkänd), tillverkarens villkor, ev. variant som raden gäller]
        rader = sorted({(bidx[b], r[2] or 0, r[3] or 0, sum(1 << p for p in set(r[4])), "; ".join(x for x in ("har bilen förvaringsfack i golvet, fråga bilens tillverkare först" if len(r) > 5 and r[5] else "", str(r[6]) if len(r) > 6 and r[6] else "") if x), VARIANT.get(id(r), ""))
                        for b, rs in sd["baser"].items() if b in bidx for r in rs})
        bilar.setdefault(mk, []).append([sd["namn"], k, [list(x) if x[5] else list(x[:5]) for x in rader]])
    data = {"s": skydd, "bas": [[b, [idx[x] for x in SKYDD_FOR_BAS[b]]] for b in baser], "b": bilar}
    ut = SITE / "onskelista"
    ut.mkdir(parents=True, exist_ok=True)
    (ut / "bilar.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (ut / "priser.json").write_text(json.dumps(erbjudanden(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    body = SOK_JS + ONSKELISTA_HTML.replace("/*RECALLS*/[]", json.dumps(RECALLS, ensure_ascii=False)).replace(
        "/*UTANLISTA*/{}", re.search(r"/\*UTANLISTA\*/(\{.*?\})", INDEX, re.S).group(1))
    sida("onskelista/", f"Startpaket och önskelista: vagn, babyskydd och adapter som passar er bil – {NAMN}",
         "Välj barnvagn och bil så visar vi vilka babyskydd som passar båda enligt tillverkarna och vilken adapter som behövs. Dela listan med släkt och vänner.",
         body, [("Start", ""), ("Önskelista", None)])


ONSKELISTA_HTML = r"""<style>
#ol{max-width:680px;margin:0 auto}#ol h1{margin:0 0 8px}#ol .hint{color:var(--soft);font-size:16.5px;margin:0 0 20px}#ol h2{font-size:21px;margin:30px 0 12px}
#ol .slista{max-width:none}#ol .srad .btn{min-height:48px}#ol .srad a:not(.btn){color:inherit;font-weight:600;text-underline-offset:3px}
#ol .knappar{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0}#ol .knappar .btn{margin:0}#ol .text{background:none;border:0;padding:8px 0;min-height:44px;font:600 16px 'DM Sans',sans-serif;color:var(--ink);text-decoration:underline;text-underline-offset:4px;cursor:pointer}
#ol .rec{margin:0 0 14px}#ol .aren{display:grid;grid-template-columns:repeat(auto-fill,minmax(84px,1fr));gap:8px;margin-bottom:10px}#ol .aren button{font:700 17px 'DM Sans',sans-serif;min-height:52px;border:1px solid var(--line);border-radius:14px;background:var(--panel);color:var(--ink);cursor:pointer}#ol .aren button:hover{background:#0E3B36;border-color:#0E3B36;color:#fff}#ol .slas.mer{max-width:none;padding:16px 0}
#ol .falt{display:grid;gap:14px;margin-top:12px}#ol label{display:grid;gap:6px;font-weight:600}#ol #t,#ol textarea{font:inherit;font-weight:400;padding:12px 14px;border:1px solid var(--line);border-radius:14px;background:var(--panel);color:var(--ink);width:100%;box-sizing:border-box}#ol textarea{min-height:96px}
#ol.in{animation:olin .22s ease-out}@keyframes olin{from{opacity:0;transform:translateY(8px)}}@media(prefers-reduced-motion:reduce){#ol.in{animation:none}}
#ol~p{display:none}
#ol .srad .pris{color:var(--ink);font-weight:700;font-size:17px}
.tot{background:#CFE6DC;border-radius:14px;padding:22px 24px;margin:14px 0 0;color:#0B2A27}.tot .summa{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:4px 20px}.tot .summa span{font-size:18px;font-weight:600}.tot .summa b{font:700 38px/1.1 Familjen Grotesk,sans-serif;letter-spacing:-.02em;font-variant-numeric:tabular-nums}
.tot p{margin:10px 0 0;font-size:16.5px}.tot ul{list-style:none;margin:12px 0 0;padding:0}.tot li{display:flex;justify-content:space-between;gap:16px;padding:7px 0;border-top:1px solid rgba(17,38,42,.16);font-size:16.5px}.tot .liten{font-size:14.5px;color:#3a5257}
.tot .kopalla{width:100%;margin:16px 0 0;justify-content:center;min-height:54px;font-size:18px}.kassa{background:#fff;border-radius:12px;padding:18px 20px;margin:16px 0 0}.kassa h2{margin:0!important;font-size:22px!important}.kassa h3{font-size:16.5px;margin:18px 0 0}.kassa>p{margin:6px 0 14px!important}.kassa>.btn{width:100%;justify-content:center;margin:0;box-sizing:border-box;text-align:center}.kassa .koplista{margin-top:4px}.koplista li.ok span{color:#1b6b45;font-weight:600}.tot li span:last-child{white-space:nowrap}.steg{list-style:none;margin:6px 0 10px;padding:0}.tot .steg li{display:grid;grid-template-columns:34px minmax(0,1fr);gap:0 12px;padding:14px 0;align-items:center}.tot .steg li:first-child{border-top:0}.steg i{width:32px;height:32px;border-radius:50%;display:grid;place-items:center;font:700 16px/1 "DM Sans",sans-serif;border:1.5px solid #7C958E;box-sizing:border-box}.steg .nu i{background:#0E3B36;border-color:#0E3B36;color:#fff}.steg .ok i{background:#19694A;border-color:#19694A;color:#fff}.steg div{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:12px;font-size:17.5px}.steg a:not(.btn){color:inherit;text-underline-offset:3px}.steg .ok a:not(.btn){color:#19694A}.steg p{grid-column:1/-1;margin:8px 0 12px!important}.steg .btn{grid-column:1/-1;width:100%;box-sizing:border-box;justify-content:center;text-align:center;margin:0;white-space:nowrap;padding-left:8px;padding-right:8px}
.tot .valsatt{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:16px 0 0}.tot .valsatt button{font:600 16px/1.3 'DM Sans',sans-serif;text-align:left;padding:11px 14px;min-height:48px;border:1px solid rgba(17,38,42,.3);border-radius:10px;background:transparent;color:inherit;cursor:pointer}.tot .valsatt button small{display:block;font-weight:400;font-size:14.5px}.tot .valsatt button[aria-pressed=true]{background:#0E3B36;border-color:#0E3B36;color:#fff}
@media(max-width:560px){#ol .knappar .btn{flex:1 1 100%;justify-content:center}}
</style>
<div id="ol"><p class="hint">Hämtar listan…</p></div>
<script type="module">
const $=id=>document.getElementById(id);
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const sv=(a,b)=>a.localeCompare(b,'sv');
const ladda=u=>fetch(u).then(r=>r.ok?r.json():null).catch(()=>null);
const [D,PROD,B,E]=await Promise.all([ladda('../compat.json'),ladda('../produkter.json'),ladda('bilar.json'),ladda('priser.json')]);
const FLERORD=['Bébé Confort','Silver Cross','Baby Jogger'];
const brand=x=>x.startsWith('Britax')?'Britax Römer':x.startsWith('Stokke')?'Stokke':FLERORD.find(b=>x.startsWith(b+' '))||x.split(' ')[0];
const generic=s=>/^Alla |^Modeller från/.test(s);
const V=[...new Set(D.map(r=>r.v))].sort(sv);
const S=[...new Set([...D.map(r=>r.s).filter(s=>!generic(s)),...(B?B.s:[])])].sort(sv);
const match=(v,s)=>D.find(r=>r.v===v&&r.s===s)||D.find(r=>r.v===v&&generic(r.s)&&r.s.includes(brand(s).split(' ')[0]));
const slug=s=>s.replace(/\+/g,' plus ').replace(/&/g,' och ').normalize('NFKD').replace(/[^\x00-\x7f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'');
const nyProd=(t,n)=>((PROD||{})[t]||{})[n]||null;
const trad=n=>'https://www.tradera.com/search?q='+encodeURIComponent(n.replace(/^Stokke \/ Babyzen /,'Babyzen ').replace(/ \/ .*$/,'').replace(/\([^)]*\)/g,' ').replace(/\s+/g,' ').trim());
const host=u=>((u.match(/\/\/(?:www\.)?([^/]+)/)||[])[1]||'butiken');
const medfoljer=r=>/följer med/i.test(r.a)||/^Medföljande/.test(r.a);
const ingenAdapter=r=>/^Ingen adapter/.test(r.a);
const bilarFor=mk=>(B&&B.b[mk])||[];

// Listan ligger i länken: #l=<base64url av JSON>. Inget sparas hos oss.
const koda=o=>btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(o)))).replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
const avkoda=s=>{try{s=s.replace(/-/g,'+').replace(/_/g,'/');return JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s),c=>c.charCodeAt(0))))}catch(e){return null}};
const fran=()=>{const m=location.hash.match(/l=([A-Za-z0-9_-]+)/);return m?avkoda(m[1]):null};
const BUTIK={'jollyroom.se':'Jollyroom','babyshop.com':'Babyshop','babyv.se':'BabyV','maxi-cosi.se':'Maxi-Cosi','bugaboo.com':'Bugaboo','easywalker.com':'Easywalker','hauck.de':'Hauck','emmaljunga.com':'Emmaljunga','crescentbarnvagnar.se':'Crescent','bumprider.com':'Bumprider','thule.com':'Thule','joolz.com':'Joolz','stokke.com':'Stokke','cybex-online.com':'Cybex','bonti.se':'Bonti','britax-romer.se':'Britax Römer'};
const butik=u=>BUTIK[host(u)]||host(u);
const RECALLS=/*RECALLS*/[];
const rec=n=>RECALLS.filter(r=>r[0]&&n&&new RegExp(r[0]).test(n));
const ren=o=>{const L=Object.assign({t:'',v:'',s:'',m:'',c:'',y:0,yx:0,e:[],h:0,k:0},o||{});
 // Bara kända namn får visas: en länk kan vara ändrad av någon annan.
 if(!V.includes(L.v))L.v='';if(!S.includes(L.s))L.s='';if(!(B&&B.b[L.m]))L.m='';if(!bilarFor(L.m).some(x=>x[1]===L.c))L.c='';
 L.y=+L.y>=1990&&+L.y<=2030?+L.y:0;
 L.t=String(L.t||'').slice(0,80);L.e=(Array.isArray(L.e)?L.e:[]).map(x=>String(x).slice(0,120)).slice(0,30);return L};
let L=ren(fran()),alla=false;
// Den som gör listan ser stegen. Den som får länken ser bara den färdiga listan.
let egen=!fran();try{if(egen)sessionStorage.setItem('oobilo-egen','1');else egen=sessionStorage.getItem('oobilo-egen')==='1'}catch(e){}
const bil=()=>L.m&&L.c?bilarFor(L.m).find(x=>x[1]===L.c):null,bilNamn=()=>bil()?L.m+' '+bil()[0]+(L.y?', '+L.y:''):'';
// Vad tillverkarens lista säger om ett babyskydd i den valda bilen, för just årsmodellen.
const platser=m=>{const h=n=>m>>n&1,t=[];if(h(1))t.push('i framsätet');if(h(2)&&h(4))t.push('på båda ytterplatserna i baksätet');else if(h(2)||h(4))t.push('på en av ytterplatserna i baksätet');if(h(3))t.push('på mittplatsen i baksätet');if(h(5)||h(6)||h(7))t.push('i tredje raden');return t.length>1?t.slice(0,-1).join(', ')+' och '+t.at(-1):t[0]||''};
// Slår ihop årsspann som hänger ihop: 2010–2017 och 2018– blir 2010 och senare.
const spann=R=>{const ut=[];R.filter(r=>r[1]).map(r=>[r[1],r[2]||9999]).sort((a,b)=>a[0]-b[0]).forEach(([f,t])=>{const u=ut.at(-1);if(u&&f<=u[1]+1)u[1]=Math.max(u[1],t);else ut.push([f,t])});return ut.map(([f,t])=>t===9999?f+' och senare':f===t?''+f:f+'–'+t).join(', ')};
const gen=n=>/[sxz]$/i.test(n)?n:n+'s';
const basKort=n=>/ \+ /.test(n)?brand(n)+' '+n.split(' + ').at(-1):n.replace(/ \(.*\)$/,'');
const inbyggd=n=>/ingen bas\)$/.test(n);
// Joolz säljer Maxi-Cosis babyskydd under eget namn. Billistan är Maxi-Cosis.
const listMarke=s=>/^Joolz Pebble/.test(s)?'Maxi-Cosi':brand(s);
const UTAN_LISTA=/*UTANLISTA*/{};
const balte=n=>/\(med bilens bälte\)$/.test(n);
const BB={};if(B)B.bas.forEach(([n,ss],i)=>ss.forEach(x=>(BB[B.s[x]]??=[]).push(i)));
const hard=r=>!!r[5]&&r[5][0]!=='~';
function bilStat(s){
 const b=bil();if(!b||!BB[s])return null;
 const alla=b[2].filter(r=>BB[s].includes(r[0])),R=L.y?alla.filter(r=>!r[1]||(r[1]<=L.y&&(!r[2]||L.y<=r[2]))):alla;
 // Bästa basen: godkänd utan motstridig rad för samma år.
 const per=BB[s].map(i=>({i,ja:R.filter(r=>r[0]===i&&r[3]),nej:R.filter(r=>r[0]===i&&!r[3])})).filter(x=>x.ja.length);
 const poang=x=>{const n=B.bas[x.i][0];return (x.nej.length?8:0)+(x.ja.every(hard)?4:0)+(nyProd('bas',n)?0:balte(n)?1:2)};
 per.sort((a,b)=>poang(a)-poang(b));
 if(!per.length)return{st:alla.length&&R.length?'nej':alla.length?'ar':'saknas',alla};
 const p=per[0],r0=p.ja.find(r=>!r[5])||p.ja.find(r=>!hard(r))||p.ja[0];
 return{kaross:r0[5]&&!hard(r0)?r0[5].slice(1):'',galler:hard(r0)?[...new Set(p.ja.map(r=>r[5]))].join(' eller '):'',utanBas:per.some(x=>!x.nej.length&&balte(B.bas[x.i][0])&&x.ja.some(r=>!hard(r))),st:p.nej.length&&L.y?'varierar':'ja',bas:B.bas[p.i][0],r:r0,plats:platser(r0[3]),utanAr:p.ja.every(r=>!r[1]),ar:spann(p.ja),villkor:[...new Set(p.ja.map(r=>r[4]).filter(Boolean))].join('. ')};
}
const bilOk=()=>bil()?new Set(Object.keys(BB).filter(x=>{const t=bilStat(x);return t&&(t.st==='ja'||t.st==='varierar')})):null;
const arsval=()=>{const y=bil()?bil()[2].filter(r=>r[1]):[];if(!y.length)return[];const nu=new Date().getFullYear()+1,min=Math.max(1995,Math.min(...y.map(r=>r[1]))),max=Math.min(nu,Math.max(...y.map(r=>r[2]||nu)));return Array.from({length:max-min+1},(_,i)=>max-i)};
const steg=()=>!egen?4:!L.v?1:(!L.c&&!L.h)||(L.c&&!L.y&&!L.yx&&arsval().length)?2:!L.s&&!L.k?3:4;
const adNy=r=>{const u=r.k||r.u;return !r.ingen_ny&&!/\.pdf|scene7\.com|support\.|\/faq|storyblok|googleapis\.com|tradera\.com/.test(u)?u:''};
const adTxt=r=>ingenAdapter(r)?'Ingen adapter behövs':medfoljer(r)?'Adaptern följer med':'Behöver en adapter'+(r.p&&adNy(r)?', '+esc(r.p)+' kr':adNy(r)?'':', finns bara begagnad');
const lankUrl=()=>location.origin+location.pathname+'#l='+koda(L);
const ga=o=>{Object.assign(L,o);location.hash='l='+koda(L)};
const begU=(t,n)=>'../?beg='+encodeURIComponent(t+'|'+n)+'#salj';
const rad=(typ,namn,meta,akt)=>`<div class="srad"><div><small>${typ}</small><b>${namn}</b>${meta?`<span>${meta}</span>`:''}</div>${akt||''}</div>`;
const BOCK='<i class="sbock" aria-hidden="true">✓</i>';
const varn=n=>rec(n).map(r=>`<div class="warn rec"><b>Återkallelse: ${esc(r[1])}.</b> ${esc(r[2])} <a href="${esc(r[3])}" target="_blank" rel="noopener">Källa</a></div>`).join('');
const kr=n=>n.toLocaleString('sv-SE')+' kr';
// Köp: vilka varor paketet består av och i vilka butiker de finns. Ett erbjudande är [adress, pris eller null, i lager].
let billigast=false;
const erbj=(t,n)=>{const p=nyProd(t,n);return p?((E&&E[t]&&E[t][n])||[[p.u,null,1]]):[]};
const adErbj=(r,s)=>{const u=adNy(r);if(!u||ingenAdapter(r)||medfoljer(r))return[];
 return ((E&&E.adapter[u])||[[u,null,1]]).filter(o=>!o[3]||o[3].includes(brand(s))).map(o=>o[0]===u&&o[1]==null&&r.p?[u,+r.p,o[2]]:o)};
const paketBas=s=>{const p=nyProd('skydd',s),m=p&&p.n.match(/ med (i-Base .+|Base .+)$/);return m?m[1]:''};
const medBas=(s,bas)=>!!paketBas(s)&&bas.includes(paketBas(s));
const basBehovs=t=>t&&t.st==='ja'&&saker(t)&&!inbyggd(t.bas)&&!balte(t.bas);
function varor(v,s){const r=v&&s?match(v,s):null,t=s&&bil()&&BB[s]?bilStat(s):null,ut=[];
 if(v)ut.push({k:'vagn',n:v,o:erbj('vagn',v)});if(s)ut.push({k:'skydd',n:s,o:erbj('skydd',s)});
 if(r&&adNy(r)&&!ingenAdapter(r)&&!medfoljer(r))ut.push({k:'adapter',n:'Adaptern',o:adErbj(r,s)});
 if(basBehovs(t)&&!paketBas(s))ut.push({k:'bas',n:basKort(t.bas),o:erbj('bas',t.bas),pk:((E&&E.paket&&E.paket[s])||{})[t.bas]||[]});
 return ut}
// Provar alla kombinationer. Färre butiker: minst antal butiker, sedan lägst pris. Lägsta pris: tvärtom.
// Finns babyskydd och bas som paket räknas det också med, och det bästa av de två sätten väljs.
function valj(V,billig){const a=valj1(V,billig),bas=V.find(x=>x.k==='bas');if(!bas||!bas.pk||!bas.pk.length)return a;
 const b=valj1(V.filter(x=>x!==bas).map(x=>x.k==='skydd'?{...x,o:bas.pk}:x),billig),f=(x,n)=>[n-x.antal,...x.p],A=f(a,V.length),B=f(b,V.length-1);
 if(B.map((x,i)=>x-A[i]).find(Boolean)>0)return a;
 return{...b,paket:basKort(bas.n),spar:A[0]===0&&!a.utan.length&&!b.utan.length?a.sum-b.sum:0}}
function valj1(V,billig){
 const K=V.map(x=>({...x,o:x.o.filter(o=>o[2])})).filter(x=>x.o.length);let bast=null;
 (function prova(i,val){if(i<K.length){K[i].o.forEach(o=>prova(i+1,[...val,o]));return}
  const b=new Set(val.map(o=>host(o[0]))).size,u=val.filter(o=>o[1]==null).length,sum=val.reduce((a,o)=>a+(o[1]||0),0),p=billig?[u,sum,b]:[b,u,sum];
  if(!bast||p.map((x,j)=>x-bast.p[j]).find(Boolean)<0)bast={p,val,sum,b}})(0,[]);
 bast??={p:[0,0,0],val:[],sum:0,b:0};
 const per={},med={};K.forEach((x,i)=>{const o=bast.val[i];med[x.k]=o;const h=butik(o[0]);(per[h]??={s:0,n:0,u:0});per[h].n++;o[1]==null?per[h].u++:per[h].s+=o[1]});
 return{V,p:bast.p,med,sum:bast.sum,butiker:per,b:K.length?bast.b:0,antal:K.length,utan:[...K.filter((x,i)=>bast.val[i][1]==null).map(x=>x.n+' (pris visas i butiken)'),...V.filter(x=>!x.o.some(o=>o[2])).map(x=>x.n+(x.o.length?' (slut i lager)':' (inte hittad ny)'))]}}
function kopKnapp(k,V,val){const x=V.find(y=>y.k===k),o=val.med[k];
 if(o)return{pris:o[1]!=null?`<span class="pris">${kr(o[1])}</span>`:'',akt:`<a class="btn" data-u="${esc(o[0])}" href="${esc(o[0])}" target="_blank" rel="sponsored noopener">Köp hos ${esc(butik(o[0]))} ↗</a>`};
 if(x&&x.o.length)return{pris:`<span>Slut i lager hos ${esc(butik(x.o[0][0]))} just nu</span>`,akt:`<a class="btn ghost" href="${esc(x.o[0][0])}" target="_blank" rel="sponsored noopener">Se hos ${esc(butik(x.o[0][0]))} ↗</a>`};
 return null}
const kopRadHtml=(typ,namn,meta,k)=>`<div class="srad"><div><small>${typ}</small><b>${namn}</b>${k.pris}${meta?`<span>${meta}</span>`:''}</div>${k.akt}</div>`;
function kopRad(t,n,typ,meta,V,val){const k=kopKnapp(t,V,val);
 const m=[meta,t==='skydd'&&val.paket?`Paket med ${esc(val.paket)}`:'',k?`<a href="${begU(t,n)}">Eller köp begagnad</a>`:'Vi har inte hittat den ny i butik'].filter(Boolean).join('. ');
 return k?kopRadHtml(typ,esc(n),m,k):rad(typ,esc(n),m,`<a class="btn ghost" href="${begU(t,n)}">Se begagnade</a>`)}
// Köp alla: ett steg per vara och sist kassan, butik för butik. Butiken har bara en flik åt gången och minns själv varukorgen.
// Varukorgens adress, kontrollerad hos butiken. Saknas den går sista steget till butikens startsida.
const KASSA={'jollyroom.se':'https://www.jollyroom.se/kassa'},flik={};
let kassa=false;const oppnade=new Set();
const VARA={vagn:'barnvagnen',skydd:'babyskyddet',adapter:'adaptern',bas:'basen',paket:'babyskyddet med bas'};
const ordna=x=>Object.keys(x.butiker).sort((a,b)=>x.butiker[b].n-x.butiker[a].n||x.butiker[b].s-x.butiker[a].s).map(h=>[h,Object.entries(x.med).filter(([,o])=>butik(o[0])===h).map(([k,o])=>[k==='skydd'&&x.paket?'paket':k,o])]);
function kassan(x){if(x.antal<2)return'';
 if(!kassa)return `<button type="button" class="btn kopalla" data-kassa="1">Köp alla ${x.antal} saker</button>`;
 const G=ordna(x),S=G.flatMap(([h,l])=>[...l.map(([k,o])=>({h,k,o,id:o[0]})),{h,id:'kassa '+h,b:1,u:KASSA[host(l[0][1][0])]||l[0][1][0].match(/^https?:\/\/[^/]+/)[0]}]),nu=S.find(y=>!oppnade.has(y.id));
 return `<div class="kassa" id="kassa"><h2>${nu?(G.length>1?`Butik ${G.findIndex(g=>g[0]===nu.h)+1} av ${G.length}: `:'Handla hos ')+esc(nu.h):'Klart!'}</h2><p>${nu?`Allt från ${esc(nu.h)} hamnar i samma varukorg, så ni betalar en gång.`:'Alla varor och kassor är öppnade. Något som saknas? Tryck på det i listan.'}</p>`
 +G.map(([h])=>{const L=S.filter(y=>y.h===h);return (G.length>1?`<h3>${esc(h)}</h3>`:'')+`<ol class="steg">${L.map((y,n)=>{const ok=oppnade.has(y.id),akt=y===nu,namn=y.b?'Betala i kassan':VARA[y.k][0].toUpperCase()+VARA[y.k].slice(1),u=y.b?y.u:y.o[0];
  return `<li class="${ok?'ok':akt?'nu':''}"><i>${ok?'✓':n+1}</i><div>${akt?`<b>${namn}</b>`:`<a class="ny" data-oppna="${esc(y.id)}" data-u="${esc(u)}" href="${esc(u)}" target="_blank" rel="sponsored noopener">${namn}</a>`}<span>${y.b?(x.butiker[h].s?kr(x.butiker[h].s):''):y.o[1]!=null?kr(y.o[1]):'Pris i butiken'}</span></div>`
   +(akt?`<p>${y.b?'Kolla att allt ligger i varukorgen innan ni betalar.':n?'Lägg den i samma varukorg och kom tillbaka hit.':'Tryck på Lägg i varukorgen i butiken och kom sedan tillbaka hit.'}</p><a class="btn" data-oppna="${esc(y.id)}" data-u="${esc(u)}" href="${esc(u)}" target="_blank" rel="sponsored noopener">${y.b?(KASSA[host(u)]?'Till kassan':`Tillbaka till ${esc(h)}`):`Öppna hos ${esc(h)}`} ↗</a>`:'')+'</li>'}).join('')}</ol>`}).join('')
 +`<button type="button" class="text" data-kassa="0">Stäng</button></div>`}
function totalt(V){
 const a=valj(V,false),b=valj(V,true);if(!a.antal||(!a.sum&&!b.sum))return'';
 const x=billigast?b:a,B=Object.entries(x.butiker).sort((p,q)=>q[1].s-p[1].s),n=x.antal-x.utan.filter(u=>/pris visas/.test(u)).length;
 const olika=b.sum<a.sum&&b.b>a.b;
 return `<section class="tot" aria-label="Totalt pris"><div class="summa"><span>Totalt${n<x.V.length?` för ${n} av ${x.V.length} saker`:n>1?` för ${n} saker`:''}</span><b>${kr(x.sum)}</b></div>`
 +(B.length===1?(x.antal>1?`<p>Allt köps hos ${esc(B[0][0])}.</p>`:''):`<ul>${B.map(([h,o])=>`<li><span>${esc(h)}, ${o.n} ${o.n===1?'sak':'saker'}</span><span>${o.s?kr(o.s):'Pris i butiken'}</span></li>`).join('')}</ul>`)
 +(x.spar>0?`<p>Babyskydd och bas köps som paket. Det är ${kr(x.spar)} billigare än var för sig.</p>`:'')
 +(x.utan.length?`<p>Inte med i summan: ${esc(x.utan.join(', '))}.</p>`:'')
 +(olika?`<div class="valsatt" role="group" aria-label="Hur vill ni köpa?"><button type="button" data-kop="f" aria-pressed="${!billigast}">Färre butiker<small>${kr(a.sum)}, ${a.b} ${a.b===1?'butik':'butiker'}</small></button><button type="button" data-kop="b" aria-pressed="${billigast}">Lägsta pris<small>${kr(b.sum)}, ${b.b} butiker</small></button></div>`:'')
 +kassan(x)+`<p class="liten">${E&&E.d?`Priserna lästes hos butikerna ${new Date(E.d).toLocaleDateString('sv-SE',{day:'numeric',month:'long'})}. `:''}Priset gäller färgen vi länkar till och kan ha ändrats. Frakt kan tillkomma.</p></section>`}
const saker=t=>!!t&&t.st==='ja'&&!!L.y&&!t.utanAr&&!t.galler;
function basRad(V,val){
 const t=L.s&&bil()&&BB[L.s]?bilStat(L.s):null;if(!t||t.st!=='ja')return'';
 if(inbyggd(t.bas))return rad('Bas','Behövs inte','Babyskyddet har egna Isofix-fästen',saker(t)&&!t.villkor?BOCK:'');
 if(balte(t.bas))return rad('Bas','Behövs inte','Babyskyddet fästs med bilens bälte',saker(t)&&!t.villkor?BOCK:'');
 if(medBas(L.s,t.bas))return rad('Bas','Följer med babyskyddet',esc(basKort(t.bas)),saker(t)&&!t.villkor?BOCK:'');
 if(val.paket)return rad('Bas',esc(basKort(t.bas)),['Ingår i paketet med babyskyddet',t.villkor?'Läs villkoret för bilen här nedanför först':''].filter(Boolean).join('. '),t.villkor?'':BOCK);
 const p=nyProd('bas',t.bas),x=t.villkor?'Läs villkoret för bilen här nedanför först':t.utanBas?'Babyskyddet får också fästas med bilens bälte, utan bas':'';
 if(!saker(t))return rad('Bas',esc(basKort(t.bas)),'Kontrollera bilen här nedanför innan ni köper basen');
 const k=kopKnapp('bas',V,val),m=[paketBas(L.s)?`Babyskyddet säljs med ${esc(paketBas(L.s))}`:p?'':'Vi har inte hittat den ny i en svensk butik',x].filter(Boolean).join('. ');
 return k?kopRadHtml('Bas',esc(p.n),m,k):rad('Bas',esc(p?p.n:basKort(t.bas)),m,'');
}
function lista(){
 const h=[],r=L.v&&L.s?match(L.v,L.s):null,VA=varor(L.v,L.s),val=valj(VA,billigast);
 if(L.v)h.push(kopRad('vagn',L.v,'Barnvagn','',VA,val));
 if(L.s)h.push(kopRad('skydd',L.s,'Babyskydd',L.v?(r?'Passar vagnen':'<strong>Inte bekräftat på vagnen.</strong> Fråga vagnens tillverkare innan ni köper'):'',VA,val));
 if(r)h.push(ingenAdapter(r)?rad('Adapter','Behövs inte','',BOCK):medfoljer(r)?rad('Adapter',/Swandoo/.test(r.a)?'Följer med babyskyddet':'Följer med vagnen','',BOCK):kopKnapp('adapter',VA,val)?kopRadHtml('Adapter',esc(r.a),'',kopKnapp('adapter',VA,val)):rad('Adapter',esc(r.a),'Finns bara begagnad',`<a class="btn ghost" href="${begU('adapter',L.v)}">Sök begagnad</a>`));
 const bs=basRad(VA,val);if(bs)h.push(bs);
 if(bil()){const u=`../bil/${slug(L.m)}/${L.c}/`,t=L.s?bilStat(L.s):null,sida=x=>`<a href="${u}">${x}</a>`;let txt,ok=false;
  if(!L.s)txt=sida('Se vad som passar i bilen');
  else if(!BB[L.s])txt=UTAN_LISTA[L.s]?esc(UTAN_LISTA[L.s]):`Vi har inte ${esc(gen(listMarke(L.s)))} billista. Kolla bilens instruktionsbok`;
  else if(t.st==='ja'){ok=saker(t)&&!t.villkor;
   txt=(L.y&&!t.utanAr?`Godkänt för årsmodell ${L.y}${t.kaross?' ('+esc(t.kaross)+')':''}${t.galler?', men bara '+esc(t.galler):''}`:t.ar?`Godkänt för årsmodell ${t.ar}. Kolla att det gäller er bil`:'Godkänt, men listan anger ingen årsmodell')+`. ${t.plats?'Får sitta '+t.plats+', m':'M'}ed ${balte(t.bas)?'bilens bälte':inbyggd(t.bas)?'babyskyddets egna Isofix-fästen':esc(basKort(t.bas))}. ${t.villkor?`<strong>Tillverkarens villkor:</strong> ${esc(t.villkor)}. `:''}${sida('Se hela listan')}`}
  else if(t.st==='varierar')txt=`Beror på vilken version av bilen ni har. ${sida('Kontrollera i listan')}`;
  else if(t.st==='nej')txt=`<strong>Inte godkänt${L.y?' för årsmodell '+L.y:''}</strong> på ${esc(gen(listMarke(L.s)))} lista. ${sida('Se vad som är godkänt')}`;
  else txt=`${L.y?'Årsmodell '+L.y:'Bilen'} hittar vi inte på ${esc(gen(listMarke(L.s)))} lista för babyskyddet. Kolla bilens instruktionsbok. ${sida('Se vad som är godkänt')}`;
  h.push(rad('Bil',esc(bilNamn()),txt,ok?BOCK:''))}
 L.e.filter(x=>x.trim()).forEach(x=>h.push(rad('Önskas',esc(x),'')));
 return varn(L.v)+varn(L.s)+(bs?varn(bilStat(L.s).bas):'')+`<div class="slista">${h.join('')||'<div class="srad"><div><span>Listan är tom.</span></div></div>'}</div>${totalt(VA)}`;
}
function valda(n){
 const it=[['Barnvagn',L.v,'v'],['Bil',bilNamn()||(L.h?'Ingen bil':''),'b'],['Babyskydd',L.s||(L.k?'Inget valt':''),'s'],['Paketet','','']];
 return `<ol class="valda">${it.map(([t,val,k],i)=>{const nu=i+1===n,klar=!nu&&val;return `<li class="${nu?'nu':klar?'klar':''}"${nu?' aria-current="step"':''}>${klar?`<button type="button" data-andra="${k}"><small>${t}</small><b>${esc(val)}</b><em>Ändra</em></button>`:`<div><small>${t}</small><b>${nu?(n===4?'Klart':'Välj'):'–'}</b></div>`}</li>`}).join('')}</ol>`;
}
function skyddVal(){
 const ok=bilOk(),pass=S.filter(s=>match(L.v,s)),bada=ok?pass.filter(s=>ok.has(s)):pass,K=bada.length?bada:pass;
 const PK={},pak=s=>PK[s]??=(()=>{const V=varor(L.v,s);return valj(V,false)})(),helt=s=>{const p=pak(s);return p.b===1&&p.antal===p.V.length&&!p.utan.length},ord=s=>{const r=match(L.v,s);return [rec(s).length?1:0,ingenAdapter(r)||medfoljer(r)?0:adNy(r)?1:2,helt(s)?0:1]};
 const ny=K.filter(s=>nyProd('skydd',s)).sort((a,b)=>{const x=ord(a),y=ord(b);return x[0]-y[0]||x[1]-y[1]||x[2]-y[2]||sv(a,b)}),ovr=K.filter(s=>!nyProd('skydd',s));
 const rr=s=>{const p=nyProd('skydd',s);return `<button type="button" class="valrad" data-s="${esc(s)}"><span><b>${esc(s)}</b>${p?`<small>${helt(s)?`Hela paketet ${kr(pak(s).sum)}, allt hos ${esc(Object.keys(pak(s).butiker)[0])}`:`Säljs hos ${esc(butik((pak(s).med.skydd||[p.u])[0]))}`}</small>`:''}<small>${adTxt(match(L.v,s))}</small>${rec(s).length?'<small class="rc">Återkallelse, läs mer i nästa steg</small>':''}</span><i>Välj</i></button>`};
 const vad=ok&&bada.length?'både vagnen och bilen':'vagnen';
 return `<h1>Vilket babyskydd?</h1>${ok&&!bada.length&&pass.length?`<p class="hint">Inget babyskydd står på både vagnens och bilens listor. De här passar vagnen. Kolla bilen i bilens instruktionsbok.</p>`:''}`
 +(ny.length?`<h2 style="margin-top:14px">${ny.length} som säljs nu passar ${vad}${L.y&&bada.length?' från '+L.y:''}</h2><div class="vallista">${ny.slice(0,alla?99:6).map(rr).join('')}</div>${ny.length>6&&!alla?`<div class="knappar"><button type="button" class="btn ghost" data-alla="1">Visa alla ${ny.length}</button></div>`:''}`:`<p class="hint">Inget babyskydd som säljs nytt passar ${vad}, enligt tillverkarna.</p>`)
 +(ovr.length?`<details class="slas mer"><summary>Passar, men säljs bara begagnade (${ovr.length})</summary><div class="vallista" style="margin-top:12px">${ovr.map(rr).join('')}</div></details>`:'')
 +`<h2>Har ni redan ett babyskydd?</h2><div class="sok" id="ss"></div><button type="button" class="text" data-hoppa="k">Hoppa över</button>`;
}
function rita(){
 const el=$('ol');if(!D){el.innerHTML='<p>Kunde inte hämta listorna. Ladda om sidan.</p>';return}
 const n=steg();
 if(n===1){el.innerHTML=valda(1)+'<h1>Bygg ert startpaket</h1><p class="hint">Vi ser till att vagn, babyskydd, adapter och bil passar ihop. Vilken vagn vill ni ha?</p><div class="sok" id="sv"></div><h2>Vagnar som säljs nu</h2><div class="vallista" id="vl"></div>';
  const nya=V.filter(v=>nyProd('vagn',v)&&S.some(s=>match(v,s)&&nyProd('skydd',s))),vis=alla?nya:nya.slice(0,8);
  $('vl').innerHTML=vis.map(v=>`<button type="button" class="valrad" data-v="${esc(v)}"><span><b>${esc(v)}</b><small>Säljs hos ${esc(butik(nyProd('vagn',v).u))}</small></span><i>Välj</i></button>`).join('');
  if(!alla&&nya.length>8)$('vl').insertAdjacentHTML('afterend',`<div class="knappar"><button type="button" class="btn ghost" data-alla="1">Visa alla ${nya.length}</button></div>`);
  sokruta($('sv'),V.map(v=>({t:v,v})),x=>x&&ga({v:x,s:'',k:0}),{placeholder:'Sök vagn, till exempel Bugaboo Fox'});
 }else if(n===2&&L.c){el.innerHTML=valda(2)+`<h1>Vilken årsmodell är er ${esc(L.m+' '+bil()[0])}?</h1><p class="hint">Året avgör vad som är godkänt. Det står i registreringsbeviset.</p><div class="aren">${arsval().map(y=>`<button type="button" data-y="${y}">${y}</button>`).join('')}</div><button type="button" class="text" data-hoppa="yx">Vet inte</button>`;
 }else if(n===2){el.innerHTML=valda(2)+'<h1>Vilken bil har ni?</h1><p class="hint">Då visar vi bara babyskydd som är godkända i bilen.</p><div class="sok" id="sb"></div><button type="button" class="text" data-hoppa="h">Vi har ingen bil, hoppa över</button>';
  sokruta($('sb'),Object.keys(B?B.b:{}).flatMap(m=>B.b[m].map(x=>({t:m+' '+x[0],v:m+'|'+x[1],p:-B.b[m].length}))),x=>{if(x){const[m,c]=x.split('|');ga({m,c,h:0,y:0,yx:0})}},{placeholder:'Sök bil, till exempel Volvo XC60'});
 }else if(n===3){el.innerHTML=valda(3)+skyddVal();
  const ok=bilOk();sokruta($('ss'),S.map(s=>{const m=!!match(L.v,s);return{t:s,v:s,p:m?0:1,s:m?(ok&&ok.has(s)?'Passar vagnen och bilen':'Passar vagnen'):'Inte bekräftat på vagnen'}}),x=>x&&ga({s:x,k:0}),{placeholder:'Sök, till exempel Pebble eller Cloud'});
 }else if(egen){el.innerHTML=valda(4)+`<h1>${esc(L.t||'Ert startpaket')}</h1><p class="hint">Vad som passar kommer från tillverkarnas egna listor.</p>${lista()}
  <div class="knappar"><button type="button" class="btn ghost" data-dela="1">Dela som önskelista</button><button type="button" class="btn ghost" data-om="1">Börja om</button></div>
  <details class="slas mer" id="egna"><summary>Lägg till namn och egna önskningar</summary><div class="falt"><label>Listans namn<input id="t" maxlength="80" placeholder="Till exempel Saras och Johans bebis" value="${esc(L.t)}"></label><label>Egna önskningar, en per rad<textarea id="e" placeholder="Skötväska&#10;Regnskydd till vagnen">${esc(L.e.join('\n'))}</textarea></label><div><button type="button" class="btn ghost" data-spara="1">Spara</button></div></div></details>
  <p class="svarfot">Listan ligger i länken ni delar. Vi sparar ingenting om er.</p>`;
 }else{el.innerHTML=`<h1>${esc(L.t||'Vår önskelista')}</h1><p class="hint">Vad som passar kommer från tillverkarnas egna listor. Köper ni babyskyddet begagnat, fråga om det har varit med i en krock.</p>${lista()}
  <div class="knappar"><button type="button" class="btn ghost" data-dela="1">Dela listan</button><button type="button" class="btn ghost" data-min="1">Ändra listan</button><button type="button" class="btn ghost" data-om="1">Gör en egen</button></div>`}
 el.classList.remove('in');void el.offsetWidth;el.classList.add('in');
}
function dela(btn){
 const url=lankUrl(),text=(L.t||'Vår önskelista')+' – med vagn, babyskydd och adapter på samma ställe';
 if(navigator.share){navigator.share({title:L.t||'Vår önskelista',text,url}).catch(()=>{});return}
 navigator.clipboard.writeText(url).then(()=>{btn.textContent='Länken är kopierad'}).catch(()=>prompt('Kopiera länken:',url));
}
const minEgen=()=>{egen=true;try{sessionStorage.setItem('oobilo-egen','1')}catch(e){}};
$('ol').addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;const d=b.dataset;
 if(d.v)ga({v:d.v,s:'',k:0});else if(d.s)ga({s:d.s,k:0});else if(d.hoppa)ga({[d.hoppa]:1});
 else if(d.andra==='v')ga({v:'',s:'',k:0});else if(d.y)ga({y:+d.y,yx:0});else if(d.andra==='b')ga({m:'',c:'',h:0,y:0,yx:0});else if(d.andra==='s')ga({s:'',k:0});
 else if(d.kassa){kassa=d.kassa==='1';oppnade.clear();const y=scrollY;rita();scrollTo(0,y);if(kassa)$('kassa').scrollIntoView({block:'nearest'})}else if(d.kop){billigast=d.kop==='b';const y=scrollY;rita();scrollTo(0,y);$('ol').querySelector(`[data-kop=${d.kop}]`)?.focus({preventScroll:true})}else if(d.alla){alla=true;rita()}else if(d.dela)dela(b);else if(d.min){minEgen();rita()}
 else if(d.om){minEgen();ga({t:'',v:'',s:'',m:'',c:'',y:0,yx:0,e:[],h:0,k:0})}
 else if(d.spara){L.t=$('t').value.slice(0,80);L.e=$('e').value.split('\n').map(x=>x.trim().slice(0,120)).filter(Boolean).slice(0,30);history.replaceState(null,'','#l='+koda(L));rita()}});
// Länken öppnas som vanligt. Raden ritas om först efteråt, så att partnerlänken hinner med.
$('ol').addEventListener('click',ev=>{const a=ev.target.closest('a[data-u]');if(!a)return;const id=a.dataset.oppna,h=host(a.dataset.u);
 if(!ev.ctrlKey&&!ev.metaKey&&!ev.shiftKey){const w=window.open(a.href,'_blank');if(w){ev.preventDefault();try{if(flik[h]&&!flik[h].closed)flik[h].close()}catch(e){}flik[h]=w}}
 if(id)setTimeout(()=>{oppnade.add(id);const y=scrollY;rita();scrollTo(0,y)},400)});
addEventListener('hashchange',()=>{kassa=false;oppnade.clear();L=ren(fran());alla=false;rita();scrollTo(0,0)});
rita();
</script>"""


ISIZE_TEXT = ("Tillverkaren har ingen lista över bilmodeller för den här stolen. Den är godkänd som i-Size-stol (UN R129), "
              "och i-Size-stolar passar på de platser i bilen som bilens tillverkare har märkt i-Size. Kolla bilens instruktionsbok "
              "vilka platser det gäller, och följ stolens bruksanvisning.")


def isize_stolar() -> list[str]:
    return sorted([n for n, s in SPECS.items() if s.get("isize") and n not in BILAR.get("baser", {})], key=sv_sort)


def bygg_isize_stolar() -> None:
    for n in isize_stolar():
        s = SPECS[n]
        m = s.get("marke") or marke(n)
        vad = "babyskydd" if s["typ"] == "babyskydd" else "bilbarnstol"
        body = (f"<h1>I vilka bilar passar {e(n)}?</h1>"
                f'<div class="tankpa">{e(ISIZE_TEXT)}</div>{sak_knapp("t:" + slug(n)) if vad == "bilbarnstol" else ""}'
                f"{aterkall_html(n)}{kop_stol(n)}{spec_html(n)}{SAKERHET_BEG}"
                f'<p><a href="../../marke/{slug(m)}/{"babyskydd" if vad == "babyskydd" else "bilbarnstol"}/">Alla {e(m)}-{"babyskydd" if vad == "babyskydd" else "bilbarnstolar"}</a> · '
                f'<a href="../../guide/bakatvand-bilbarnstol/">Bakåtvända bilbarnstolar</a></p>')
        sida(f"stol/{slug(n)}/", f"{n}: i vilka bilar passar den, längd och vikt – {NAMN}",
             f"{n}: {spec_kort(n)}. i-Size-stol utan egen billista, passar på bilplatser märkta i-Size. Uppgifter från {m}.",
             body, [("Start", ""), ("Stolar", "stol/"), (n, None)])


def bygg_marken() -> None:
    """Märkessidor: /marke/<märke>/ samt /babyskydd/, /bilbarnstol/ och /barnvagn/ per märke.
    Bara produkter som redan finns i våra tillverkarkällor."""
    stolar_ok = {n: v for n, v in BILAR.get("baser", {}).items()
                 if v.get("typ") == "bilbarnstol" and any(r[4] for r in v.get("bilar", []))}
    baser_ok = {n for n, v in BILAR.get("baser", {}).items() if n in SKYDD_FOR_BAS and any(r[4] for r in v.get("bilar", []))}
    alla_skydd = sorted(set(SKYDD_MED_PAR) | set(BILBAS), key=sv_sort)
    M: "OrderedDict[str, dict]" = OrderedDict()
    def m_av(n, v=None):
        return (v or {}).get("marke") or marke(n)
    for v in VAGNAR:
        M.setdefault(m_av(v), {"vagn": [], "skydd": [], "stol": []})["vagn"].append(v)
    for s in alla_skydd:
        M.setdefault(m_av(s), {"vagn": [], "skydd": [], "stol": []})["skydd"].append(s)
    for n, v in stolar_ok.items():
        M.setdefault(m_av(n, v), {"vagn": [], "skydd": [], "stol": []})["stol"].append(n)
    for n in isize_stolar():
        g_ = M.setdefault(SPECS[n].get("marke") or marke(n), {"vagn": [], "skydd": [], "stol": []})
        g_["skydd" if SPECS[n]["typ"] == "babyskydd" else "stol"].append(n)
    M = OrderedDict(sorted(M.items(), key=lambda x: sv_sort(x[0])))

    def antal_bilar(n):
        return len({(r[0], r[1], r[2], r[3]) for r in BILAR["baser"].get(n, {}).get("bilar", []) if r[4]})

    def skydd_info(s):
        vagnar = sum(1 for (v, x) in PAR if x == s)
        baser = [b for b in BILBAS.get(s, []) if b in baser_ok]
        bilar = len({(r[0], r[1], r[2], r[3]) for b in baser for r in BILAR["baser"][b].get("bilar", []) if r[4]})
        delar = []
        if vagnar:
            delar.append(f"passar {vagnar} {'vagn' if vagnar == 1 else 'vagnar'}")
        if bilar:
            delar.append(f"godkänd i {bilar} bilmodeller och årsmodeller")
        return ", ".join(delar).capitalize()

    def skydd_kort(s, up):
        href = f"{up}babyskydd/{slug(s)}/" if s in SKYDD_MED_PAR else (f"{up}stol/{slug(s)}/" if s in isize_stolar() else "")
        baser = [b for b in BILBAS.get(s, []) if b in baser_ok]
        extra = (" Baser: " + ", ".join(baser) + ".") if baser else ""
        sk = spec_kort(s)
        return produktkort("skydd", s, href, "", (sk + ". " if sk else "") + skydd_info(s) + "." + extra)

    def stol_rad(n, up):
        if n not in BILAR.get("baser", {}):
            return (f'<li><a href="{up}stol/{slug(n)}/">{e(n)}<small>{(e(spec_kort(n)) + ". ") if spec_kort(n) else ""}i-Size: passar på bilplatser märkta i-Size</small></a></li>')
        pt = ' <span class="badge ok">Plustestad</span>' if n in PLUSTEST else ""
        return (f'<li><a href="{up}stol/{slug(n)}/">{e(n)}{pt}<small>{(e(spec_kort(n)) + ". ") if spec_kort(n) else ""}Godkänd i {antal_bilar(n)} bilmodeller och årsmodeller enligt tillverkaren</small></a></li>')

    def vagn_kort(v, up):
        n = sum(1 for (x, _) in PAR if x == v)
        return produktkort("vagn", v, f"{up}passar/{slug(v)}/", "", f"{n} babyskydd passar med rätt adapter")

    def vagn_tabell(lst):
        rad = ""
        for v in lst:
            xs = [x for (vv, x) in PAR if vv == v]
            mm = sorted({marke(x) for x in xs}, key=sv_sort)
            ad = [PAR[(v, x)]["a"] for x in xs]
            vanligast = max(set(ad), key=lambda a: (ad.count(a), a)) if ad else "–"
            rad += (f'<tr><td><a href="../../../passar/{slug(v)}/">{e(v)}</a></td><td>{len(xs)}</td><td>{e(", ".join(mm)) or "–"}</td><td>{e(vanligast)}</td></tr>')
        return f'<div class="tabwrap"><table class="ftab"><tr><th>Vagn</th><th>Babyskydd</th><th>Från märkena</th><th>Vanligaste adaptern</th></tr>{rad}</table></div>'

    def stol_tabell(lst, bil=True):
        rad = ""
        for n in lst:
            sp = SPECS.get(n) or {}
            href = f"../../../stol/{slug(n)}/" if n in BILAR.get("baser", {}) or n in isize_stolar() else f"../../../babyskydd/{slug(n)}/"
            rikt = ("bakåtvänt " + (cm(sp["bak"]) if sp.get("bak") else f"{sp['bak_kg'][0]}–{sp['bak_kg'][1]} kg") if sp.get("bak") or sp.get("bak_kg") else "")
            rikt += (", " if rikt and sp.get("fram") else "") + ("framåtvänt " + cm(sp["fram"]) if sp.get("fram") else "")
            rad += (f'<tr><td><a href="{href}">{e(n)}</a>{" (Plustestad)" if n in PLUSTEST else ""}</td><td>{cm(sp["lang"]) if sp.get("lang") else "–"}</td>'
                    f'<td>{("max " + f'{sp["vikt"]:g}'.replace(".", ",") + " kg") if sp.get("vikt") else "–"}</td><td>{rikt or "–"}</td><td>{antal_bilar(n) or "–"}</td></tr>')
        return ('<div class="tabwrap"><table class="ftab"><tr><th>Bilbarnstol</th><th>Längd</th><th>Vikt</th><th>Åkriktning</th><th>Godkända bilar</th></tr>' + rad + "</table></div>")

    def skydd_tabell(lst):
        rad = ""
        for n in lst:
            sp = SPECS.get(n) or {}
            nv = sum(1 for (_, x) in PAR if x == n)
            namn = f'<a href="../../../babyskydd/{slug(n)}/">{e(n)}</a>' if n in SKYDD_MED_PAR else f'<a href="../../../stol/{slug(n)}/">{e(n)}</a>' if n in isize_stolar() else e(n)
            rad += (f'<tr><td>{namn}</td><td>{nv or "–"}</td><td>{cm(sp["lang"]) if sp.get("lang") else "–"}</td>'
                    f'<td>{("max " + f'{sp["vikt"]:g}'.replace(".", ",") + " kg") if sp.get("vikt") else "–"}</td></tr>')
        return f'<div class="tabwrap"><table class="ftab"><tr><th>Babyskydd</th><th>Vagnar det passar på</th><th>Barnets längd</th><th>Vikt</th></tr>{rad}</table></div>'

    sidor_index = []
    for m, g in M.items():
        ms = slug(m)
        delsidor = []
        if g["skydd"]:
            up = "../../../"
            lst = sorted(g["skydd"], key=lambda s: kort_ordning("skydd", s))
            body = (f"<h1>{e(m)} babyskydd</h1><p class=\"ingress\">Alla {len(lst)} babyskydd från {e(m)} som finns i våra källor, "
                    f"med vilka barnvagnar de passar på och i vilka bilar tillverkaren har godkänt dem.</p>"
                    + SAKERHET_BEG + '<div class="pgrid">' + "".join(skydd_kort(s, up) for s in lst) + "</div>"
                    + f'<p><a href="../">Allt från {e(m)}</a> · <a href="{up}marke/">Alla märken</a></p>')
            mv = OrderedDict()
            for (v, x) in PAR:
                if x in lst:
                    mv.setdefault(marke(v), set()).add(v)
            mest = sorted(mv, key=lambda q: -len(mv[q]))
            faq = [(f"Vilka barnvagnar passar {m} babyskydd på?", f"Enligt våra källor passar babyskydd från {m} på vagnar från {', '.join(mest[:8])}. Vilken adapter som behövs beror på både vagnen och babyskyddet.", [])] if mest else []
            faq += [(f"Kan man använda {m} babyskydd med vilken adapter som helst?", "Nej. Adaptern måste vara gjord för just er vagn och godkänd för just ert babyskydd. Två babyskydd från samma märke kan behöva olika adaptrar.", [])] if mest else []
            body = body.replace('<p><a href="../">Allt', f"<h2>Jämför {e(m)} babyskydd</h2>" + skydd_tabell(lst) + (faq_html(faq) if faq else "") + '<p><a href="../">Allt', 1)
            sida(f"marke/{ms}/babyskydd/", f"{m} babyskydd: alla modeller och vagnar de passar på – {NAMN}",
                 f"{len(lst)} babyskydd från {m}: " + ", ".join(lst[:4]) + ". Se vilka barnvagnar och bilar de passar, enligt tillverkarna.",
                 body, [("Start", ""), ("Märken", "marke/"), (m, f"marke/{ms}/"), ("Babyskydd", None)], faq_ld(faq) if faq else None)
            delsidor.append(("babyskydd", "Babyskydd", len(lst)))
        if g["stol"]:
            up = "../../../"
            lst = sorted(g["stol"], key=lambda n: (n not in PLUSTEST, sv_sort(n)))
            ingr = (f"Alla {len(lst)} bilbarnstolar från {e(m)} som finns i tillverkarens egen lista över bilar. Tryck på en stol för att se i vilka bilar den är godkänd, och på vilka platser."
                    if not any(n in isize_stolar() for n in lst) else
                    f"{len(lst)} bilbarnstolar från {e(m)} med längd och vikt enligt tillverkaren. " + e(ISIZE_TEXT.replace("för den här stolen. Den är godkänd som i-Size-stol", "för de här stolarna. De är godkända som i-Size-stolar").replace("följ stolens", "följ stolarnas")))
            body = (f"<h1>{e(m)} bilbarnstol</h1><p class=\"ingress\">{ingr}</p>"
                    + SAKERHET_BEG + f'<ul class="grid">{"".join(stol_rad(n, up) for n in lst)}</ul>'
                    + f'<p><a href="{up}bilbarnstol/">Sök på er bil i stället</a> · <a href="../">Allt från {e(m)}</a></p>')
            plus = [n for n in lst if n in PLUSTEST]
            bakat = [n for n in lst if (SPECS.get(n) or {}).get("bak") and not (SPECS.get(n) or {}).get("fram")]
            faq = []
            if plus:
                faq.append((f"Vilka bilbarnstolar från {m} är Plustestade?", ", ".join(plus) + ".", []))
            if bakat:
                faq.append((f"Vilka {m}-stolar är bara bakåtvända?", ", ".join(f"{n} ({cm(SPECS[n]['bak'])})" for n in bakat[:8]) + ", enligt tillverkaren.", []))
            if any(antal_bilar(n) for n in lst):
                faq.append((f"Passar {m} bilbarnstol i vår bil?", "Det beror på bilens modell, årsmodell och plats. Tryck på stolen i tabellen eller sök på er bil, så ser ni vad tillverkaren har godkänt.", []))
            body = body.replace(f'<p><a href="{up}bilbarnstol/">Sök', f"<h2>Jämför {e(m)} bilbarnstolar</h2>" + stol_tabell(lst) + (faq_html(faq) if faq else "") + f'<p><a href="{up}bilbarnstol/">Sök', 1)
            sida(f"marke/{ms}/bilbarnstol/", f"{m} bilbarnstol: jämför modeller och bilar – {NAMN}",
                 f"{len(lst)} bilbarnstolar från {m}: " + ", ".join(lst[:4]) + ". Se i vilka bilar och på vilka platser de är godkända.",
                 body, [("Start", ""), ("Märken", "marke/"), (m, f"marke/{ms}/"), ("Bilbarnstol", None)], faq_ld(faq) if faq else None)
            delsidor.append(("bilbarnstol", "Bilbarnstolar", len(lst)))
        if g["vagn"]:
            up = "../../../"
            lst = sorted(g["vagn"], key=lambda v: kort_ordning("vagn", v))
            body = (f"<h1>{e(m)} barnvagn</h1><p class=\"ingress\">Alla {len(lst)} barnvagnar från {e(m)} i våra källor, "
                    f"och hur många babyskydd som passar på var och en.</p>"
                    + '<div class="pgrid">' + "".join(vagn_kort(v, up) for v in lst) + "</div>"
                    + f'<p><a href="../">Allt från {e(m)}</a> · <a href="{up}marke/">Alla märken</a></p>')
            pm = {}
            for v in lst:
                for (vv, x) in PAR:
                    if vv == v:
                        pm.setdefault(marke(x), set()).add(v)
            ordn = sorted(pm, key=lambda q: (-len(pm[q]), sv_sort(q)))
            faq = []
            if ordn:
                faq.append((f"Vilka babyskydd passar på {m} barnvagn?", f"Det beror på modellen. Babyskydd från {', '.join(ordn[:8])} finns med på listan för en eller flera vagnar från {m}.", []))
                if "Maxi-Cosi" in pm and m != "Maxi-Cosi":
                    faq.append((f"Passar Maxi-Cosi på {m}?", f"Ja, på {', '.join(sorted(pm['Maxi-Cosi'], key=sv_sort)[:8])}. Tryck på vagnen för att se vilka Maxi-Cosi-modeller och vilken adapter.", []))
            body = body.replace('<p><a href="../">Allt', f"<h2>Vilka babyskydd passar på {e(m)}?</h2>" + vagn_tabell(lst) + (faq_html(faq) if faq else "") + '<p><a href="../">Allt', 1)
            sida(f"marke/{ms}/barnvagn/", f"{m} barnvagn: babyskydd och adapter som passar – {NAMN}",
                 f"{len(lst)} barnvagnar från {m}: " + ", ".join(lst[:4]) + ". Se vilka babyskydd som passar och vilken adapter som behövs.",
                 body, [("Start", ""), ("Märken", "marke/"), (m, f"marke/{ms}/"), ("Barnvagn", None)], faq_ld(faq) if faq else None)
            delsidor.append(("barnvagn", "Barnvagnar", len(lst)))
        kort = "".join(f'<li><a href="{d}/">{e(m)} {t.lower()}<small>{n} modeller</small></a></li>' for d, t, n in delsidor)
        body = (f"<h1>{e(m)}</h1><p class=\"ingress\">Allt från {e(m)} i våra källor: vad det passar ihop med, enligt tillverkarnas egna listor.</p>"
                f'<ul class="grid">{kort}</ul>'
                + (f"<h2>{e(m)} babyskydd</h2>" + skydd_tabell(sorted(g["skydd"], key=lambda q: kort_ordning("skydd", q))).replace("../../../", "../../") if g["skydd"] else "")
                + (f"<h2>{e(m)} barnvagnar</h2>" + vagn_tabell(sorted(g["vagn"], key=lambda q: kort_ordning("vagn", q))).replace("../../../", "../../") if g["vagn"] else "")
                + (f'<h2>{e(m)} bilbarnstolar</h2>' + stol_tabell(sorted(g["stol"], key=lambda n: (n not in PLUSTEST, sv_sort(n)))).replace("../../../", "../../") if g["stol"] else "")
                + '<p><a href="../">Alla märken</a></p>')
        vad = ", ".join(t.lower() for _, t, _ in delsidor)
        sida(f"marke/{ms}/", f"{m}: {vad} och vad som passar ihop – {NAMN}",
             f"Alla {vad} från {m} och vad de passar till, enligt tillverkarnas listor.",
             body, [("Start", ""), ("Märken", "marke/"), (m, None)])
        sidor_index.append((m, ms, delsidor))
    li = "".join(f'<li><a href="{ms}/">{e(m)}<small>{", ".join(f"{n} {t.lower()}" for _, t, n in d)}</small></a></li>'
                 for m, ms, d in sidor_index)
    sida("marke/", f"Märken: babyskydd, bilbarnstolar och barnvagnar – {NAMN}",
         "Alla märken av babyskydd, bilbarnstolar och barnvagnar i Oobilo, med vad varje modell passar till enligt tillverkarna.",
         f"<h1>Märken</h1><p class=\"ingress\">Välj märke för att se alla modeller och vad de passar ihop med.</p><ul class=\"grid\">{li}</ul>",
         [("Start", ""), ("Märken", None)])


def bygg_faktasidor() -> None:
    """Två faktasidor från tillverkardata: hur länge babyskydd räcker, och bakåtvända bilbarnstolar."""
    up = "../../"
    skydd = sorted([(n, s) for n, s in SPECS.items() if s["typ"] == "babyskydd" and s.get("lang")],
                   key=lambda x: (-x[1]["lang"][1], sv_sort(x[0])))
    def lank_skydd(n):
        return (f'<a href="{up}babyskydd/{slug(n)}/">{e(n)}</a>' if n in SKYDD_MED_PAR
                else f'<a href="{up}stol/{slug(n)}/">{e(n)}</a>' if n in isize_stolar() else e(n))
    rader = "".join(f'<tr><td>{lank_skydd(n)}</td><td>{cm(s["lang"])}</td><td>{("max " + str(s["vikt"]) + " kg") if s.get("vikt") else "–"}</td>'
                    f'<td>{e(s.get("alder", "–"))}</td><td><a href="{e(s["kalla"])}" target="_blank" rel="noopener">Källa</a></td></tr>' for n, s in skydd)
    faq = [("Hur länge kan man använda ett babyskydd?",
            "Tills barnet når babyskyddets gräns för längd eller vikt, det som kommer först. De flesta babyskydd i tabellen räcker till 75–87 cm, ungefär 12–24 månader.", []),
           ("När ska man byta från babyskydd till bilbarnstol?",
            "När barnet har nått babyskyddets längd- eller viktgräns. Byt sedan till en bakåtvänd bilbarnstol. NTF rekommenderar bakåtvänt åkande till 4–5 års ålder.", [])]
    body = (f"<h1>Hur länge kan man använda babyskyddet?</h1>"
            f"<p class=\"ingress\">Varje babyskydd har en gräns för barnets längd och vikt. När barnet når den ska ni byta till en bilbarnstol. "
            f"Här är gränserna enligt tillverkarna, sorterade efter hur långt barnet får bli.</p>"
            f'<div class="tabwrap"><table class="ftab"><tr><th>Babyskydd</th><th>Barnets längd</th><th>Vikt</th><th>Ålder ungefär</th><th></th></tr>{rader}</table></div>'
            + faq_html(faq) +
            f'<p class="small">Fler babyskydd läggs till efter hand. Följ alltid bruksanvisningen för just ert babyskydd.</p>'
            f'<p><a href="../bakatvand-bilbarnstol/">Nästa steg: bakåtvända bilbarnstolar</a> · <a href="{up}marke/">Alla märken</a></p>')
    sida("guide/hur-lange-babyskydd/", f"Hur länge kan man använda babyskydd? Gränser per modell – {NAMN}",
         "Hur länge räcker babyskyddet? Barnets längd- och viktgräns för " + ", ".join(n for n, _ in skydd[:3]) + " med flera, enligt tillverkarna.",
         body, [("Start", ""), ("Guide", "guide/"), ("Hur länge babyskydd", None)], faq_ld(faq))

    stolar = sorted([(n, s) for n, s in SPECS.items() if s["typ"] == "bilbarnstol" and (s.get("bak") or s.get("bak_kg"))],
                    key=lambda x: (-(x[1].get("bak") or [0, 0])[1], -(x[1].get("vikt") or 0), sv_sort(x[0])))
    def bakt(s):
        return cm(s["bak"]) if s.get("bak") else f'{s["bak_kg"][0]}–{s["bak_kg"][1]} kg'
    rader = "".join(f'<tr><td><a href="{up}stol/{slug(n)}/">{e(n)}</a>{" <span class=\"badge ok\">Plustestad</span>" if n in PLUSTEST else ""}</td>'
                    f'<td>{bakt(s)}</td><td>{("max " + str(s["vikt"]).replace(".", ",") + " kg") if s.get("vikt") else "–"}</td>'
                    f'<td>{cm(s["fram"]) if s.get("fram") else "Nej"}</td><td>{e(s.get("montering", "–"))}</td></tr>' for n, s in stolar)
    faq = [("Hur länge ska barn åka bakåtvänt?",
            "NTF rekommenderar bakåtvänt åkande till 4–5 års ålder. Flera stolar i tabellen är godkända bakåtvänt upp till 125 cm, ungefär 7 år.", []),
           ("När får man vända bilbarnstolen framåt?",
            "Tidigast när stolens tillverkare tillåter det. För i-Size-stolar är det från 76 cm och 15 månader, men bakåtvänt är säkrare så länge barnet får plats.", [])]
    body = (f"<h1>Bakåtvänd bilbarnstol: hur länge och upp till vilken längd?</h1>"
            f"<p class=\"ingress\">Bakåtvända bilbarnstolar i vår databas, sorterade efter hur långt barnet får bli och fortfarande åka bakåtvänt. "
            f"Gränserna kommer från tillverkarna. Tryck på en stol för att se i vilka bilar den är godkänd.</p>"
            f'<div class="tabwrap"><table class="ftab"><tr><th>Bilbarnstol</th><th>Bakåtvänt</th><th>Vikt</th><th>Framåtvänt</th><th>Montering</th></tr>{rader}</table></div>'
            + faq_html(faq) + SAKERHET_BEG +
            f'<p><a href="{up}bilbarnstol/">Vilken bilbarnstol passar i er bil?</a> · <a href="../hur-lange-babyskydd/">Hur länge räcker babyskyddet?</a></p>')
    sida("guide/bakatvand-bilbarnstol/", f"Bakåtvänd bilbarnstol: längd- och viktgränser per modell – {NAMN}",
         "Hur länge kan barnet åka bakåtvänt? Gränser för " + ", ".join(n for n, _ in stolar[:3]) + " med flera, enligt tillverkarna, och i vilka bilar de passar.",
         body, [("Start", ""), ("Guide", "guide/"), ("Bakåtvänd bilbarnstol", None)], faq_ld(faq))


def bygg_resevagnar() -> None:
    up = "../../"
    vs = sorted([(n, s) for n, s in SPECS.items() if s["typ"] == "vagn" and s.get("kabin")], key=lambda x: (x[1].get("vikt_vagn") or x[1].get("vikt_total") or 99, sv_sort(x[0])))
    rader = "".join(f'<tr><td><a href="{up}passar/{slug(n)}/">{e(n)}</a></td><td>{e(s.get("ihop", "–"))}</td>'
                    f'<td>{(str(s.get("vikt_vagn") or s.get("vikt_total")).replace(".", ",") + " kg") if (s.get("vikt_vagn") or s.get("vikt_total")) else "–"}</td><td>{e(s.get("kabin", "–"))}</td>'
                    f'<td>{sum(1 for (x, _) in PAR if x == n)}</td></tr>' for n, s in vs)
    faq = [("Får man ta med barnvagn som handbagage?",
            "Det beror på flygbolaget. Vagnarna i tabellen är enligt tillverkarna gjorda för att få plats i bagagehyllan på de flesta flyg, men måtten för handbagage skiljer sig. Kolla alltid med flygbolaget före resan.", []),
           ("Vilken resevagn är lättast?",
            "Bland vagnarna i tabellen är Cybex Libelle, Joolz Aer och Joolz Aer+ lättast, 6 kg enligt tillverkarna.", [])] + [
           (f"Får {n} tas med som handbagage?", f"{s['kabin']}. " + (f"Hopfälld: {s['ihop']}. " if s.get("ihop") else "") + "Flygbolaget bestämmer, så kolla deras mått före resan.", []) for n, s in vs]
    body = (f"<h1>Resevagn som handbagage: mått och vikt</h1>"
            f"<p class=\"ingress\">Resevagnar som tillverkaren anger går att ta med som handbagage, med mått hopfälld och vikt. "
            f"Sista kolumnen visar hur många babyskydd som passar på vagnen.</p>"
            f'<div class="tabwrap"><table class="ftab"><tr><th>Vagn</th><th>Hopfälld</th><th>Vikt</th><th>Handbagage</th><th>Babyskydd som passar</th></tr>{rader}</table></div>'
            + faq_html(faq) +
            f'<p class="small">Fler vagnar läggs till efter hand. Alla uppgifter kommer från tillverkarnas egna sidor.</p>'
            f'<p><a href="{up}marke/">Alla märken</a> · <a href="{up}passar/">Kolla vilket babyskydd som passar</a></p>')
    sida("guide/resevagn-handbagage/", f"Resevagn som handbagage: mått hopfälld och vikt – {NAMN}",
         "Resevagnar som går att ta med som handbagage: " + ", ".join(n for n, _ in vs[:4]) + ". Mått hopfälld, vikt och vilka babyskydd som passar.",
         body, [("Start", ""), ("Guide", "guide/"), ("Resevagn handbagage", None)], faq_ld(faq))


EPOST = "oscar@oobilo.com"          # publik kontaktadress; samma adress står i site/index.html (TIPS_EPOST)
TRADEDOUBLER_ID = ""                # sajten godkänd 2026-12-24, behövs inte längre


# ---------- Rapporter med egna siffror (för länkar och press). Allt räknas om vid varje bygge. ----------
# Vanligaste personbilarna i trafik enligt car.info 2026-03-23, publicerat av Carup. Årsmodell 2015 ligger nära bilparkens medelålder.
I_TRAFIK = [("Volvo", "v70", 2015), ("Volkswagen", "golf", 2015), ("Volvo", "xc60", 2015), ("Volkswagen", "passat", 2015), ("Volvo", "v60", 2015),
            ("Kia", "ceed", 2015), ("BMW", "3-serie", 2015), ("BMW", "5-serie", 2015), ("Toyota", "yaris", 2015), ("Skoda", "octavia", 2015),
            ("Ford", "focus", 2015), ("Volvo", "v40", 2015), ("Toyota", "corolla", 2015), ("Volvo", "xc70", 2015), ("Volvo", "v90", 2017),
            ("Mercedes-Benz", "e-class", 2015), ("Saab", "9-3", 2011), ("Renault", "clio", 2015), ("Audi", "a4", 2015), ("Skoda", "fabia", 2015)]
I_TRAFIK_KALLA = "https://carup.se/i-topp-i-sverige-10-ar-efter-nedlaggningen/"
# Mest registrerade nya personbilar januari-november 2026 enligt Mobility Sweden (via Bilrad). (märke, modell, årsmodell, bara elbil, platsen på listan)
NYA_BILAR = [("Volvo", "xc60", 2026, False, 1), ("Volvo", "ex40", 2026, True, 2), ("Volvo", "xc40", 2026, False, 2), ("Tesla", "model-y", 2026, True, 3),
             ("Volvo", "ex30", 2026, True, 4), ("Volkswagen", "tiguan", 2026, False, 5), ("Volkswagen", "id-7", 2026, True, 6), ("Volkswagen", "id-7-tourer", 2026, True, 6),
             ("Skoda", "kodiaq", 2026, False, 7), ("Toyota", "yaris", 2026, False, 8), ("Kia", "ev3", 2026, True, 9), ("Polestar", "4", 2026, True, 10)]
NYA_BILAR_KALLA = "https://bilrad.se/biltester-topplistor/mest-salda-bilarna"


def skydd_i_bil(sd: dict, ar: int) -> list[str]:
    """Babyskydd där tillverkaren har godkänt minst en montering (bas, inbyggd Isofix eller bälte) för årsmodellen, utan motstridig rad."""
    ut = []
    for s, bb in BILBAS.items():
        for b in bb:
            rs = [r for r in sd["baser"].get(b, []) if (r[2] or 0) <= ar <= (r[3] or 9999)]
            if rs and all(r[4] for r in rs):
                ut.append(s)
                break
    return ut


def bygg_rapporter() -> None:
    up = "../../"
    listade = [s for s in BILBAS if any(b in BILAR["baser"] for b in BILBAS[s])]
    def rakna(lst):
        ut = []
        for x in lst:
            sd = BIL_SIDOR.get((x[0], x[1]))
            if not sd:
                print("RAPPORT: bilen saknas", x[0], x[1])
                continue
            ok = skydd_i_bil(sd, x[2])
            ut.append({"mk": x[0], "k": x[1], "namn": f"{x[0]} {sd['namn']}", "ar": x[2], "ok": ok, "ny": [s for s in ok if ny_prod("skydd", s)],
                       "el": len(x) > 3 and x[3], "plats": x[4] if len(x) > 4 else len(ut) + 1,
                       "marken": sorted({marke(s) for s in ok}, key=sv_sort)})
        return ut
    trafik, nya = rakna(I_TRAFIK), rakna(NYA_BILAR)
    if len(trafik) < 15 or len(nya) < 8:
        return
    storst = max(len(x["ok"]) for x in trafik + nya)
    def tabell(lst):
        rad = "".join(f'<tr><td>{x["plats"]}</td><td><a href="{up}bil/{slug(x["mk"])}/{x["k"]}/">{e(x["namn"])}</a>{" (elbil)" if x["el"] else ""}<br><span class="small">Årsmodell {x["ar"]}</span></td>'
                      f'<td><span class="stapel"><i style="width:{round(100 * len(x["ok"]) / storst)}%"></i></span><b>{len(x["ok"])}</b></td><td>{len(x["ny"])}</td></tr>' for x in lst)
        return ('<div class="tabwrap"><table class="ftab rapp bilrapp"><tr><th>Plats</th><th>Bil</th><th>Godkända<span class="bred"> babyskydd</span></th><th>Säljs nya</th></tr>' + rad + "</table></div>")
    snitt = lambda l: round(sum(len(x["ok"]) for x in l) / len(l))  # noqa: E731
    el = [x for x in nya if x["el"]]
    ovr = [x for x in nya if not x["el"]]
    tydligt = el and ovr and snitt(el) * 2 <= min(snitt(ovr), snitt(trafik))
    lagst = sorted(nya, key=lambda x: len(x["ok"]))[:3]
    fynd = (f"Elbilarna bland årets mest sålda bilar står med på tillverkarnas listor för i snitt {snitt(el)} babyskydd. För övriga bilar på samma lista är snittet {snitt(ovr)}, och för de vanligaste bilarna i trafik {snitt(trafik)}."
            if tydligt else f"De vanligaste bilarna i trafik står med på listorna för i snitt {snitt(trafik)} babyskydd, och årets mest sålda bilar för {snitt(nya)}.")
    raknat: dict[str, int] = {}
    unika = {(x["mk"], x["k"]): x for x in trafik + nya}
    for x in trafik + nya:
        for s in x["ny"]:
            raknat[s] = raknat.get(s, 0) + 1
    topp = sorted(raknat, key=lambda s: (-raknat[s], sv_sort(s)))[:10]
    alla_n = len(trafik) + len(nya)
    topprad = "".join(f'<tr><td><a href="{up}babyskydd/{slug(s)}/">{e(s)}</a></td><td>{raknat[s]} av {alla_n}</td></tr>' if s in SKYDD_MED_PAR else f"<tr><td>{e(s)}</td><td>{raknat[s]} av {alla_n}</td></tr>" for s in topp)
    lagtext = " och ".join(", ".join(f"{x['namn']} ({len(x['ok'])})" for x in lagst).rsplit(", ", 1))
    man = "januari februari mars april maj juni juli augusti september oktober november december".split()
    idag = date.today()
    datum = f"{idag.day} {man[idag.month - 1]} {idag.year}"
    faq = [("Betyder få godkända babyskydd att bilen är osäker?",
            "Nej. Det betyder att tillverkarna av babyskydd ännu inte har med bilen på sina listor. En ny bil hinner sällan provas i alla listor direkt. Kolla bilens instruktionsbok, där står vilka platser som är godkända för i-Size och Isofix.", []),
           ("Vad gör man om bilen saknas på listan?",
            "Läs bilens instruktionsbok och fråga babyskyddets tillverkare. En i-Size-märkt plats i bilen är gjord för babyskydd som är godkända enligt i-Size.", []),
           ("Hur är siffrorna räknade?",
            f"Vi räknar babyskydd där tillverkarens egen lista godkänner minst ett sätt att montera skyddet i bilen för den angivna årsmodellen. {len(listade)} babyskydd i vår databas har en sådan lista. Babyskydd utan lista räknas inte.", [])]
    body = f"""<h1>Så många babyskydd passar i Sveriges vanligaste bilar</h1>
<p class="ingress">{e(fynd)}</p>
<p>Vi har gått igenom tillverkarnas egna listor för {len(listade)} babyskydd och räknat hur många som är godkända i de bilar svenskarna kör mest, och i de bilar som säljs mest just nu. Lägst antal bland årets mest sålda bilar har {e(lagtext)}.</p>
<h2>Årets mest sålda bilar</h2>
<p>De tio mest registrerade nya personbilarna i Sverige januari–november 2026. Modeller som statistiken räknar ihop visas var för sig. ”Säljs nya” är hur många av de godkända babyskydden som går att köpa nya i dag.</p>
{tabell(nya)}
<p class="small">Bilarna: <a href="{NYA_BILAR_KALLA}" target="_blank" rel="noopener">Mobility Sweden via Bilrad</a>. Volvo EX40 hette tidigare XC40 Recharge. Står bara det gamla namnet på en lista räknas den inte för EX40.</p>
<h2>De vanligaste bilarna i trafik</h2>
<p>De 20 vanligaste personbilarna på svenska vägar. Vi har räknat på årsmodell 2015, eftersom den svenska bilen i snitt är drygt elva år. Volvo V90 och Saab 9-3 räknas på en årsmodell då de tillverkades.</p>
{tabell(trafik)}
<p class="small">Bilarna: <a href="{I_TRAFIK_KALLA}" target="_blank" rel="noopener">car.info via Carup</a>, mars 2026.</p>
<h2>Babyskydden som är godkända i flest av bilarna</h2>
<p>Babyskydd som säljs nya i dag, och hur många av de {alla_n} raderna ovan de är godkända i.</p>
<div class="tabwrap"><table class="ftab"><tr><th>Babyskydd</th><th>Godkänt i</th></tr>{topprad}</table></div>
{faq_html(faq)}
<h2>Så ska siffrorna läsas</h2>
<ul class="punkter">
<li>Siffran visar hur många babyskydd som står med på tillverkarnas listor, inte hur säker bilen är.</li>
<li>Saknas en bil på en lista kan babyskyddet ändå passa. Tillverkaren har då inte uttalat sig om bilen.</li>
<li>Vissa godkännanden gäller bara en viss plats eller med ett villkor. Tryck på bilen för att se vad som gäller.</li>
<li>Listorna hämtas på nytt varje vecka, så siffrorna kan ändras. Senast räknat {datum}.</li>
</ul>
<h2>Använd gärna siffrorna</h2>
<p>Skriver du om barn i bil får du gärna använda tabellerna. Ange Oobilo som källa och länka hit. <a href="siffror.csv" download>Ladda ner siffrorna (CSV)</a> eller mejla <a href="mailto:{EPOST}">{EPOST}</a> om du behöver något annat uttag.</p>
<p><a class="btn" href="{up}bil/">Kolla er bil</a></p>"""
    url = f"{BASE}guide/babyskydd-vanligaste-bilarna/"
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": "Så många babyskydd passar i Sveriges vanligaste bilar", "description": fynd, "inLanguage": "sv",
           "datePublished": "2026-12-28", "dateModified": idag.isoformat(), "mainEntityOfPage": url, "author": {"@type": "Organization", "name": NAMN, "url": BASE}, "publisher": {"@type": "Organization", "name": NAMN, "url": BASE}},
          {"@context": "https://schema.org", "@type": "Dataset", "name": "Godkända babyskydd i Sveriges vanligaste bilar", "description": f"Antal babyskydd som tillverkarna har godkänt i {len(unika)} bilmodeller, räknat ur tillverkarnas egna listor.",
           "url": url, "inLanguage": "sv", "dateModified": idag.isoformat(), "creator": {"@type": "Organization", "name": NAMN, "url": BASE}, "isAccessibleForFree": True,
           "distribution": [{"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": url + "siffror.csv"}]}, faq_ld(faq)]
    sida("guide/babyskydd-vanligaste-bilarna/", "Så många babyskydd passar i Sveriges vanligaste bilar 2026", fynd, body,
         [("Start", ""), ("Guide", "guide/"), ("Babyskydd i vanligaste bilarna", None)], ld)
    rader = ["lista;plats;bil;arsmodell;godkanda_babyskydd;varav_saljs_nya;marken"]
    for namn, lst in (("Mest sålda nya bilar jan-nov 2026", nya), ("Vanligaste bilarna i trafik mars 2026", trafik)):
        rader += [f'{namn};{x["plats"]};{x["namn"]};{x["ar"]};{len(x["ok"])};{len(x["ny"])};{", ".join(x["marken"])}' for x in lst]
    (SITE / "guide/babyskydd-vanligaste-bilarna/siffror.csv").write_text("\ufeff" + "\r\n".join(rader) + "\r\n", encoding="utf-8")

    # Barnvagnarna som passar flest babyskydd
    v_antal = {v: [s for (vv, s) in PAR if vv == v and PAR[(vv, s)]["st"] == "Tillverkare"] for v in VAGNAR}
    lista = sorted([v for v in VAGNAR if ny_prod("vagn", v) and v_antal[v]], key=lambda v: (-len(v_antal[v]), sv_sort(v)))[:20]
    if len(lista) < 8:
        return
    mest = len(v_antal[lista[0]])
    vr = "".join(f'<tr><td><a href="{up}passar/{slug(v)}/">{e(v)}</a></td><td><span class="stapel"><i style="width:{round(100 * len(v_antal[v]) / mest)}%"></i></span><b>{len(v_antal[v])}</b></td>'
                 f'<td class="bred">{e(", ".join(sorted({marke(s) for s in v_antal[v]}, key=sv_sort)))}</td></tr>' for v in lista)
    vfaq = [("Vilken barnvagn passar flest babyskydd?", f"Bland vagnar som säljs nya i dag ligger {lista[0]} högst i vår databas, med {mest} babyskydd som tillverkaren har bekräftat. Därefter kommer {lista[1]} ({len(v_antal[lista[1]])}) och {lista[2]} ({len(v_antal[lista[2]])}).", []),
            ("Behövs det alltid en adapter?", "Oftast, men inte alltid. Vissa vagnar har fäste för babyskydd inbyggt eller adaptrar med i kartongen. Tryck på vagnen för att se vad som gäller för just ert babyskydd.", [])]
    vbody = f"""<h1>Barnvagnarna som passar flest babyskydd</h1>
<p class="ingress">{e(lista[0])} ligger högst med {mest} bekräftade babyskydd. Här är de {len(lista)} vagnar som ger er störst valfrihet.</p>
<p>Har ni inte valt babyskydd än, eller tänker köpa det begagnat, är det en fördel om vagnen passar många. Vi har räknat babyskydd som vagnens eller babyskyddets tillverkare själv har bekräftat, även äldre modeller som bara finns begagnade. Bara vagnar som säljs nya är med.</p>
<div class="tabwrap"><table class="ftab rapp"><tr><th>Barnvagn</th><th>Babyskydd</th><th class="bred">Från märkena</th></tr>{vr}</table></div>
{faq_html(vfaq)}
<h2>Så ska siffrorna läsas</h2>
<ul class="punkter"><li>Siffran säger inget om hur bra vagnen är, bara hur många babyskydd som är bekräftade.</li><li>En del tillverkare skriver bara ut märken och inte modeller. Då kan fler babyskydd passa än vi visar.</li><li>Senast räknat {datum}.</li></ul>
<p>Använd gärna siffrorna, ange Oobilo som källa och länka hit.</p>
<p><a class="btn" href="{up}passar/">Kolla er vagn</a></p>
<p><a href="../babyskydd-vanligaste-bilarna/">Så många babyskydd passar i Sveriges vanligaste bilar</a></p>"""
    vdesc = f"{lista[0]} passar {mest} babyskydd. Se de {len(lista)} barnvagnar som passar flest babyskydd enligt tillverkarna, och från vilka märken."
    sida("guide/barnvagnar-som-passar-flest-babyskydd/", "Barnvagnarna som passar flest babyskydd 2026", vdesc, vbody,
         [("Start", ""), ("Guide", "guide/"), ("Barnvagnar som passar flest babyskydd", None)],
         [{"@context": "https://schema.org", "@type": "Article", "headline": "Barnvagnarna som passar flest babyskydd", "description": vdesc, "inLanguage": "sv", "datePublished": "2026-12-28", "dateModified": idag.isoformat(),
           "author": {"@type": "Organization", "name": NAMN, "url": BASE}, "publisher": {"@type": "Organization", "name": NAMN, "url": BASE}}, faq_ld(vfaq)])


def bygg_mina_saker() -> None:
    """Mina saker: föräldern sparar det de har i sin egen webbläsare. Här byggs bara listorna som sidan jämför mot."""
    ut = SITE / "mina-saker"
    (ut / "bil").mkdir(parents=True, exist_ok=True)
    fil = SITE / "koppriser.json"
    K = json.loads(fil.read_text(encoding="utf-8")) if fil.exists() else {"uppdaterad": None, "u": {}}
    marknamn = {n: MARKNAMN.get(m, m) for xs in (VAGNAR, sorted(set(SKYDD) | set(BILBAS), key=sv_sort)) for m, ns in grupper(xs) for n in ns}
    def aterkallad(n):
        return [[r[1], r[2], r[3]] for r in RECALLS if r[0] and re.search(r[0], n)]
    def grund(n, har_sida, mk):
        sp = SPECS.get(n, {})
        return [n, slug(n), mk, sp.get("lang"), sp.get("vikt"), int(har_sida), aterkallad(n)]
    skydd = sorted(set(SKYDD) | set(BILBAS), key=sv_sort)
    stolar = sorted([n for n, v in BILAR["baser"].items() if v.get("typ") == "bilbarnstol" and any(r[4] for r in v.get("bilar", []))]
                    + [n for n in isize_stolar() if SPECS[n]["typ"] == "bilbarnstol"], key=sv_sort)
    baser = sorted(SKYDD_FOR_BAS, key=sv_sort)
    bidx, tidx, sidx = ({n: i for i, n in enumerate(xs)} for xs in (baser, stolar, skydd))
    def kop(n):
        if not (p := ny_prod("stol", n)):
            return None
        flode = (PRISER.get("stol") or {}).get(n)
        if flode:
            return [flode[2], flode[0], flode[1] or butik(flode[2])]
        k = K["u"].get(p["u"])
        return None if k and not k[1] else [p["u"], k[0] if k else None, butik(p["u"])]
    tr = []
    for n in stolar:
        sp, i_lista = SPECS.get(n, {}), n in BILAR["baser"]
        # Bara den bakåtvända längden används för förslag. Stolar som även går att vända framåt behöver tillverkarens bakåtvända gräns.
        bak = sp.get("bak")
        tr.append(grund(n, True, (BILAR["baser"][n].get("marke") if i_lista else sp.get("marke")) or marke(n)) + [bak, int(n in PLUSTEST), int(not i_lista), kop(n)])
    adaptrar: dict[str, int] = {}
    par: dict[int, dict] = {}
    for (v, s), r in PAR.items():
        par.setdefault(VAGNAR.index(v), {})[sidx[s]] = adaptrar.setdefault(r["a"], len(adaptrar))
    data = {"d": K["uppdaterad"], "v": [grund(v, True, marknamn[v]) for v in VAGNAR], "s": [grund(s, s in SKYDD_MED_PAR, marknamn[s]) for s in skydd], "t": tr,
            "p": par, "a": list(adaptrar), "bas": baser, "bs": {sidx[s]: [bidx[b] for b in bb if b in bidx] for s, bb in BILBAS.items()}}
    for t in ("v", "s", "t"):
        slugar = [r[1] for r in data[t]]
        if len(slugar) != len(set(slugar)):
            raise SystemExit(f"Två saker har samma adress i Mina saker ({t})")
    (ut / "data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # En rad per stol eller bas och årsspann: [nummer, från, till, godkänd, tillverkarens villkor, ev. variant]. Samma form som i önskelistan.
    def rader(d, idx):
        return [list(x) if x[5] else list(x[:5]) for x in sorted({
            (idx[b], r[2] or 0, r[3] or 0, int(bool(r[4])),
             "; ".join(x for x in ("har bilen förvaringsfack i golvet, fråga bilens tillverkare först" if len(r) > 5 and r[5] else "", str(r[6]) if len(r) > 6 and r[6] else "") if x), VARIANT.get(id(r), ""))
            for b, rs in d.items() if b in idx for r in rs})]
    per: dict[str, dict] = {}
    for (mk, k), sd in BIL_SIDOR.items():
        per.setdefault(slug(mk), {})[k] = {"b": rader(sd["baser"], bidx), "t": rader(sd["stolar"], tidx)}
    for mk, d in per.items():
        (ut / "bil" / f"{mk}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    sida("mina-saker/", f"Mina saker: håll koll på vagn, babyskydd och bil – {NAMN}",
         "Spara barnvagnen, babyskyddet och bilen ni har. Se vad som passar ihop, när babyskyddet blir för litet och vilken bilbarnstol som är godkänd i er bil.",
         (ROOT / "scripts" / "mina_saker.html").read_text(encoding="utf-8"), [("Start", ""), ("Mina saker", None)])


def bygg_bilval() -> None:
    """Liten lista med bilmärken och modeller till valet på startsidan."""
    ut: dict = {}
    for (mk, k), sd in sorted(BIL_SIDOR.items(), key=lambda x: (sv_sort(x[0][0]), sv_sort(x[1]["namn"]))):
        ut.setdefault(mk, [slug(mk), []])[1].append([sd["namn"], k])
    (SITE / "bilval.json").write_text(json.dumps(ut, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


MARKNAMN = {"ABC": "ABC Design"}
EGNA = ("Baby Monsters", "Babystyle", "Babyzen")


def grupper(namn: list[str]) -> list:
    """Som gruppera, men märken som bara delar första ordet får egna rader."""
    g: dict = {}
    for m, xs in gruppera(namn).items():
        for n in xs:
            g.setdefault(next((x for x in EGNA if n.startswith(x)), m), []).append(n)
    return sorted(g.items(), key=lambda x: sv_sort(MARKNAMN.get(x[0], x[0])))


def bygg_vagnval() -> None:
    """Märken och modeller till väljaren för vagn och babyskydd."""
    def lista(namn):
        return {MARKNAMN.get(m, m): [[(n[len(MARKNAMN.get(m, m)):].strip() if n.startswith(MARKNAMN.get(m, m) + " ") and " / " not in n[:len(m) + 3] else n), slug(n)] for n in xs] for m, xs in grupper(namn)}
    (SITE / "vagnval.json").write_text(json.dumps({"vagn": lista([v for v in VAGNAR if any(x == v for (x, _) in PAR)]), "skydd": lista(SKYDD_MED_PAR)},
                                                  ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def bygg_kontakt() -> None:
    mejl = f'<a href="mailto:{EPOST}">{EPOST}</a>'
    sajtid = f"<p>Tradedoubler sajt-ID: {TRADEDOUBLER_ID}</p>" if TRADEDOUBLER_ID else ""
    sida("kontakt/", f"Kontakta oss – {NAMN}", f"Mejla {NAMN} om du har en fråga, hittat ett fel eller saknar en barnvagn eller ett babyskydd.",
         f"""<h1>Kontakta oss</h1>
<p>Vi är två kollegor i Göteborg som driver {NAMN}. Mejla den ni vill, vi läser båda.</p>
<div class="kontaktkort"><a href="mailto:oscar@oobilo.com"><b>Oscar</b><span>oscar@oobilo.com</span></a><a href="mailto:filip@oobilo.com"><b>Filip</b><span>filip@oobilo.com</span></a></div>
<h2>Hör gärna av dig om</h2>
<ul><li>du har hittat en uppgift som inte stämmer</li><li>du saknar en barnvagn, ett babyskydd eller en bil</li><li>du representerar en butik eller tillverkare</li></ul>
<p>Hittar du ett fel om vad som passar får du gärna skicka med en länk till tillverkarens uppgift, så rättar vi det först.</p>
<p>Läs mer <a href="{BASE}#om">om oss</a>, om <a href="{BASE}#integritet">integritet</a> och om <a href="{BASE}cookies/">cookies</a>.</p>
{sajtid}""", [("Kontakt", "")])
    sida("cookies/", f"Cookiepolicy – {NAMN}", f"{NAMN} sätter inga egna cookies. Här står vad som sparas i din webbläsare och vad som gäller när du klickar vidare till en butik.",
         f"""<h1>Cookiepolicy</h1>
<p>Senast uppdaterad 29 december 2026.</p>
<p><b>{NAMN} sätter inga cookies.</b> Därför visar vi ingen ruta där du ska godkänna något.</p>
<h2>Vad är en cookie?</h2>
<p>En cookie, eller kaka, är en liten textfil som en webbplats sparar i din webbläsare. Den kan användas för att komma ihåg dig eller följa vad du gör.</p>
<h2>Det här sparas i din webbläsare</h2>
<p>Det du lägger in i Mina saker, även barnets längd, sparas i webbläsarens egen lagring. Det gör också dina val i guiden, filtren under Köp och sälj, länet du väljer och annonsutkast. På så sätt finns de kvar nästa gång. Det är inte cookies, och vi kan inte se innehållet. Du tar bort det genom att rensa webbplatsdata i webbläsaren.</p>
<h2>Besöksstatistik</h2>
<p>Vi räknar besök med GoatCounter, som inte använder cookies.</p>
<h2>När du klickar vidare till en butik</h2>
<p>Butikerna har egna cookies och egna regler. Vissa länkar kan vara annonslänkar. Då kan klicket gå via ett annonsnätverk, till exempel Addrevenue. Nätverket och butiken kan då sätta en cookie för att se att köpet kom från oss. Det sker först när du klickar på länken. Du kan blockera eller ta bort cookies i webbläsarens inställningar.</p>
<h2>Frågor</h2>
<p>Mejla {mejl}. Läs också om <a href="{BASE}#integritet">integritet</a>.</p>""", [("Cookies", "")])


def main() -> None:
    for d in ("passar", "babyskydd", "guide", "bil", "stol", "bilbarnstol", "onskelista", "marke", "kontakt", "cookies", "mina-saker"):
        shutil.rmtree(SITE / d, ignore_errors=True)
    URLS.append(BASE)
    bygg_oversikt()
    for v in VAGNAR:
        bygg_vagn(v)
    for (v, s), r in PAR.items():
        bygg_par(v, s, r)
    for s in SKYDD_MED_PAR:
        bygg_skydd(s)
    bygg_guide()
    bygg_bilar()
    bygg_stolar()
    bygg_valj_stol()
    bygg_onskelista()
    bygg_isize_stolar()
    bygg_marken()
    bygg_faktasidor()
    bygg_resevagnar()
    bygg_kontakt()
    bygg_bilval()
    bygg_vagnval()
    bygg_mina_saker()
    bygg_rapporter()
    idag = date.today().isoformat()
    (SITE / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{html.escape(u)}</loc><lastmod>{idag}</lastmod></url>\n" for u in URLS)
        + "</urlset>\n", encoding="utf-8")
    (SITE / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n", encoding="utf-8")
    print(f"{len(URLS)} sidor: {len(BIL_SIDOR)} bilar, {len(VAGNAR)} vagnar, {len(SKYDD_MED_PAR)} babyskydd, {len(PAR)} kombinationer")


if __name__ == "__main__":
    main()
