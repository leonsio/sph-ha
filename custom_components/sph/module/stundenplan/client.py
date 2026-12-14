from __future__ import annotations

from html import unescape
import logging
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup

from ...api.client import SphAuthClient
from ...api.courses import derive_own_plan
from ...const import SPH_BASE
from ..meinunterricht.client import SphMeinUnterrichtClient

_LOGGER = logging.getLogger(__name__)


def merge_co_teaching(days: list) -> list:
    """Merge lessons that SPH lists once per teacher of a co-taught class.

    Two entries are one lesson when they share slot, subject and week badge
    and do not take place in different rooms. Parallel groups of the same
    subject in different rooms (e.g. two second-language groups) stay apart.
    The teachers are joined as ``ABCD, EFGH``.
    """
    merged_days = []
    for day in days or []:
        merged: list[dict] = []
        for lesson in day:
            target = next(
                (
                    item
                    for item in merged
                    if all(
                        item.get(key) == lesson.get(key)
                        for key in ("index", "duration", "start", "end", "subject", "badge")
                    )
                    and (
                        bool(item.get("room"))
                        and item.get("room") == lesson.get("room")
                    )
                ),
                None,
            )
            if target is None:
                merged.append(dict(lesson))
                continue
            teachers = [t.strip() for t in str(target.get("teacher") or "").split(",") if t.strip()]
            teacher = str(lesson.get("teacher") or "").strip()
            if teacher and teacher not in teachers:
                teachers.append(teacher)
            target["teacher"] = ", ".join(teachers)
            target["room"] = target.get("room") or lesson.get("room") or ""
        merged_days.append(merged)
    return merged_days


class SphTimetableClient:
    """Schulportal Hessen timetable access and HTML parsing."""

    def __init__(self, auth: SphAuthClient, derive_personal_plan: bool = False):
        self.auth = auth
        self.derive_personal_plan = derive_personal_plan

    @property
    def session(self):
        return self.auth.session

    def get_timetable(self):
        """Fetch the timetable and recover once from an expired/broken session."""
        for attempt in range(2):
            try:
                self.auth.login(force=attempt == 1)
                response = self.session.get(
                    f"{SPH_BASE}/stundenplan.php",
                    allow_redirects=False,
                    timeout=20,
                )
                if response.status_code == 302:
                    location = response.headers.get("Location")
                    if not location:
                        raise RuntimeError("Keine SPH-Weiterleitung für Stundenplan.")
                    response = self.session.get(
                        location if location.startswith("http") else f"{SPH_BASE}/{location.lstrip('/')}",
                        allow_redirects=False,
                        timeout=20,
                    )
                response.raise_for_status()
                soup = BeautifulSoup(self.auth._decrypt_tags(response.text), "html.parser")
                all_table = soup.select_one("#all tbody")
                own_table = soup.select_one("#own tbody")
                if all_table is None and own_table is None:
                    raise RuntimeError(
                        "Kein Stundenplan für dieses Konto verfügbar. Die SPH-Anmeldung war erfolgreich, "
                        "aber stundenplan.php enthält weder #all noch #own."
                    )
                badge = soup.select_one("#aktuelleWoche")
                all_days = self._parse(all_table) if all_table else []
                own_days = self._parse(own_table) if own_table else []
                if self.derive_personal_plan and not any(own_days) and any(all_days):
                    own_days = self._derive_own(all_days)
                return {
                    "week_badge": badge.get_text(" ", strip=True) if badge else None,
                    "all": merge_co_teaching(all_days),
                    "own": merge_co_teaching(own_days),
                    "klasse": self._extract_student_class(soup, response.url),
                }
            except Exception as err:
                if attempt == 0:
                    _LOGGER.warning(
                        "SPH: Stundenplan-Abruf fehlgeschlagen (%s); "
                        "erneuere Anmeldung und versuche es erneut",
                        err,
                    )
                    continue
                raise

    def _derive_own(self, all_days: list) -> list:
        """Build the personal plan from the courses listed in Mein Unterricht.

        Used when the school publishes only the complete class plan. Any
        failure leaves the personal plan empty, i.e. the complete plan is used
        as before.
        """
        try:
            courses = SphMeinUnterrichtClient(self.auth).get_courses()
        except Exception as err:  # pragma: no cover - network/layout failures
            _LOGGER.warning(
                "SPH: Kursliste aus Mein Unterricht nicht verfügbar (%s); "
                "persönlicher Stundenplan kann nicht abgeleitet werden",
                err,
            )
            return []
        own = derive_own_plan(all_days, courses)
        if own:
            kept = sum(len(day) for day in own)
            total = sum(len(day) for day in all_days)
            _LOGGER.debug(
                "SPH: persönlicher Stundenplan aus %s Kursen abgeleitet (%s von %s Stunden)",
                len(courses),
                kept,
                total,
            )
        return own

    @staticmethod
    def _extract_student_class(soup: BeautifulSoup, page_url: str = "") -> str:
        sources = [page_url]
        sources.extend(
            unescape(anchor.get("href", ""))
            for anchor in soup.select('a[href*="stundenplan.php"]')
        )
        for source in sources:
            try:
                value = parse_qs(urlparse(source).query).get("k", [""])[0].strip()
            except Exception:
                value = ""
            if value:
                return value

        heading = soup.find("h1")
        if heading:
            text = heading.get_text(" ", strip=True)
            if text and len(text) <= 20 and text[0].isdigit():
                return text
        return ""

    @staticmethod
    def _parse(tbody):
        rows = tbody.find_all("tr", recursive=False)
        if not rows:
            return []
        day_count = max(0, len(rows[0].find_all(["td", "th"], recursive=False)) - 1)
        result = [[] for _ in range(day_count)]
        occupied = [[False] * day_count for _ in range(len(rows) + 32)]
        slots = []
        for row in rows:
            element = row.select_one(".VonBis")
            if element:
                parts = [x.strip() for x in element.get_text(" ", strip=True).split(" - ")]
                if len(parts) == 2:
                    slots.append((parts[0], parts[1]))

        first = rows[0].find_all(["td", "th"], recursive=False)
        offset = bool(first and first[0].get_text(strip=True))
        for y, row in enumerate(rows):
            if y == 0:
                continue
            for x, cell in enumerate(row.find_all(["td", "th"], recursive=False)):
                if x == 0:
                    continue
                span = int(cell.get("rowspan", "1") or "1")
                day = x - 1
                while day < day_count and occupied[y][day]:
                    day += 1
                if day >= day_count:
                    continue
                for i in range(span):
                    if y + i < len(occupied):
                        occupied[y + i][day] = True
                for lesson in cell.select(".stunde"):
                    bold = lesson.select_one("b")
                    small = lesson.select_one("small")
                    badge = lesson.select_one(".badge")
                    subject = bold.get_text(" ", strip=True) if bold else None
                    teacher = small.get_text(" ", strip=True) if small else None
                    badge_value = badge.get_text(" ", strip=True) if badge else None
                    room = unescape(
                        " ".join(
                            node.strip()
                            for node in lesson.find_all(string=True, recursive=False)
                            if node.strip()
                        )
                    )
                    duration = int(lesson.parent.get("rowspan", "1") or "1")
                    si = y if offset else y - 1
                    ei = si + duration - 1
                    start = slots[si][0] if 0 <= si < len(slots) else "00:00"
                    end = slots[ei][1] if 0 <= ei < len(slots) else "00:00"
                    result[day].append(
                        {
                            "day": day,
                            "subject": subject,
                            "teacher": teacher,
                            "room": room,
                            "badge": badge_value,
                            "duration": duration,
                            "start": start,
                            "end": end,
                            "index": y,
                        }
                    )
        return result
