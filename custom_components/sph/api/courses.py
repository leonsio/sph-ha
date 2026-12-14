"""Derive a personal timetable from the class plan and the child's courses.

Some schools only publish the complete class plan (``#all``) and leave the
personal plan (``#own``) empty. The class plan then contains every parallel
offer: both second languages, all religion/ethics groups, choirs, AGs and
support lessons. "Mein Unterricht" however lists exactly the courses the child
belongs to, together with their teachers. A lesson of the class plan is kept
when one of these courses has the same teacher and the same subject family.

Matching on the teacher alone is not enough: a teacher who teaches the child
German may also run the choir of the same year, which the child does not
attend.
"""

from __future__ import annotations

from copy import deepcopy
import re

from .subjects import subject_family


def course_index(courses: list[dict]) -> set[tuple[str, str]]:
    """Return (family, teacher code) pairs for the child's courses."""
    pairs: set[tuple[str, str]] = set()
    for course in courses or []:
        codes = {
            str(teacher.get("kuerzel", "")).strip()
            for teacher in course.get("lehrer", [])
            if str(teacher.get("kuerzel", "")).strip()
        }
        family = subject_family(course.get("kurs"), ignore=codes)
        if not family:
            continue
        for code in codes:
            pairs.add((family, code.casefold()))
    return pairs


def lesson_matches(lesson: dict, pairs: set[tuple[str, str]]) -> bool:
    family = subject_family(lesson.get("subject"))
    teacher = str(lesson.get("teacher") or "").strip().casefold()
    if not family or not teacher:
        return False
    return any((family, code) in pairs for code in re.split(r"[\s,]+", teacher) if code)


def derive_own_plan(all_days: list[list[dict]], courses: list[dict]) -> list[list[dict]]:
    """Filter the complete class plan down to the child's own lessons.

    Returns an empty plan when no course could be interpreted, so that callers
    can fall back to the complete plan instead of showing an empty week.
    """
    pairs = course_index(courses)
    if not pairs:
        return []
    own = [[deepcopy(lesson) for lesson in day if lesson_matches(lesson, pairs)] for day in all_days]
    if not any(own):
        return []
    return own
