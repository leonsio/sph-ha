"""Tests for free days taken from holiday entries of the SPH school calendar."""

from __future__ import annotations

import ast
from datetime import date, datetime, timedelta
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "sph"


def _load(path: pathlib.Path, names: set[str], namespace: dict) -> dict:
    """Execute only the named top-level functions and assignments of a module."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    body = [
        node
        for node in tree.body
        if (isinstance(node, ast.FunctionDef) and node.name in names)
        or (
            isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id in names for target in node.targets)
        )
    ]
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), namespace)
    return namespace


CALENDAR = _load(
    ROOT / "module" / "kalender" / "coordinator.py",
    {"FREE_DAY_EVENT_TYPES", "_calendar_day", "free_day_dates"},
    {"date": date, "datetime": datetime, "timedelta": timedelta},
)
free_day_dates = CALENDAR["free_day_dates"]

WINDOW = (date(2026, 12, 1), date(2027, 1, 31))


class SchoolCalendarFreeDaysTest(unittest.TestCase):
    def test_csv_holiday_range_includes_last_day(self):
        events = [
            {
                "start": "2026-12-23T00:00:00",
                "end": "2027-01-12T23:59:00",
                "all_day": True,
                "summary": "Weihnachtsferien Hessen 2026/2027",
                "art": "Ferien und freie Tage",
            }
        ]
        days = free_day_dates(events, *WINDOW)
        self.assertEqual(days[0], "2026-12-23")
        self.assertEqual(days[-1], "2027-01-12")
        self.assertEqual(len(days), 21)

    def test_csv_ferien_category_counts_as_free_days(self):
        event = {
            "start": "2026-12-23T00:00:00",
            "end": "2027-01-12T23:59:00",
            "all_day": True,
            "art": "Ferien",
        }

        self.assertEqual(
            free_day_dates([event], *WINDOW),
            [
                (date(2026, 12, 23) + timedelta(days=offset)).isoformat()
                for offset in range(21)
            ],
        )
        
    def test_ical_all_day_end_is_exclusive(self):
        events = [
            {
                "start": "2026-12-24",
                "end": "2026-12-25",
                "all_day": True,
                "summary": "Heiliger Abend",
                "art": "Ferien und freie Tage",
            }
        ]
        self.assertEqual(free_day_dates(events, *WINDOW), ["2026-12-24"])

    def test_single_day_entry(self):
        events = [
            {
                "start": "2026-12-31T00:00:00",
                "end": "2026-12-31T23:59:00",
                "summary": "Silvester",
                "art": "ferien und freie tage",
            }
        ]
        self.assertEqual(free_day_dates(events, *WINDOW), ["2026-12-31"])

    def test_other_types_do_not_count(self):
        events = [
            {
                "start": "2027-03-04T00:00:00",
                "end": "2027-03-04T23:59:00",
                "summary": "Pädagogischer Tag",
                "art": "Konferenzen, Versammlungen und Fristen",
            },
            {
                "start": "2026-12-10T00:00:00",
                "end": "2026-12-10T23:59:00",
                "summary": "Weihnachtskonzert",
                "art": "sonstige Veranstaltungen",
            },
        ]
        self.assertEqual(free_day_dates(events, date(2026, 12, 1), date(2027, 3, 31)), [])

    def test_clipped_to_window(self):
        events = [
            {
                "start": "2026-12-23T00:00:00",
                "end": "2027-01-12T23:59:00",
                "art": "Ferien und freie Tage",
            }
        ]
        days = free_day_dates(events, date(2027, 1, 10), date(2027, 1, 20))
        self.assertEqual(days, ["2027-01-10", "2027-01-11", "2027-01-12"])

    def test_timed_holiday_category_does_not_remove_lessons(self):
        event = {"art": "Ferien und freie Tage", "start": "2026-12-10T10:00:00", "end": "2026-12-10T11:00:00", "all_day": False}
        self.assertEqual(free_day_dates([event], *WINDOW), [])

    def test_missing_start_is_ignored(self):
        self.assertEqual(free_day_dates([{"art": "Ferien und freie Tage"}], *WINDOW), [])


if __name__ == "__main__":
    unittest.main()
