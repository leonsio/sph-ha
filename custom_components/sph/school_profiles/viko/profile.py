"""Viktoriaschule Darmstadt school profile."""

from __future__ import annotations

import re
from typing import Any

from ..base import SchoolProfile

# Course names carry a school-year marker, e.g. "ABCD Englisch 06b Sj 26/27".
_SCHOOL_YEAR_MARKER = re.compile(r"\bSj\b", re.IGNORECASE)
# Class tests and short tests are published in the school calendar without a
# calendar type, titled "<Kurs> Arbeit" or "<Kurs> Lernkontrolle".
_CLASS_TEST = re.compile(r"\s(?:Arbeit|Lernkontrolle)$")
CLASS_TEST_TYPE = "Arbeiten"


class VikoProfile(SchoolProfile):
    """School-specific data and behaviour required by the Viktoriaschule."""

    id = "viko"
    name = "Viktoriaschule Darmstadt"
    description = "Schulprofil für die Viktoriaschule Darmstadt."
    frontend_module = "lovelace.js"

    # Teacher directory maintained in Home Assistant (see docs/schools/viko).
    teacher_entity = "sensor.viko_kollegium"
    teacher_attribute = "lehrer"
    description_teacher_labels = ("lehrer", "lehrkraft", "verantwortlich")

    # Abbreviations of the school's timetable and course names.
    subject_names = {
        "Deu": "Deutsch",
        "Engl": "Englisch",
        "Franz": "Französisch",
        "L2": "Latein",
        "Latein 2": "Latein",
        "Math": "Mathematik",
        "Phys": "Physik",
        "PhysÜ": "Physik-Übung",
        "Chem": "Chemie",
        "ChemieÜ": "Chemie-Übung",
        "Gesch": "Geschichte",
        "Geo": "Geographie",
        "Bio": "Biologie",
        "Ku": "Kunst",
        "PoWi": "Politik und Wirtschaft",
        "evReli": "Evangelische Religion",
        "kReli": "Katholische Religion",
        "Kl 7-10": "Klassenlehrerstunde",
        "KL 6": "Klassenlehrerstunde",
        "KLS": "Klassenlehrerstunde",
        "z Klassenlehrer- bzw. Tutorenstunde": "Klassenlehrerstunde",
        "S-OC": "Orchester",
        "Musik Streichorch": "Orchester",
        "CHR6": "Chor",
        "CHR7": "Chor",
        "Daz": "DaZ",
    }

    def resolve_subject(self, value: Any) -> Any:
        """Drop the school-year marker and expand the school's abbreviations."""
        if not isinstance(value, str) or not value.strip():
            return value
        cleaned = " ".join(_SCHOOL_YEAR_MARKER.sub(" ", value).split())
        return super().resolve_subject(cleaned or value)

    def transform_calendar_item(self, item: dict, hass=None) -> dict:
        """Give untyped class tests the calendar type the cards highlight."""
        result = super().transform_calendar_item(item, hass)
        if not str(result.get("art") or "").strip() and _CLASS_TEST.search(
            str(result.get("summary") or "").strip()
        ):
            result["art"] = CLASS_TEST_TYPE
        return result


PROFILE = VikoProfile()
