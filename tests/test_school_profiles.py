"""Regression tests for the dynamic server-side School Profile API."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import ModuleType, SimpleNamespace
import asyncio
import sys
import unittest
from unittest.mock import patch, Mock

ROOT = Path(__file__).resolve().parents[1]
SPH_DIR = ROOT / "custom_components" / "sph"
PROFILE_DIR = SPH_DIR / "school_profiles"

# The lightweight Python CI intentionally does not install Home Assistant.
# Create only the parent package shells so school_profiles can be imported
# without executing custom_components.sph.__init__.
for name, path in (
    ("custom_components", ROOT / "custom_components"),
    ("custom_components.sph", SPH_DIR),
):
    package = ModuleType(name)
    package.__path__ = [str(path)]
    sys.modules.setdefault(name, package)


def _load_package(name: str, path: Path, search_path: Path):
    spec = spec_from_file_location(
        name,
        path,
        submodule_search_locations=[str(search_path)],
    )
    assert spec and spec.loader
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


REGISTRY = _load_package(
    "custom_components.sph.school_profiles",
    PROFILE_DIR / "__init__.py",
    PROFILE_DIR,
)
SchoolProfile = REGISTRY.SchoolProfile
KFGProfile = type(REGISTRY.available_school_profiles()["kfg"])
VikoProfile = type(REGISTRY.available_school_profiles()["viko"])


class _State:
    def __init__(self, attributes):
        self.attributes = attributes


class _States(dict):
    def get(self, entity_id, default=None):
        return super().get(entity_id, default)


class _Hass:
    def __init__(self, states=None):
        self.states = _States(states or {})
        self.data = {}

    async def async_add_executor_job(self, func):
        return await asyncio.to_thread(func)


class SchoolProfileDiscoveryTest(unittest.TestCase):
    def test_profile_package_is_discovered_without_central_school_import(self):
        profiles = REGISTRY.available_school_profiles()
        self.assertIn("none", profiles)
        self.assertIn("kfg", profiles)
        self.assertNotIn("KFGProfile", (PROFILE_DIR / "__init__.py").read_text())
        self.assertTrue((PROFILE_DIR / "kfg" / "profile.py").is_file())
        self.assertTrue((PROFILE_DIR / "kfg" / "frontend" / "lovelace.js").is_file())

    def test_profile_supplies_configuration_and_frontend_metadata(self):
        profile = REGISTRY.available_school_profiles()["kfg"]
        metadata = profile.metadata()
        self.assertEqual(metadata["id"], "kfg")
        self.assertEqual(metadata["name"], "Kaiserin-Friedrich-Gymnasium Bad Homburg")
        self.assertTrue(metadata["description"])
        self.assertEqual(metadata["frontend_module"], "lovelace.js")
        self.assertEqual(
            profile.config_option(),
            {"value": "kfg", "label": "Kaiserin-Friedrich-Gymnasium Bad Homburg"},
        )
        self.assertIn(profile.config_option(), REGISTRY.school_profile_options())

    def test_frontend_paths_are_derived_from_discovered_profile_packages(self):
        paths = dict(REGISTRY.school_profile_frontend_paths())
        self.assertEqual(paths["kfg"], PROFILE_DIR / "kfg" / "frontend")

    def test_get_school_profile_uses_discovered_registry(self):
        entry = SimpleNamespace(data={"school_profile": "kfg"})
        self.assertIsInstance(REGISTRY.get_school_profile(entry), KFGProfile)
        unknown = SimpleNamespace(data={"school_profile": "does-not-exist"})
        self.assertEqual(REGISTRY.get_school_profile(unknown).id, "none")


class SchoolProfileTransformTest(unittest.TestCase):
    def test_base_profile_has_no_school_specific_state_dependency(self):
        profile = SchoolProfile()
        self.assertEqual(profile.state_entities, ())
        self.assertEqual(profile.resolve_teacher("FRA", _Hass()), "FRA")

    def test_kfg_teacher_directory_is_profile_local(self):
        profile = KFGProfile()
        hass = _Hass(
            {
                "sensor.kfg_kollegium": _State(
                    {"lehrer": {"FRA": "Frau Beispiel", "bär": "Herr Beispiel"}}
                )
            }
        )

        self.assertEqual(profile.state_entities, ("sensor.kfg_kollegium",))
        self.assertEqual(profile.resolve_teacher("fra", hass), "Frau Beispiel")
        self.assertEqual(profile.resolve_teacher("BÄR", hass), "Herr Beispiel")
        self.assertEqual(profile.resolve_teacher("UNBEKANNT", hass), "UNBEKANNT")

    def test_co_taught_teachers_are_resolved_one_by_one(self):
        profile = KFGProfile()
        hass = _Hass(
            {"sensor.kfg_kollegium": _State({"lehrer": {"FRA": "Frau Beispiel", "BÄR": "Herr Beispiel"}})}
        )
        self.assertEqual(profile.resolve_teachers("FRA, BÄR", hass), "Frau Beispiel, Herr Beispiel")
        result = profile.transform_data({"teacher": "FRA, UNBEKANNT"}, hass)
        self.assertEqual(result["teacher"], "Frau Beispiel, UNBEKANNT")

    def test_kfg_epoch_subject_names_are_cleaned_and_expanded(self):
        profile = KFGProfile()

        self.assertEqual(profile.resolve_subject("Mu (epo1)"), "Musik")
        self.assertEqual(profile.resolve_subject("Ku (epo2)"), "Kunst")
        self.assertEqual(profile.resolve_subject("mu (EPO2)"), "Musik")
        self.assertEqual(
            profile.resolve_subject("Darstellendes Spiel (epo1)"),
            "Darstellendes Spiel",
        )
        self.assertEqual(profile.resolve_subject("Mu"), "Mu")

        display = {
            "subject": "Ku (epo2)",
            "teacher": "",
            "room": "123",
            "label": "",
            "cancelled": False,
            "original_subject": "",
        }
        result = profile.transform_timetable_display(display, _Hass())
        self.assertEqual(result["subject"], "Kunst")

    def test_timetable_profile_transforms_personal_and_complete_output_but_not_grundplan(self):
        profile = KFGProfile()
        hass = _Hass(
            {
                "sensor.kfg_kollegium": _State(
                    {
                        "lehrer": {
                            "FRA": "Frau Beispiel",
                            "BÄR": "Herr Beispiel",
                            "SPI": "Herr Spiegel",
                        }
                    }
                )
            }
        )
        grundplan = [[{"subject": "R", "fach": "Religion", "teacher": "BÄR"}]]
        payload = {
            "kind": "Maxim",
            "kind_kürzel": "Mk",
            "eigener_grundplan": grundplan,
            "eigener_plan": [
                [{"subject": "D", "fach": "Deutsch", "teacher": "FRA"}]
            ],
            "tage": [
                [{"subject": "M", "fach": "Mathematik", "teacher": "SPI"}]
            ],
        }

        result = profile.transform_timetable_payload(payload, hass)

        self.assertEqual(result["school_profile"], "kfg")
        self.assertEqual(result["eigener_plan"][0][0]["teacher"], "Frau Beispiel")
        self.assertEqual(result["eigener_plan"][0][0]["fach"], "Deutsch")
        self.assertEqual(result["tage"][0][0]["teacher"], "Herr Spiegel")
        self.assertEqual(result["tage"][0][0]["fach"], "Mathematik")
        self.assertEqual(result["eigener_grundplan"], grundplan)
        self.assertEqual(result["eigener_grundplan"][0][0]["teacher"], "BÄR")
        self.assertEqual(payload["eigener_plan"][0][0]["teacher"], "FRA")
        self.assertEqual(payload["tage"][0][0]["teacher"], "SPI")

    def test_kfg_substitution_labels_are_added_without_losing_raw_code(self):
        profile = KFGProfile()
        payload = {
            "tage": [
                {
                    "datum": "2026-09-18",
                    "eintraege": [
                        {"art": "Vertr", "fach": "D", "vertreter": "FRA"},
                        {"art": "Entf", "fach": "M", "lehrer": "BÄR"},
                    ],
                }
            ]
        }

        result = profile.transform_substitution_payload(payload, _Hass())
        entries = result["tage"][0]["eintraege"]

        self.assertEqual(result["school_profile"], "kfg")
        self.assertEqual(entries[0]["art"], "Vertr")
        self.assertEqual(entries[0]["art_lang"], "Vertretung")
        self.assertEqual(entries[1]["art"], "Entf")
        self.assertEqual(entries[1]["art_lang"], "Entfall")

    def test_profile_can_customize_subject_names_without_changing_structure(self):
        class ExampleProfile(SchoolProfile):
            id = "example"
            subject_names = {"Religion ev.": "Evangelische Religion"}

        profile = ExampleProfile()
        payload = {
            "aufgaben": [
                {
                    "fach": "Religion ev.",
                    "kurs": "Religion ev. 7n",
                    "lehrer": "ABC",
                }
            ]
        }

        result = profile.transform_meinunterricht_payload(payload, _Hass())

        self.assertEqual(result["school_profile"], "example")
        self.assertEqual(result["aufgaben"][0]["fach"], "Evangelische Religion")
        self.assertEqual(result["aufgaben"][0]["kurs"], "Religion ev. 7n")
        self.assertEqual(result["aufgaben"][0]["lehrer"], "ABC")

    def test_date_aware_timetable_display_uses_profile_mapping(self):
        profile = KFGProfile()
        hass = _Hass(
            {
                "sensor.kfg_kollegium": _State(
                    {"lehrer": {"FRA": "Frau Beispiel"}}
                )
            }
        )
        display = {
            "subject": "Deutsch",
            "teacher": "FRA",
            "room": "123",
            "label": "Vertr",
            "cancelled": False,
            "original_subject": "",
        }

        result = profile.transform_timetable_display(
            display,
            hass,
            substitution={"art": "Vertr"},
        )

        self.assertEqual(result["teacher"], "Frau Beispiel")
        self.assertEqual(result["label"], "Vertretung")


class VikoProfileTest(unittest.TestCase):
    def test_profile_is_discovered_with_frontend(self):
        profiles = REGISTRY.available_school_profiles()
        self.assertIn("viko", profiles)
        self.assertEqual(
            profiles["viko"].config_option(),
            {"value": "viko", "label": "Viktoriaschule Darmstadt"},
        )
        self.assertTrue((PROFILE_DIR / "viko" / "frontend" / "lovelace.js").is_file())
        paths = dict(REGISTRY.school_profile_frontend_paths())
        self.assertEqual(paths["viko"], PROFILE_DIR / "viko" / "frontend")

    def test_teacher_directory_is_profile_local(self):
        profile = VikoProfile()
        hass = _Hass(
            {"sensor.viko_kollegium": _State({"lehrer": {"ABCD": "Anna Beispiel", "JuHu": "Jule Huhn"}})}
        )
        self.assertEqual(profile.state_entities, ("sensor.viko_kollegium",))
        self.assertEqual(profile.resolve_teacher("abcd", hass), "Anna Beispiel")
        self.assertEqual(profile.resolve_teacher("JUHU", hass), "Jule Huhn")
        self.assertEqual(profile.resolve_teacher("UNBK", hass), "UNBK")
        self.assertEqual(profile.resolve_teacher("ABCD", _Hass()), "ABCD")

    def test_subject_abbreviations_and_school_year_marker(self):
        profile = VikoProfile()
        self.assertEqual(profile.resolve_subject("Deu"), "Deutsch")
        self.assertEqual(profile.resolve_subject("PhysÜ"), "Physik-Übung")
        self.assertEqual(profile.resolve_subject("Kl 7-10"), "Klassenlehrerstunde")
        self.assertEqual(profile.resolve_subject("Englisch Sj"), "Englisch")
        self.assertEqual(profile.resolve_subject("KLS Sj"), "Klassenlehrerstunde")
        self.assertEqual(profile.resolve_subject("AG PC"), "AG PC")

    def test_substitution_keeps_raw_values_and_resolves_teachers(self):
        profile = VikoProfile()
        hass = _Hass({"sensor.viko_kollegium": _State({"lehrer": {"ABCD": "Anna Beispiel"}})})
        payload = {"tage": [{"eintraege": [{"lehrer": "ABCD", "fach": "Phys", "art": "Entfall"}]}]}
        result = profile.transform_substitution_payload(payload, hass)
        entry = result["tage"][0]["eintraege"][0]
        self.assertEqual(entry["lehrer"], "Anna Beispiel")
        self.assertEqual(entry["fach"], "Physik")
        self.assertEqual(entry["art"], "Entfall")
        self.assertEqual(result["school_profile"], "viko")

    def test_co_taught_teachers_are_resolved_one_by_one(self):
        profile = VikoProfile()
        hass = _Hass({"sensor.viko_kollegium": _State({"lehrer": {"ABCD": "Anna Beispiel", "EFGH": "Erik Muster"}})})
        self.assertEqual(profile.resolve_teachers("ABCD, EFGH", hass), "Anna Beispiel, Erik Muster")
        result = profile.transform_data({"teacher": "ABCD, UNBK"}, hass)
        self.assertEqual(result["teacher"], "Anna Beispiel, UNBK")

    def test_untyped_class_tests_get_calendar_type(self):
        profile = VikoProfile()
        test = profile.transform_calendar_item({"art": "", "summary": "Mathematik 07x Arbeit"})
        short = profile.transform_calendar_item({"art": "", "summary": "Chemie 07x Lernkontrolle"})
        other = profile.transform_calendar_item({"art": "", "summary": "Arbeitskreis Schulgarten"})
        typed = profile.transform_calendar_item({"art": "Abitur", "summary": "Abitur Arbeit"})
        self.assertEqual(test["art"], "Arbeiten")
        self.assertEqual(short["art"], "Arbeiten")
        self.assertEqual(other["art"], "")
        self.assertEqual(typed["art"], "Abitur")

    def test_own_basic_plan_is_not_profiled(self):
        profile = VikoProfile()
        payload = {
            "eigener_grundplan": [[{"subject": "Deu", "fach": "Deu", "teacher": "ABCD"}]],
            "eigener_plan": [[{"subject": "Deu", "fach": "Deu", "teacher": "ABCD"}]],
            "tage": [],
        }
        hass = _Hass({"sensor.viko_kollegium": _State({"lehrer": {"ABCD": "Anna Beispiel"}})})
        result = profile.transform_timetable_payload(payload, hass)
        self.assertEqual(result["eigener_plan"][0][0]["teacher"], "Anna Beispiel")
        self.assertEqual(result["eigener_plan"][0][0]["fach"], "Deutsch")
        self.assertEqual(result["eigener_grundplan"], payload["eigener_grundplan"])


# Synthetic names in the same markup as the public accordion.
SGF_DIRECTORY_HTML = """
<span class="uael-question-example uael-question-span">Beispiel, Anna (Ab)</span>
<span class="uael-question-span">Müller Dr., <strong>Erik</strong> (Mül)</span>
<span class="uael-question-span">Muster, Jule (JM)</span>
<span class="uael-question-span">Ungültiges Feld</span>
<p>Andere, Person (XYZ)</p>
"""


class SGFProfileTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.profile = REGISTRY.available_school_profiles()["sgf"]
        self.module_name = type(self.profile).__module__

    def test_discovery_and_configuration(self):
        self.assertIn(
            {"value": "sgf", "label": "Stadtgymnasium Frankfurt"},
            REGISTRY.school_profile_options(),
        )
        self.assertEqual(
            dict(REGISTRY.school_profile_frontend_paths())["sgf"],
            PROFILE_DIR / "sgf" / "frontend",
        )
        self.assertEqual(self.profile.state_entities, ("sensor.sgf_kollegium",))

    def test_sgf_subject_abbreviations(self):
        expected = {
            "KL": "Klassenlehrer",
            "SPA": "Spanisch",
            "SPO": "Sport",
            "ETHI": "Ethik",
            "POWI": "Politik und Wirtschaft",
            "DAZ": "Deutsch als Zweitsprache",
            "GEO": "Geographie",
            "LRS": "Lese-Rechtschreibe-Schwäche",
        }
        for code, name in expected.items():
            with self.subTest(code=code):
                self.assertEqual(self.profile.resolve_subject(code), name)
                self.assertEqual(self.profile.resolve_subject(" " + code.lower() + " "), name)
                self.assertEqual(
                    self.profile.transform_timetable_display({"subject": code})["subject"],
                    name,
                )
                self.assertEqual(
                    self.profile.transform_data({"fach": code, "fach_lang": code}),
                    {"fach": name, "fach_lang": name},
                )
        self.assertEqual(self.profile.resolve_subject("XYZ"), "XYZ")
        self.assertEqual(SchoolProfile().resolve_subject("SPA"), "SPA")

    def test_sgf_preserves_raw_timetable_code_and_expands_core_lrs_name(self):
        lesson = {"subject": "LRS", "fach": "Lese-Rechtschreib-Schwäche"}
        payload = {"eigener_plan": [[lesson]], "eigener_grundplan": [[lesson]]}
        result = self.profile.transform_timetable_payload(payload)
        self.assertEqual(result["eigener_plan"][0][0], {
            "subject": "LRS", "fach": "Lese-Rechtschreibe-Schwäche",
        })
        self.assertEqual(result["eigener_grundplan"], payload["eigener_grundplan"])
        self.assertEqual(
            self.profile.transform_substitution_payload({"fach_lang": "LRS"})["fach_lang"],
            "Lese-Rechtschreibe-Schwäche",
        )

    def test_parser(self):
        module = sys.modules[self.module_name]
        self.assertEqual(module.parse_teacher_directory(SGF_DIRECTORY_HTML), {
            "ab": "Anna Beispiel", "mül": "Dr. Erik Müller", "jm": "Jule Muster",
        })
        duplicate = '<span class="uael-question-span">Andere, Person (AB)</span>'
        self.assertNotIn("ab", module.parse_teacher_directory(SGF_DIRECTORY_HTML + duplicate))

    async def test_first_start_fetches_once_for_multiple_children(self):
        hass = _Hass()
        response = Mock(text=SGF_DIRECTORY_HTML)
        self.assertEqual(self.profile.resolve_teacher("AB", hass), "AB")
        with patch(self.module_name + ".requests.get", return_value=response) as get:
            await asyncio.gather(
                self.profile.async_initialize(hass),
                self.profile.async_initialize(hass),
            )
            await self.profile.async_initialize(hass)
            get.assert_called_once_with(
                "https://stadtgymnasium-frankfurt.de/kollegium/", timeout=(5, 10)
            )
            response.raise_for_status.assert_called_once()
            self.assertEqual(response.encoding, "utf-8")
        self.assertEqual(self.profile.resolve_teacher("mÜL", hass), "Dr. Erik Müller")
        self.assertEqual(self.profile.resolve_teachers("AB, JM, X", hass),
                         "Anna Beispiel, Jule Muster, X")
        self.assertEqual(self.profile.resolve_teacher("AB", _Hass()), "AB")

    async def test_failure_retains_codes_and_retries_on_reload(self):
        hass = _Hass()
        module = sys.modules[self.module_name]
        response = Mock(text=SGF_DIRECTORY_HTML)
        with patch(self.module_name + ".requests.get", side_effect=[
            module.requests.Timeout("timeout"), Mock(text="<html></html>"), response
        ]) as get:
            with self.assertLogs(self.module_name, level="WARNING"):
                await self.profile.async_initialize(hass)
                await self.profile.async_initialize(hass)
            self.assertEqual(self.profile.resolve_teacher("AB", hass), "AB")
            await self.profile.async_initialize(hass)
            self.assertEqual(get.call_count, 3)
        self.assertEqual(self.profile.resolve_teacher("AB", hass), "Anna Beispiel")

    async def test_optional_local_directory_overrides_case_insensitively(self):
        hass = _Hass({
            "sensor.sgf_kollegium": _State({
                "lehrer": {" AB ": "Anna Test", "NEU": "Erik Muster", "MÜL": ""}
            })
        })
        with patch(self.module_name + ".requests.get", return_value=Mock(text=SGF_DIRECTORY_HTML)):
            await self.profile.async_initialize(hass)
        self.assertEqual(self.profile.resolve_teacher("ab", hass), "Anna Test")
        self.assertEqual(self.profile.resolve_teacher("NEU", hass), "Erik Muster")
        self.assertEqual(self.profile.resolve_teacher("Mül", hass), "Dr. Erik Müller")

    async def test_published_data_and_description(self):
        hass = _Hass()
        with patch(self.module_name + ".requests.get", return_value=Mock(text=SGF_DIRECTORY_HTML)):
            await self.profile.async_initialize(hass)
        lesson = {"teacher": "JM", "fach": "D"}
        payload = {"eigener_plan": [[lesson]], "eigener_grundplan": [[lesson]]}
        result = self.profile.transform_timetable_payload(payload, hass)
        self.assertEqual(result["school_profile"], "sgf")
        self.assertEqual(result["eigener_plan"][0][0]["teacher"], "Jule Muster")
        self.assertEqual(result["eigener_grundplan"], payload["eigener_grundplan"])
        self.assertEqual(payload["eigener_plan"][0][0]["teacher"], "JM")
        self.assertEqual(
            self.profile.transform_calendar_item({"description": "Lehrer: AB, JM"}, hass),
            {"description": "Lehrer: Anna Beispiel, Jule Muster"},
        )
        self.assertEqual(
            self.profile.transform_substitution_payload({"vertreter": "Mül"}, hass)["vertreter"],
            "Dr. Erik Müller",
        )
        self.assertEqual(self.profile.resolve_subject("D"), "D")


if __name__ == "__main__":
    unittest.main()
