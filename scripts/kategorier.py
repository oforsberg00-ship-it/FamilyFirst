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
    ],
}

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
    for namn, regex, undantag in _UNDER.get(sektion, []):
        if regex.search(rubrik) and not (undantag and undantag.search(rubrik)):
            return sektion, namn
    return sektion, "Övrigt"


def kon(rubrik: str, sektion: str | None = None) -> None:
    """Används inte för barnutrustning. Finns kvar så att äldre skript inte går sönder."""
    return None
