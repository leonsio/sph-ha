"""Tests for the school-calendar preview used by the cards."""

from __future__ import annotations

import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "custom_components" / "sph"


def _load_functions(path: pathlib.Path, names: set[str], namespace: dict) -> dict:
    """Execute only the named top-level functions of a module."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    body = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    exec(compile(ast.Module(body=body, type_ignores=[]), str(path), "exec"), namespace)
    return namespace


CALENDAR = _load_functions(
    ROOT / "module" / "kalender" / "coordinator.py",
    {"normalize_calendar_event_types", "relevant_calendar_events"},
    {"DEFAULT_CALENDAR_EVENT_TYPES": []},
)


class CalendarPreviewTest(unittest.TestCase):
    def test_preview_starts_with_current_week(self):
        from datetime import date

        namespace = _load_functions(
            ROOT / "module" / "kalender" / "sensor.py",
            {"_preview_start", "calendar_preview"},
            {
                "date": date,
                "timedelta": __import__("datetime").timedelta,
                "relevant_calendar_events": CALENDAR["relevant_calendar_events"],
                "CALENDAR_ATTRIBUTE_LIMIT": 50,
            },
        )
        events = [
            {"start": "2026-08-10T00:00:00", "end": "2026-08-14T23:59:00", "summary": "alt"},
            {"start": "2026-12-08T09:45:00", "end": "2026-12-08T11:20:00", "summary": "diese Woche"},
            {"start": "2027-01-20T07:55:00", "end": "2027-01-20T09:30:00", "summary": "später"},
        ]
        preview = namespace["calendar_preview"](events, [], today=date(2026, 12, 11))
        self.assertEqual([event["summary"] for event in preview], ["diese Woche", "später"])


if __name__ == "__main__":
    unittest.main()
