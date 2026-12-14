"""Tests for merging co-taught lessons."""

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


TIMETABLE = _load_functions(
    ROOT / "module" / "stundenplan" / "client.py", {"merge_co_teaching"}, {}
)


def _lesson(subject, teacher, room, index=5, start="11:35"):
    return {
        "subject": subject,
        "teacher": teacher,
        "room": room,
        "badge": None,
        "duration": 2,
        "start": start,
        "end": "13:05",
        "index": index,
    }


class CoTeachingTest(unittest.TestCase):
    def test_co_taught_lesson_is_merged(self):
        days = [[_lesson("Deu", "ABCD", "R307"), _lesson("Deu", "EFGH", "R307")]]
        merged = TIMETABLE["merge_co_teaching"](days)
        self.assertEqual(len(merged[0]), 1)
        self.assertEqual(merged[0][0]["teacher"], "ABCD, EFGH")
        self.assertEqual(merged[0][0]["room"], "R307")

    def test_missing_room_does_not_merge(self):
        days = [[_lesson("Deu", "ABCD", "R307"), _lesson("Deu", "EFGH", "")]]
        self.assertEqual(len(TIMETABLE["merge_co_teaching"](days)[0]), 2)

    def test_parallel_groups_in_different_rooms_stay_apart(self):
        days = [[_lesson("L2", "ABCD", "R111"), _lesson("L2", "EFGH", "R108")]]
        merged = TIMETABLE["merge_co_teaching"](days)
        self.assertEqual([lesson["teacher"] for lesson in merged[0]], ["ABCD", "EFGH"])

    def test_different_subjects_stay_apart(self):
        days = [[_lesson("Deu", "ABCD", ""), _lesson("Franz", "ABCD", "")]]
        self.assertEqual(len(TIMETABLE["merge_co_teaching"](days)[0]), 2)


if __name__ == "__main__":
    unittest.main()
