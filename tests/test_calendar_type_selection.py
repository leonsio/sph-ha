"""Tests for selecting school-calendar types."""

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


class CalendarTypeSelectionTest(unittest.TestCase):
    EVENTS = [
        {"art": "Schulwochen", "summary": "A-Woche"},
        {"art": "Ferien und freie Tage", "summary": "Weihnachtsferien"},
        {"art": "", "summary": "Mathematik 07x Arbeit"},
    ]

    def test_exclusion_keeps_everything_else(self):
        result = CALENDAR["relevant_calendar_events"](self.EVENTS, ["-Schulwochen"])
        self.assertEqual([event["summary"] for event in result], ["Weihnachtsferien", "Mathematik 07x Arbeit"])

    def test_inclusion_still_works(self):
        result = CALENDAR["relevant_calendar_events"](self.EVENTS, ["ferien und freie tage"])
        self.assertEqual([event["summary"] for event in result], ["Weihnachtsferien"])

    def test_empty_selection_keeps_all(self):
        self.assertEqual(len(CALENDAR["relevant_calendar_events"](self.EVENTS, [])), 3)


if __name__ == "__main__":
    unittest.main()
