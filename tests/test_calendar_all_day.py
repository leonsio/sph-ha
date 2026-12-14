"""Tests for whole-day school-calendar entries."""

from __future__ import annotations

import ast
from datetime import datetime
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "sph"
CLIENT_PATH = ROOT / "module" / "kalender" / "client.py"


def _load_client():
    source = CLIENT_PATH.read_text(encoding="utf-8")
    source = source.replace("from ...api.client import SphAuthClient", "SphAuthClient = object")
    source = source.replace(
        "from ...const import SPH_BASE",
        'SPH_BASE = "https://start.schulportal.hessen.de"',
    )
    namespace: dict = {"__name__": "sph_kalender_client"}
    exec(compile(source, str(CLIENT_PATH), "exec"), namespace)
    return namespace["SphCalendarClient"]


def _load_function(path: pathlib.Path, name: str, namespace: dict):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name]
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), namespace)
    return namespace[name]


SphCalendarClient = _load_client()
ends_after_midnight = _load_function(ROOT / "calendar.py", "_ends_after_midnight", {"datetime": datetime})

CSV = """Von_Datum;Von_Uhrzeit;Bis_Datum;Bis_Uhrzeit;Titel;Art
10.12.2026;00:00;10.12.2026;23:59;Weihnachtskonzert;sonstige Veranstaltungen
25.12.2026;;26.12.2026;;Weihnachtsfeiertage;Ferien und freie Tage
16.12.2026;07:55;16.12.2026;08:40;Chemie Lernkontrolle;
"""


class AllDayEntriesTest(unittest.TestCase):
    def setUp(self):
        self.events = {event["summary"]: event for event in SphCalendarClient._parse_csv(CSV)}

    def test_midnight_to_2359_is_all_day(self):
        self.assertTrue(self.events["Weihnachtskonzert"]["all_day"])

    def test_entries_without_times_stay_all_day(self):
        self.assertTrue(self.events["Weihnachtsfeiertage"]["all_day"])

    def test_timed_entries_stay_timed(self):
        self.assertFalse(self.events["Chemie Lernkontrolle"]["all_day"])

    def test_inclusive_end_detection(self):
        self.assertTrue(ends_after_midnight(self.events["Weihnachtskonzert"]["end"]))
        self.assertTrue(ends_after_midnight(self.events["Weihnachtsfeiertage"]["end"]))
        self.assertFalse(ends_after_midnight("2026-12-27T00:00:00"))
        self.assertFalse(ends_after_midnight("2026-12-27"))


if __name__ == "__main__":
    unittest.main()
