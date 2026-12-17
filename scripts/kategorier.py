"""Passar dets egen kategorisering av barnutrustning: huvudkategori + underkategori
utifrån källans kategori och annonsens rubrik.

Ändra eller lägg till sökord här. Reglerna prövas uppifrån och ner, första träffen vinner.
"""
import re

# Huvudkategorier i den ordning de visas på sajten: (id, namn)
SEKTIONER = [
    ("adaptrar", "Adaptrar"),
    ("babyskydd", "Babyskydd & bilbarnstolar"),
    ("vagnar", "Barnvagnar"),
    ("tillbehor", "Vagnstillbehör"),
    ("ovrigt", "Övrigt"),
]

# Ord i Traderas kategorinamn -> vår huvudkategori (kollas på hela kategorisökvägen).
FRAN_TRADERA = [
    ("babyskydd", r"bilbarnstol|babyskydd|bilstol"),
    ("vagnar", r"barnvagn|sulky|syskonvagn"),
]

# Saker som inte är barnutrustning för vagn eller bil (hamnar under Övrigt).
OVRIGT = (r"fotoskrivare|skrivare|gung ?häst|åklapp|pulka|resväska|reseorganisator|metallskylt|skylt|"
          r"lärandepall|\bpall\b|paraply(?!vagn|sulky|sittvagn)(?!.*(upf|uv))|super mario|dockvagn|giraffer 3|"
          r"instruktionsbok")

# Tillbehör och delar som säljare ofta lägger i vagn- eller bilstolskategorin.
TILLBEHOR = (r"regnskydd|regnskoskydd|myggnät|myggskydd|insektsnät|åkpåse|äkpåse|vinterpåse|sovpåse|fotsack|"
             r"barnvagnspåse|sittdyna|sätesdyna|\bdyna\b|vagn ?dyna|barnvagnsdyna|kudde|huvudstöd|nackstöd|"
             r"mugghållare|kopphållare|cup ?holder|ståbräda|åkbräda|buggy ?board|saddle|solskydd|parasoll|"
             r"vagnsväska|vagnväska|skötväska|prampack|organizer|bygel|vagnbåge|vagnkrok|krok(ar)?\b|"
             r"barnvagnskrok|hållare|fäste(n)?\b|hänge|barnevognsophæng|\buro\b|kedja|leksak|diinglis|"
             r"rocker|gungare|vaggar|skakare|vibrator|påslakan|täcke|\bfilt\b|lakan|tomteluva|gardin|"
             r"barnvagn nät|fårskinn|lammskinn|\bskinn\b|\bfäll\b|vinterset|overall|storlek \d|"
             r"\bsele\b|rosensele|säkerhetssele|barnvagnssele|liner|insert|inlägg|layer|supporter|\bsling\b|"
             r"benstöd|benskydd|ryggstöd|bumperskydd|handtagsskydd|broms|\block\b|\bbord\b|bricka|tray|"
             r"extension set|summer kit|winter kit|carrycot|bassinet|sufflett|suflett|snöavskrapare|"
             r"\btillbehör\b|barnvagnstillbehör|resesäng|resesits|travel seat|comfort seat|sittskydd|"
             r"quiltad set|\bskydd\b|cushion|umbrella|paraply(?!vagn|sulky)|väska|footmuff|stroller bag|stroller cover|\bcover\b|receivers|vagnpåse|"
             r"händerna|handvärm|\bmuff\b|syskonsits|klädsel|fotskydd|förkläde|latmask|\bväska\b|sidoväska|"
             r"isofix guide|guides\b|förankringsband|spegel|sparkskydd|sparketrekk|styrskena|lekbord|"
             r"bilstolsskydd|bilstolmatta|\bmatta\b|öglor|"
             r"\b(till|för) (\w+ ){0,2}(barnvagn|vagn|sulky|bilbarnstol\w*|babyskydd\w*|bilstol\w*)\b|"
             r"\btill (bugaboo|emmaljunga|brio|baby ?jogger|cybex|stokke|thule|joolz|britax|uppababy|beemoo)")

# Rubriker som tydligt gäller en hel vagn eller ett helt babyskydd, även om de nämner tillbehör.
HELT = (r"barnvagn ?(med|och|\+|inkl|samt)|vagn med|komplett|paket|\bmed (liggdel|sittdel|tillbehör|alla)|"
        r"\binkl|full set|\+ ?\d+ free|hela paket|(ligg|sitt)(del)?\s*(och|&|\+)\s*(ligg|sitt)|"
        r"syskonvagn|duovagn|kombivagn|sittvagn,? tillbehör")

# Ord som visar att annonsen gäller själva vagnen. Står de före tillbehörsordet gäller annonsen vagnen.
VAGNORD = (r"barnvagn(?!s)(?! (nät|skydd|kudde|dyna)\b)|barnvagnspaket|barvagn|\bvagn\b(?! ?dyna)|duovagn|kombivagn|"
           r"syskonvagn|sittvagn|resevagn|sulky|stroller(?! (bag|cover|seat|cushion|liner))|buggy(?! ?(board|buddy))|"
           r"komplett|\bpaket|\binkl\w*|full set|\b(mono|duo)\b")

# Paket med både vagn och babyskydd räknas som vagn.
PAKET = r"(barnvagn|barvagn|kombivagn|duovagn|\bvagn\b).*(babyskydd|bilbarnstol)|(babyskydd|bilbarnstol).*\+.*vagn"

# Regler på rubriken, som går före källans kategori (säljare väljer ofta fel kategori).
GLOBALT = [
    ("adaptrar", r"adapter|adaptrar|adaptor"),
    ("babyskydd", r"babyskydd|bilbarnstol|bilstol|isofix|bältesstol|bälteskudde|\bbas\b|base\b|"
                  r"maxi.?cosi pebble|cloud [tzgq]|aton|izi go|baby.?safe|pipa\b|turtle|car seat"),
    ("vagnar", r"barnvagn|barvagn|duovagn|kombivagn|sittvagn|liggvagn|syskonvagn|tvillingvagn|sulky|"
               r"resevagn|joggingvagn|chassi|liggdel|sittdel|\bvagn\b|stroller|buggy"),
]

UNDER = {
    "adaptrar": [
        ("Babyskyddsadaptrar", r"babyskydd|maxi.?cosi|cybex|besafe|nuna|britax|car ?seat|bilstol", None),
        ("Liggdels- och sittdelsadaptrar", r"liggdel|sittdel|höjd|syskon", None),
    ],
    "babyskydd": [
        ("Baser", r"\bbas\b|base\b|isofix.?bas|familyfix", r"babyskydd med|\+ ?bas|och bas|inkl"),
        ("Babyskydd", r"babyskydd|pebble|cloud|aton|izi go|baby.?safe|pipa|turtle|0\+|i-?size 40", None),
        ("Bilbarnstolar", r"bilbarnstol|bakåtvänd|framåtvänd|bältesstol|bälteskudde|bilstol", None),
    ],
    "vagnar": [
        ("Syskon- och tvillingvagnar", r"syskon|tvilling|duo ?twin|double", None),
        ("Duovagnar och kombivagnar", r"duo|kombi|3.?i.?1|2.?i.?1|travel ?system|liggdel.*sittdel", None),
        ("Sittvagnar och sulkys", r"sittvagn|sulky|resevagn|buggy|kompakt|yoyo", None),
        ("Delar", r"chassi|liggdel|sittdel|hjul|sufflett", None),
    ],
    "tillbehor": [
        ("Åkpåsar", r"åkpåse|vinterpåse|fotsack", None),
        ("Regn- och myggskydd", r"regn|mygg|insekt|solskydd|parasoll", None),
        ("Väskor", r"väska|organizer", None),
        ("Delar och reservdelar", r"chassi|hjul|däck|fälg|ram|sufflett|liggdel|sittdel|tyg|klädsel|överdrag|handtag|sele|del", None),
    ],
}

# Annonser i vagn- och babyskyddskategorin som egentligen är delar eller tillbehör (hjul, tyg, sufflett …).
# De flyttas till Vagnstillbehör så att de inte märks som en hel vagn eller ett helt babyskydd.
DEL = re.compile(r"\bdelar\b|\bdel\b|\bhjul|bakhjul|framhjul|hjulsskydd|newborn pack|0\+ ?pack|däck|fälg|chassi|\bram\b|sufflett|solskydd|solsk|bricka|tray|\bsele|selar|"
                 r"remmar|clips|navkaps|handtag|grepp|fotstöd|liggdel|sittdel|tyg|stoff|vegg|överdrag|klädsel|"
                 r"regnskydd|myggnät|åkpåse|kapell|madrass|insats|textil|reservdel|spare|parts|cover|canopy|wheel|"
                 r"bumper|bygel|korg|varukorg|mugghållare|parasoll|vantar|vante|muff|fotsack|organiser|nackstöd|"
                 r"spänne|buckle|axelskydd|sittdyna|sitsdyna|mobil|hänge|åkpås|handvärm|tossor|flask", re.I)
HEL = re.compile(r"komplett (barn)?vagn|full set|\bmed (liggdel|sittdel|babylift|babyskydd|bas|adapter|tillbehör)|"
                 r"\binkl|paket|\bduo\b|kombi|syskonvagn|sittvagn|stroller\b(?! (tray|bricka|clips))|"
                 r"(ligg|sitt)(del)?-?\s*(och|&|\+|/)\s*(ligg|sitt)|duovagn|kombivagn|barnvagn (och|med|\+|inkl)|"
                 r"\b(mono|duo|twin)\b.*\(", re.I)
TILL_VAGN = re.compile(r"\bför (barn)?vagn|till (barn)?vagn|\bför babyskydd|till babyskydd", re.I)


def ar_del(rubrik: str) -> bool:
    """True om rubriken ser ut att gälla en del eller ett tillbehör, inte en hel vagn eller ett helt babyskydd."""
    if TILL_VAGN.search(rubrik):
        return True
    return bool(DEL.search(rubrik)) and not HEL.search(rubrik)


_C = lambda p: re.compile(p, re.I) if p else None
_FRAN_TRADERA = [(s, _C(p)) for s, p in FRAN_TRADERA]
_GLOBALT = [(s, _C(p)) for s, p in GLOBALT]
_OVRIGT, _TILLBEHOR, _HELT, _PAKET, _VAGNORD = _C(OVRIGT), _C(TILLBEHOR), _C(HELT), _C(PAKET), _C(VAGNORD)


def _tillbehor_forst(rubrik: str) -> bool:
    """True om ett tillbehörsord står före allt som tyder på en hel vagn."""
    t = _TILLBEHOR.search(rubrik)
    if not t:
        return False
    v = _VAGNORD.search(rubrik)
    return not v or t.start() < v.start()
_UNDER = {s: [(n, _C(p), _C(x)) for n, p, x in regler] for s, regler in UNDER.items()}


def huvudkategori(tradera_grupp: str, rubrik: str) -> str:
    inte_adapter = bool(re.search(
        r"bassinet|liggdel|carrycot|height|höjd|mugg|cup ?holder|parasoll|ståbräda|board|usb|laddar|charger|ström|lampa|varukorg|säng|pram adapt", rubrik, re.I)
        or re.search(r"\b(med|inkl\.?|och)\b[^,]{0,45}adapt|\+[^,]{0,25}adapt", rubrik, re.I))
    if re.search(r"adapter|adaptrar|adaptor", rubrik, re.I) and not inte_adapter:
        return "adaptrar"
    o = _OVRIGT.search(rubrik)
    v = _VAGNORD.search(rubrik)
    if o and (not v or o.start() < v.start()):
        return "ovrigt"
    if _tillbehor_forst(rubrik):
        return "tillbehor"
    if _PAKET.search(rubrik):
        return "vagnar"
    for sektion, regex in _GLOBALT:
        if sektion == "adaptrar" and inte_adapter:
            continue
        if regex.search(rubrik):
            return sektion
    for sektion, regex in _FRAN_TRADERA:
        if sektion == "adaptrar" and inte_adapter:
            continue
        if regex.search(tradera_grupp or ""):
            return sektion
    return "ovrigt"


def kategorisera(tradera_grupp: str, rubrik: str) -> tuple[str, str]:
    sektion = huvudkategori(tradera_grupp, rubrik)
    if sektion == "vagnar" and ar_del(rubrik):
        sektion = "tillbehor"
    if sektion == "babyskydd" and ar_del(rubrik) and not re.search(r"\bbas\b|base\b|isofix", rubrik, re.I):
        sektion = "tillbehor"
    for namn, regex, undantag in _UNDER.get(sektion, []):
        if regex.search(rubrik) and not (undantag and undantag.search(rubrik)):
            return sektion, namn
    return sektion, "Övrigt"


def kon(rubrik: str, sektion: str | None = None) -> None:
    """Används inte för barnutrustning. Finns kvar så att äldre skript inte går sönder."""
    return None
