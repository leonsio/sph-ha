"""Tests for deriving the personal timetable from Mein-Unterricht courses."""

from __future__ import annotations

from importlib import import_module
from pathlib import Path
from types import ModuleType
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
for _name, _path in (
    ("custom_components", ROOT / "custom_components"),
    ("custom_components.sph", ROOT / "custom_components" / "sph"),
    ("custom_components.sph.api", ROOT / "custom_components" / "sph" / "api"),
):
    _package = ModuleType(_name)
    _package.__path__ = [str(_path)]
    sys.modules.setdefault(_name, _package)

courses = import_module("custom_components.sph.api.courses")


def _course(name, *codes):
    return {"kurs": name, "lehrer": [{"kuerzel": code} for code in codes]}


def _lesson(subject, teacher):
    return {"subject": subject, "teacher": teacher}


COURSES = [
    _course("Deutsch 07x DEUA_DEUB", "DEUA", "DEUB"),
    _course("F 07x FRAN", "FRAN"),
    _course("Ethik 7 (07x, 07y)", "ETHI"),
    _course("Chemie 07x", "CHEM"),
    _course("Musik Streichorch Abcd 26/27", "ORCH"),
    _course("z Klassenlehrer- bzw. Tutorenstunde 07x", "KLAS"),
    _course("KLAS Englisch 07x Sj 26/27", "KLAS"),
]

PLAN = [
    [
        _lesson("Deu", "DEUA"),
        _lesson("Deu", "DEUB"),
        _lesson("CHR7", "DEUB"),  # same teacher, different subject: not attended
        _lesson("Kl 7-10", "KLAS"),
        _lesson("Engl", "KLAS"),
    ],
    [
        _lesson("Franz", "FRAN"),
        _lesson("L2", "LATN"),  # parallel second language
        _lesson("Ethik", "ETHI"),
        _lesson("gkReli", "RELI"),
        _lesson("ChemieÜ", "CHEM"),
        _lesson("S-OC", "ORCH"),
        _lesson("B-OC", "BLAS"),
    ],
]


class CourseDerivationTest(unittest.TestCase):
    def test_keeps_only_own_courses(self):
        own = courses.derive_own_plan(PLAN, COURSES)
        kept = [[(l["subject"], l["teacher"]) for l in day] for day in own]
        self.assertEqual(
            kept,
            [
                [("Deu", "DEUA"), ("Deu", "DEUB"), ("Kl 7-10", "KLAS"), ("Engl", "KLAS")],
                [("Franz", "FRAN"), ("Ethik", "ETHI"), ("ChemieÜ", "CHEM"), ("S-OC", "ORCH")],
            ],
        )

    def test_no_courses_means_no_personal_plan(self):
        self.assertEqual(courses.derive_own_plan(PLAN, []), [])

    def test_subject_family(self):
        self.assertEqual(courses.subject_family("L 06/1"), "latein")
        self.assertEqual(courses.subject_family("MU 06/1 (061Chor01-GYM)"), "musik")
        self.assertEqual(courses.subject_family("KOEN 6b KLS Sj 26/27", ignore={"KOEN"}), "klassenlehrer")
        self.assertIsNone(courses.subject_family("AG PC"))


if __name__ == "__main__":
    unittest.main()
