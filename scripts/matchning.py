"""Känner igen vagn- och babyskyddsmodeller i en annonsrubrik, utifrån databasen i site/compat.json.

Resultatet är alltid en gissning ("trolig modell"): säljarens rubrik avgör, och sajten
säger aldrig att något passar bara utifrån rubriken.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMPAT = json.loads((ROOT / "site" / "compat.json").read_text(encoding="utf-8"))

# Hur märkena kan stavas i en rubrik.
MARKEN = {
    "Maxi-Cosi": r"maxi[\s\-]?cosi|maxicosi",
    "Britax Römer": r"britax|r[öo]mer",
    "Bébé Confort": r"b[ée]b[ée][\s\-]?confort",
    "Stokke": r"stokke|babyzen",
    "BeSafe": r"be[\s\-]?safe",
    "Baby Jogger": r"baby\s?jogger",
}

# Vagnar: (namn i databasen, märke, modell, undantag). Modell och märke måste båda finnas i rubriken,
# utom när modellnamnet är unikt nog (märket står då som None).
VAGNAR = [
    ("Bugaboo Butterfly 2", r"bugaboo", r"butterfly\s?2", None),
    ("Bugaboo Butterfly (första generationen)", r"bugaboo", r"butterfly", r"butterfly\s?2"),
    ("Bugaboo Dragonfly", r"bugaboo", r"dragonfly", None),
    ("Bugaboo Fox 5 / Fox 5 Renew", r"bugaboo", r"\bfox\s?5", None),
    ("Bugaboo Fox Cub", r"bugaboo", r"\bfox\s?cub\b", None),
    ("Bugaboo Fox", r"bugaboo", r"\bfox\b|\bbuffalo\b|\blynx\b", r"fox\s?(5|cub)"),
    ("Bugaboo Cameleon 3 Plus", r"bugaboo|cameleon", r"cameleon\s?3\s?(\+|plus)", None),
    ("Bugaboo Cameleon 3", r"bugaboo|cameleon", r"cameleon\s?3", r"cameleon\s?3\s?(\+|plus)"),
    ("Thule Urban Glide 3 Double", r"thule", r"urban\s?glide.*(double|dubbel|syskon)", None),
    ("Thule Charm", r"thule", r"\bcharm\b", None),
    ("Thule Urban Glide 3", r"thule", r"(urban\s?)?glide\s?(3|4[\s\-]?wheel)", r"double|dubbel|syskon"),
    ("Thule Sleek 2", r"thule", r"\bsleek\s?2", None),
    ("Thule Sleek", r"thule", r"\bsleek\b", r"sleek\s?2"),
    ("Bugaboo Donkey 6", r"bugaboo", r"donkey\s?6", None),
    ("Bugaboo Donkey 5", r"bugaboo", r"donkey\s?5", None),
    ("Bugaboo Donkey 3", r"bugaboo", r"donkey\s?3", None),
    ("Bugaboo Donkey 2", r"bugaboo", r"donkey\s?2", None),
    ("Bugaboo Donkey (första generationen)", r"bugaboo", r"donkey\s?(1|one)\b|första\s?generation", None),
    ("Bugaboo Bee 6", r"bugaboo", r"\bbee\s?6", None),
    ("Bugaboo Bee 5", r"bugaboo", r"\bbee\s?5", None),
    ("Bugaboo Bee 3", r"bugaboo", r"\bbee\s?3", None),
    ("Cybex Priam", r"cybex", r"priam", r"priam\s?4|e-priam"),
    ("Stokke Xplory X", r"stokke", r"xplory\s?x\b", None),
    ("Silver Cross Reef", r"silver\s?cross", r"\b(reef|dune)\b", None),
    ("Joie Litetrax / Mytrax Pro", r"joie", r"litetrax|mytrax", None),
    ("Joolz Day5", r"joolz", r"day\s?5", None),
    ("Joolz Day+", r"joolz", r"day\s?(\+|plus|3|2)", r"day\s?5"),
    ("Stokke YOYO 5", MARKEN["Stokke"], r"yo[\s\-]?yo\W{0,2}(5|⁵)", None),
    ("Stokke / Babyzen YOYO", MARKEN["Stokke"], r"yo[\s\-]?yo", None),
    ("Stokke Trailz", MARKEN["Stokke"], r"trailz", None),
    ("Stokke Scoot", MARKEN["Stokke"], r"\bscoot\b", None),
    ("Stokke Crusi", MARKEN["Stokke"], r"crusi", None),
    ("Stokke Beat", MARKEN["Stokke"], r"\bbeat\b", None),
    ("Silver Cross Wave / Coast", r"silver\s?cross", r"\b(wave|coast)\b", None),
    ("Silver Cross Tide", r"silver\s?cross", r"\btide\b", None),
    ("Joolz Aer2", r"joolz", r"\baer\s?(2|²)", None),
    ("Joolz Aer+", r"joolz", r"\baer\s?(\+|plus)", r"aer\s?2"),
    ("Joolz Aer", r"joolz", r"\baer\b", r"aer\s?(2|\+|plus)"),
    ("Joolz Geo 3 / Geo 5", r"joolz", r"geo\s?(3|5)", None),
    ("Joolz Hub2", r"joolz", r"\bhub\s?(2|²)", None),
    ("Joolz Hub / Hub+", r"joolz", r"\bhub\b", r"hub\s?2"),
    ("UPPAbaby Minu", r"uppa\s?baby", r"\bminu\b", r"minu\s?v?3"),
    ("Nuna Triv Next", r"nuna", r"triv", None),
    ("Nuna Demi Next", r"nuna", r"demi", None),
    ("Nuna Swiv", r"nuna", r"swiv", None),
    ("Mutsy Nio", r"mutsy", r"\bnio\b", None),
    ("Mutsy iGo", r"mutsy", r"\bi-?go\b", None),
    ("Thule Shine", r"thule", r"\bshine\b", None),
    ("Emmaljunga Double SENTO", r"emmaljunga", r"double\s?sento", None),
    ("Emmaljunga NXT 3.0 / Sento", r"emmaljunga", r"sento|nxt\s?(90|60|310)?\s?3\.0|alu\s?s|super\s?sonic", r"edge|viking|mondial|duo s\b|double|twin"),
    ("Britax Römer Smile III / 4 / 5Z", MARKEN["Britax Römer"], r"smile\s?(5z|4|iii|3)", None),
    ("Britax Römer B-Agile Double", MARKEN["Britax Römer"], r"b[\s\-]?agile.*(double|dubbel|syskon)", None),
    ("Britax Römer B-Agile M / R", MARKEN["Britax Römer"], r"b[\s\-]?agile", r"double|dubbel|syskon|agile\s?[34]\b|plus"),
    ("Britax Römer Affinity 2 / Smile 2 / B-Ready", MARKEN["Britax Römer"], r"affinity|smile\s?2\b|b[\s\-]?ready", None),
    ("Cybex Balios S / Talos S", r"cybex", r"balios|talos", None),
    ("Cybex Gazelle S", r"cybex", r"gazelle", None),
    ("Cybex Eezy S", r"cybex", r"eezy", None),
    ("Cybex Melio", r"cybex", r"melio", None),
    ("Cybex Libelle / Orfeo", r"cybex", r"libelle|orfeo", None),
    ("Cybex Avi / Avi Spin", r"cybex", r"\bavi\b", None),
    ("Cybex Beezy", r"cybex", r"beezy", None),
    ("Cybex Eos Lux", r"cybex", r"\beos\b", None),
    ("Cybex Coya", r"cybex", r"coya", None),
    ("Cybex Mios", r"cybex", r"mios", None),
    ("UPPAbaby Vista / Cruz", r"uppa\s?baby", r"\b(vista|cruz)\b", r"20(0\d|1[0-4])"),
    ("Nuna Mixx Next", r"nuna", r"\bmixx\b", r"mixx\s?2"),
    ("Mutsy Nexo", r"mutsy", r"\bnexo\b", None),
    ("Mutsy Evo", r"mutsy", r"\bevo\b", None),
    ("Baby Jogger City Mini GT2 Double", r"baby\s?jogger|city\s?mini", r"city\s?mini\s?gt\s?2.*(double|duo|dubbel|syskon|tvilling)", None),
    ("Baby Jogger City Mini GT2", r"baby\s?jogger|city\s?mini", r"city\s?mini\s?gt\s?2", r"double|duo|dubbel|syskon|tvilling"),
    ("Baby Jogger City Mini GT (före 2019)", r"baby\s?jogger|city\s?mini", r"city\s?mini\s?gt\b(?!\s?[23])", r"double|duo|dubbel|syskon|tvilling"),
    ("Baby Jogger City Mini (före 2019)", r"baby\s?jogger", r"city\s?mini\b(?!\s?(gt|2|3|air|zip))", r"double|duo|dubbel|syskon|tvilling"),
    ("Baby Jogger City Elite 2", r"baby\s?jogger|city\s?elite", r"city\s?elite\s?2", None),
    ("Baby Jogger City Select 2", r"baby\s?jogger|city\s?select", r"city\s?select\s?2", None),
    ("Baby Jogger City Sights", r"baby\s?jogger|city\s?sights", r"city\s?sights", None),
    ("Elodie Mondo", r"elodie", r"\bmondo\b", None),
    ("Maxi-Cosi Fame Cabin", r"maxi[\s\-]?cosi", r"\bfame\s?cabin", None),
    ("Maxi-Cosi Fame", r"maxi[\s\-]?cosi", r"\bfame\b", r"cabin"),
    ("Maxi-Cosi Oxford Cabin", r"maxi[\s\-]?cosi", r"\boxford\s?cabin", None),
    ("Maxi-Cosi Oxford Flex", r"maxi[\s\-]?cosi", r"\boxford\s?flex", None),
    ("Maxi-Cosi Oxford / Oxford+ (2027 Edition)", r"maxi[\s\-]?cosi", r"\boxford\b.*2027", None),
    ("Maxi-Cosi Oxford / Oxford+ (2025 Edition)", r"maxi[\s\-]?cosi", r"\boxford\b.*2025", None),
    ("Maxi-Cosi Lara Select", r"maxi[\s\-]?cosi", r"\blara\s?select", None),
    ("Maxi-Cosi Lara2", r"maxi[\s\-]?cosi", r"\blara\s?(2|²)", None),
    ("Maxi-Cosi Leona2", r"maxi[\s\-]?cosi", r"\bleona\s?(2|²)", None),
    ("Maxi-Cosi Soho", r"maxi[\s\-]?cosi", r"\bsoho\b", None),
    ("Maxi-Cosi Eva3", r"maxi[\s\-]?cosi", r"\beva\s?(3|³)", None),
    ("Maxi-Cosi Street / Street+", r"maxi[\s\-]?cosi", r"\bstreet\b", None),
    ("Maxi-Cosi Zelia Select / Zelia S Trio", r"maxi[\s\-]?cosi", r"\bzelia\s?(select|s\s?trio)", None),
    ("Maxi-Cosi Zelia3", r"maxi[\s\-]?cosi", r"\bzelia\s?(3|³)", None),
    ("Hauck Duett 2 / Duett 4", r"hauck", r"\bduett\s?[24]\b", None),
    ("Hauck Vision X / Saturn R / Apollo", r"hauck", r"vision\s?x|saturn\s?r|\bapollo\b", None),
    ("Hauck Atlantic Twin", r"hauck", r"atlantic\s?twin", None),
    ("Crescent Prestige 2", r"crescent", r"prestige\s?2\b", None),
    ("Bumprider Connect Mini", r"bump\s?rider", r"connect\s?mini", None),
    ("Easywalker Harvey / Jimmey", r"easy\s?walker", r"harvey|jimmey", None),
]
_VAGNAR = [(n, re.compile(m, re.I), re.compile(p, re.I), re.compile(x, re.I) if x else None) for n, m, p, x in VAGNAR]


def _marke(namn: str) -> tuple[str, str]:
    for m, regex in MARKEN.items():
        if namn.startswith(m) or (m == "Britax Römer" and namn.startswith("Britax")):
            return m, regex
    first = namn.split(" ")[0]
    return first, re.escape(first)


def _skydd_regler():
    regler = []
    namn = sorted({r["s"] for r in COMPAT if not re.match(r"^(Alla |Modeller från)", r["s"])}, key=len, reverse=True)
    for s in namn:
        marke, mregex = _marke(s)
        modell = re.sub(r"^(Britax( Römer)?|" + re.escape(marke) + r")\s*", "", s).strip()
        if not modell:
            continue
        # "Pebble Plus" ska inte träffa "Pebble Pro": modellen måste sluta vid ett ordslut.
        mod = r"\b" + r"[\s\-]?".join(re.escape(w) for w in modell.split()) + r"(?![\w+])(?!\s(?:[a-z]\d|\d+\b|[mqstxz]\b(?!-)))"
        mod = re.sub(r"(?<=[A-Za-z])(\d)", r"[\\s\\-]?\1", mod)  # "i-Size2" ska även träffa "i-Size 2"
        regler.append((s, re.compile(mregex, re.I), re.compile(mod, re.I)))
    return regler


_SKYDD = _skydd_regler()


def vagn(rubrik: str) -> str | None:
    for namn, marke, modell, undantag in _VAGNAR:
        if marke.search(rubrik) and modell.search(rubrik) and not (undantag and undantag.search(rubrik)):
            return namn
    return None


def skydd(rubrik: str) -> str | None:
    # En annons för bara basen är inte ett babyskydd.
    if re.search(r"\b(bas|base|isofixbas)\b", rubrik, re.I) and not re.search(r"babyskydd|bilbarnstol|barnstol|\+|\bmed\b|\boch\b|inkl|\b&\b", rubrik, re.I):
        return None
    if re.search(r"be[\s\-]?safe.*go\s?beyond\s?(2\b|²)", rubrik, re.I):
        return "BeSafe Go Beyond²"
    for namn, marke, modell in _SKYDD:
        if marke.search(rubrik) and modell.search(rubrik):
            return namn
    return None


def adapter_for_marke(rubrik: str) -> str | None:
    """För en adapter: vilket babyskyddsmärke den är gjord för, om rubriken säger det."""
    for m, regex in [("Maxi-Cosi", MARKEN["Maxi-Cosi"]), ("Cybex", r"cybex"), ("BeSafe", MARKEN["BeSafe"]),
                     ("Nuna", r"nuna"), ("Britax Römer", MARKEN["Britax Römer"])]:
        if re.search(r"(för|for|till|to)\s+(\w+\s+)?" + regex, rubrik, re.I) or re.search(regex + r".{0,12}adapt", rubrik, re.I):
            return m
    return None


def _stol_regler():
    """Bilbarnstolar från tillverkarnas billistor (data/bilar_alla.json, typ bilbarnstol)."""
    fil = ROOT / "data" / "bilar_alla.json"
    if not fil.exists():
        return []
    import sys
    sys.path.insert(0, str(ROOT / "scripts"))
    from bilformat import packa_upp
    d = json.loads(fil.read_text(encoding="utf-8"))
    baser = packa_upp(d).get("baser", {}) if any("rader" in v for v in d.get("baser", {}).values()) else d.get("baser", {})
    regler = []
    for s in sorted((k for k, v in baser.items() if v.get("typ") == "bilbarnstol"), key=len, reverse=True):
        kort = re.split(r" \+ | med | och ", s)[0].strip()
        marke, mregex = _marke(kort)
        modell = re.sub(r"^(Britax( Römer)?|" + re.escape(marke) + r")\s*", "", kort).strip()
        if len(modell) < 2:
            continue
        mod = r"\b" + r"[\s\-]?".join(re.escape(w) for w in modell.split()) + r"(?![\w+])"
        regler.append((s, re.compile(mregex, re.I), re.compile(mod, re.I)))
    return regler


_STOLAR = _stol_regler()


def stol(rubrik: str) -> str | None:
    """Bilbarnstol i rubriken, om den finns i någon tillverkares billista."""
    for namn, marke, modell in _STOLAR:
        if marke.search(rubrik) and modell.search(rubrik):
            return namn
    return None


if __name__ == "__main__":
    for t in ["Bugaboo Fox adapter för Maxi-Cosi", "Maxi Cosi Pebble Plus babyskydd okrockad",
              "Cybex Cloud Z i-Size Babyskydd med Bilstolsbas", "Bugaboo Butterfly 2 adapter",
              "Babyzen YOYO2 adaptrar till babyskydd", "Maxi-Cosi Pebble Pro i-size"]:
        print(t, "->", vagn(t), "|", skydd(t), "|", adapter_for_marke(t))
