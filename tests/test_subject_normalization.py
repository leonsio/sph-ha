"""Regression tests for shared SPH subject/course normalization."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest

MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "sph"
    / "api"
    / "subjects.py"
)
SPEC = spec_from_file_location("sph_subjects", MODULE_PATH)
assert SPEC and SPEC.loader
MODULE = module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
subject_from_course = MODULE.subject_from_course
subject_name = MODULE.subject_name


class SubjectNormalizationTest(unittest.TestCase):
    def test_subject_abbreviations(self):
        self.assertEqual(subject_name("D"), "Deutsch")
        self.assertEqual(subject_name("M"), "Mathematik")
        self.assertEqual(subject_name("BIO"), "Biologie")
        self.assertEqual(subject_name("L2"), "Latein 2")

    def test_course_names_drop_class_tokens(self):
        self.assertEqual(subject_from_course("D 05cG"), "Deutsch")
        self.assertEqual(subject_from_course("Deutsch 7n"), "Deutsch")
        self.assertEqual(subject_from_course("Biologie 05cg"), "Biologie")
        self.assertEqual(subject_from_course("M 05cG"), "Mathematik")
        self.assertEqual(subject_from_course("Ethik 5"), "Ethik")
        self.assertEqual(subject_from_course("7c, 7n Ethik"), "Ethik")

    def test_course_names_drop_technical_identifiers(self):
        self.assertEqual(subject_from_course("Englisch (E2vd)"), "Englisch")
        self.assertEqual(subject_from_course("Englisch 7n (E2vd)"), "Englisch")
        self.assertEqual(subject_from_course("E (E2vd)"), "Englisch")

    def test_descriptive_parentheses_are_preserved(self):
        self.assertEqual(
            subject_from_course("Religion (evangelisch) 7n"),
            "Religion (evangelisch)",
        )

    def test_unknown_subject_is_preserved(self):
        self.assertEqual(
            subject_from_course("Darstellendes Spiel 9c"),
            "Darstellendes Spiel",
        )


class CourseTeacherAndGroupTokenTest(unittest.TestCase):
    def test_teacher_abbreviations_in_course_names(self):
        self.assertEqual(subject_from_course("F 08b ABCD", ["ABCD", "VERW"]), "Französisch")
        self.assertEqual(subject_from_course("Deutsch 08b ABCD_EFGH", ["ABCD", "EFGH"]), "Deutsch")
        self.assertEqual(subject_from_course("Musik Abcd 26/27", ["ABCD"]), "Musik")
        # Without the course's teachers the name is kept as before.
        self.assertEqual(subject_from_course("F 08b ABCD"), "F ABCD")

    def test_group_and_school_year_tokens(self):
        self.assertEqual(subject_from_course("L 06/1"), "Latein")
        self.assertEqual(subject_from_course("MU 06/1 (061Chor01-GYM)"), "Musik")
        self.assertEqual(subject_from_course("Ethik 6 (06a, 06b)"), "Ethik")

    def test_subject_families(self):
        family = MODULE.subject_family
        self.assertEqual(family("Deu"), "deutsch")
        self.assertEqual(family("PhysÜ"), "physik")
        self.assertEqual(family("L2"), "latein")
        self.assertEqual(family("CHR6"), "musik")
        self.assertEqual(family("Kl 7-10"), "klassenlehrer")
        self.assertEqual(family("ABCD 6b KLS Sj 26/27", ignore={"ABCD"}), "klassenlehrer")
        self.assertIsNone(family("AG PC"))


if __name__ == "__main__":
    unittest.main()
