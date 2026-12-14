"""Shared subject and course-name handling for SPH modules."""

from __future__ import annotations

import re

SUBJECT_NAMES = {
    "M": "Mathematik",
    "D": "Deutsch",
    "E": "Englisch",
    "F": "Französisch",
    "L": "Latein",
    "G": "Geschichte",
    "GE": "Geschichte",
    "EK": "Erdkunde",
    "POW": "Politik und Wirtschaft",
    "PW": "Politik und Wirtschaft",
    "PH": "Physik",
    "CH": "Chemie",
    "BIO": "Biologie",
    "SP": "Sport",
    "MU": "Musik",
    "ETH": "Ethik",
    "RKA": "Religion katholisch",
    "REV": "Religion evangelisch",
    "RELI": "Religion",
    "INF": "Informatik",
    "KU": "Kunst",
    "LRS": "Lese-Rechtschreib-Schwäche",
}

# Class designations as they appear inside course names: 05cG, 7n, 9c, 5, 10b,
# group or school-year designations such as 06/1 or 26/27.
CLASS_TOKEN = re.compile(r"^\d{1,2}(?:[A-Za-zÄÖÜäöü]{0,3}|/\d{1,2})$")
# Technical course identifiers are commonly appended as a separate token, e.g.
# (E2vd). Requiring a digit avoids dropping ordinary descriptive parentheses.
COURSE_ID_TOKEN = re.compile(r"^\((?=[^()]*\d)[A-Za-zÄÖÜäöü0-9._/-]+\)$")


def subject_name(subject):
    """Return the written-out subject for an abbreviation."""
    if not subject:
        return subject
    value = str(subject).strip()
    match = re.match(r"^([A-Za-zÄÖÜäöü]+)(\d+)(.*)$", value)
    if match:
        code, number, suffix = match.groups()
        base = SUBJECT_NAMES.get(code.upper())
        if base:
            return f"{base} {number}{suffix}"
    return SUBJECT_NAMES.get(value.upper(), value)


def subject_from_course(course: str, ignore=()) -> str:
    """Reduce a course name to a normalized subject name.

    Course names mix subject, class and technical identifiers in different
    orders and spellings, e.g. ``Biologie 05cg``, ``D 05cG``, ``Ethik 5``,
    ``7c, 7n Ethik`` or ``Englisch (E2vd)``. Class tokens and technical course
    identifiers are removed and subject abbreviations are expanded so that
    courses such as ``D 05cG`` and ``Deutsch 7n`` are grouped under the same
    subject.

    ``ignore`` takes the abbreviations of the course's teachers, which some
    schools add to course names (``F 08b ABCD``, ``Deutsch 08b ABCD_EFGH``).
    """
    value = str(course or "").strip()
    if not value:
        return ""

    ignored = {str(item).strip().casefold() for item in ignore if str(item).strip()}

    def is_teacher_token(token: str) -> bool:
        parts = [part for part in token.casefold().split("_") if part]
        return bool(ignored) and bool(parts) and all(part in ignored for part in parts)

    tokens = [token.strip(",") for token in value.split()]
    kept = [
        token
        for token in tokens
        if token
        and not COURSE_ID_TOKEN.match(token)
        and not CLASS_TOKEN.match(token.strip(",()"))
        and not is_teacher_token(token)
    ]
    if not kept:
        return value

    return subject_name(" ".join(kept))


# Subject families used to match timetable codes (``Deu``, ``L2``, ``PhysÜ``,
# ``CHR6``) against course names (``Deutsch 07x``, ``L 06/1``). Tokens are
# compared lower-case after stripping trailing digits and a trailing "ü".
SUBJECT_FAMILIES: dict[str, tuple[str, ...]] = {
    "deutsch": ("d", "deu", "deutsch"),
    "englisch": ("e", "en", "engl", "englisch"),
    "franzoesisch": ("f", "fr", "frz", "franz", "französisch"),
    "latein": ("l", "la", "lat", "latein"),
    "spanisch": ("s", "spa", "span", "spanisch"),
    "mathematik": ("m", "ma", "math", "mathe", "mathematik"),
    "physik": ("ph", "phy", "phys", "physik"),
    "chemie": ("ch", "chem", "chemie"),
    "biologie": ("bi", "bio", "biologie"),
    "informatik": ("inf", "info", "informatik"),
    "geschichte": ("g", "ge", "gesch", "geschichte"),
    "geographie": ("ek", "erdk", "erdkunde", "geo", "geographie"),
    "powi": ("pw", "pow", "powi", "politik"),
    "ethik": ("eth", "ethik"),
    "religion": ("rel", "reli", "evreli", "kreli", "gkreli", "rev", "rka", "religion"),
    "musik": (
        "mu", "mus", "musik", "chr", "chor", "orch", "orchester", "streichorch",
        "s-oc", "b-oc",
    ),
    "kunst": ("ku", "kunst"),
    "sport": ("sp", "sport"),
    "klassenlehrer": ("kl", "kls", "klassenlehrer", "klassenleiter", "tutorenstunde"),
    "lrs": ("lrs",),
    "daz": ("daz",),
    "lernzeit": ("lrnz", "lernzeit"),
}

_TOKEN_TO_FAMILY = {
    token: family for family, tokens in SUBJECT_FAMILIES.items() for token in tokens
}
_FAMILY_SPLIT = re.compile(r"[\s,;]+")
_FAMILY_TRAILING = re.compile(r"[\d.\-/]+$|ü$")


def _family_token(token: str) -> str:
    value = token.strip().strip("()[]-_:").casefold()
    previous = None
    while value and value != previous:
        previous = value
        value = _FAMILY_TRAILING.sub("", value)
    return value


def subject_family(text, ignore=()) -> str | None:
    """Return the subject family of a timetable code or course name.

    The first token that maps to a known family wins. Teacher abbreviations
    contained in course names (``ABCD Englisch 06b``) can be passed via
    ``ignore``.
    """
    if not text:
        return None
    ignored = {str(item).casefold() for item in ignore}
    raw = str(text).strip()
    whole = _family_token(raw.replace(" ", ""))
    if whole in _TOKEN_TO_FAMILY:
        return _TOKEN_TO_FAMILY[whole]
    for token in _FAMILY_SPLIT.split(raw):
        if not token or token.casefold() in ignored:
            continue
        family = _TOKEN_TO_FAMILY.get(_family_token(token))
        if family:
            return family
    return None
