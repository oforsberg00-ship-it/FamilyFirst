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

# Regler på rubriken, som går före källans kategori (säljare väljer ofta fel kategori).
GLOBALT = [
    ("adaptrar", r"adapter|adaptrar|adaptor"),
    ("tillbehor", r"regnskydd|myggnät|åkpåse|sittdyna|mugghållare|ståbräda|solskydd|parasoll|"
                  r"vagnsväska|skötväska|insektsnät|vinterpåse|fotsack|bygel|vagnkrok|organizer"),
    ("babyskydd", r"babyskydd|bilbarnstol|bilstol|isofix|bältesstol|bälteskudde|\bbas\b|base\b|"
                  r"maxi.?cosi pebble|cloud [tzgq]|aton|izi go|baby.?safe|pipa\b|turtle"),
    ("vagnar", r"barnvagn|duovagn|kombivagn|sittvagn|liggvagn|syskonvagn|tvillingvagn|sulky|"
               r"resevagn|joggingvagn|chassi|liggdel|sittdel|\bvagn\b"),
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
DEL = re.compile(r"\bdelar\b|\bdel\b|hjul|däck|fälg|chassi|\bram\b|sufflett|solskydd|solsk|bricka|tray|\bsele|selar|"
                 r"remmar|clips|navkaps|handtag|grepp|fotstöd|liggdel|sittdel|tyg|stoff|vegg|överdrag|klädsel|"
                 r"regnskydd|myggnät|åkpåse|kapell|madrass|insats|textil|reservdel|spare|parts|cover|canopy|wheel|"
                 r"bumper|bygel|korg|varukorg|mugghållare|parasoll|vantar|vante|muff|fotsack|organiser|nackstöd|"
                 r"spänne|buckle|axelskydd|sittdyna|sitsdyna|mobil|hänge|åkpås|handvärm|tossor|flask", re.I)
HEL = re.compile(r"komplett (barn)?vagn|full set|\bmed (liggdel|sittdel|babylift|babyskydd|bas|adapter|tillbehör)|"
                 r"\binkl|paket|\bduo\b|kombi|syskonvagn|sittvagn|stroller\b(?! (tray|bricka|clips))|"
                 r"(ligg|sitt)(del)?\s*(och|&|\+|/)\s*(ligg|sitt)|duovagn|kombivagn|barnvagn (och|med|\+|inkl)|"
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
_UNDER = {s: [(n, _C(p), _C(x)) for n, p, x in regler] for s, regler in UNDER.items()}


def huvudkategori(tradera_grupp: str, rubrik: str) -> str:
    for sektion, regex in _GLOBALT:
        if regex.search(rubrik):
            return sektion
    for sektion, regex in _FRAN_TRADERA:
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
