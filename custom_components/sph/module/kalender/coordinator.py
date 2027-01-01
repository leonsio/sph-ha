from __future__ import annotations

from datetime import date, datetime, timedelta
import logging

from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from ...api import current_school_year_start
from ...api.client import SphAuthClient
from ...const import (
    CONF_CALENDAR_EVENT_TYPES,
    CONF_MODULE_KALENDER,
    CONF_UPDATE_INTERVAL,
    DEFAULT_CALENDAR_EVENT_TYPES,
    DEFAULT_MODULE_ENABLED,
    DEFAULT_UPDATE_INTERVAL,
)
from .client import SphCalendarClient
from .storage import SphCalendarManualStore

_LOGGER = logging.getLogger(__name__)


# Official Hessian summer holidays. Calendar-specific bounds remain in the
# calendar module; the school-year selection itself is shared via api/.
HESSEN_SOMMERFERIEN = {
    2025: (date(2025, 7, 7), date(2025, 8, 15)),
    2026: (date(2026, 6, 29), date(2026, 8, 7)),
    2027: (date(2027, 6, 28), date(2027, 8, 6)),
    2028: (date(2028, 7, 3), date(2028, 8, 11)),
    2029: (date(2029, 7, 16), date(2029, 8, 24)),
    2030: (date(2030, 7, 22), date(2030, 8, 30)),
}


def school_year_bounds(school_year_start: int) -> tuple[datetime, datetime]:
    """Return the effective beginning and end of a Hessian school year."""
    previous_summer = HESSEN_SOMMERFERIEN.get(school_year_start)
    next_summer = HESSEN_SOMMERFERIEN.get(school_year_start + 1)
    start_date = (
        previous_summer[1] + timedelta(days=1)
        if previous_summer
        else date(school_year_start, 8, 1)
    )
    end_date = (
        next_summer[0] - timedelta(days=1)
        if next_summer
        else date(school_year_start + 1, 7, 31)
    )
    return (
        datetime.combine(start_date, datetime.min.time()),
        datetime.combine(end_date, datetime.max.time()),
    )


# School-calendar categories whose entries mark days without lessons.
FREE_DAY_EVENT_TYPES = frozenset({"ferien und freie tage", "ferien"})

def _calendar_day(value) -> date | None:
    """Return the date of an SPH calendar start/end value."""
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    text = str(value or "").strip()
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None


def free_day_dates(events, window_start: date, window_end: date) -> list[str]:
    """Return ISO dates covered by holiday entries of the school calendar.

    Only entries of the categories in FREE_DAY_EVENT_TYPES count, so a
    timed event of another kind never suppresses lessons. CSV all-day entries
    end on their last day (23:59); iCal all-day entries end on the following
    day at midnight, which is excluded.
    """
    result: set[str] = set()
    for event in events or []:
        if str(event.get("art") or "").strip().casefold() not in FREE_DAY_EVENT_TYPES:
            continue
        # Calendar clients explicitly classify all-day events. Do not suppress a
        # full school day for an explicitly timed appointment.
        if event.get("all_day") is False:
            continue
        start_day = _calendar_day(event.get("start"))
        if start_day is None:
            continue
        end_day = _calendar_day(event.get("end")) or start_day
        end_text = str(event.get("end") or "")
        ends_at_midnight = end_text[10:16] in ("", "T00:00", " 00:00") and len(end_text) >= 10
        if end_day > start_day and ends_at_midnight:
            end_day -= timedelta(days=1)
        target = max(start_day, window_start)
        last = min(end_day, window_end)
        while target <= last:
            result.add(target.isoformat())
            target += timedelta(days=1)
    return sorted(result)


def normalize_calendar_event_types(event_types=None) -> list[str]:
    """Normalize configured calendar categories while preserving display names.

    An empty list means that all calendar event types are allowed.
    """
    values = event_types if isinstance(event_types, (list, tuple, set)) else DEFAULT_CALENDAR_EVENT_TYPES
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        item = str(value).strip()
        key = item.casefold()
        if not item or key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def relevant_calendar_events(events, event_types=None):
    """Return SPH calendar entries matching the configured selection.

    If no event types are configured, no filtering is applied. Entries
    prefixed with "-" exclude a type; a selection that consists only of
    exclusions keeps every other type, including entries without a type.
    """
    source = list(events or [])
    selected = normalize_calendar_event_types(event_types)
    if not selected:
        return source

    excluded = {item[1:].strip().casefold() for item in selected if item.startswith("-")}
    wanted = {item.casefold() for item in selected if not item.startswith("-")}
    result = []
    for event in source:
        art = str(event.get("art", "")).strip().casefold()
        if art in excluded:
            continue
        if wanted and art not in wanted:
            continue
        result.append(event)
    return result


class SphCalendarCoordinator(DataUpdateCoordinator):
    """Coordinator for the SPH calendar module."""

    def __init__(self, hass, entry, auth: SphAuthClient):
        self.entry = entry
        self.client = SphCalendarClient(auth)
        self.enabled = bool(entry.data.get(CONF_MODULE_KALENDER, DEFAULT_MODULE_ENABLED))
        self.event_types = normalize_calendar_event_types(
            entry.data.get(CONF_CALENDAR_EVENT_TYPES, DEFAULT_CALENDAR_EVENT_TYPES)
        )
        self.manual_store = SphCalendarManualStore(hass, entry.entry_id)
        self._manual_items: list[dict] = []
        self._sph_items: list[dict] = []
        self.free_day_events: list[dict] = []
        super().__init__(
            hass,
            logger=_LOGGER,
            name="Schulportal Hessen Kalender",
            update_interval=(
                timedelta(minutes=int(entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)))
                if self.enabled
                else None
            ),
        )

    async def async_load_manual_items(self) -> None:
        """Load locally stored calendar entries before the first SPH refresh."""
        self._manual_items = await self.manual_store.async_load()
        if self._manual_items:
            self.async_set_updated_data(self._merged_items())

    async def async_add_manual_event(self, **kwargs) -> dict:
        """Persist a local event created through the Home Assistant calendar API."""
        if kwargs.get("rrule"):
            raise HomeAssistantError(
                "Wiederholende eigene SPH-Kalendertermine werden derzeit nicht unterstützt"
            )

        start = kwargs.get("dtstart")
        end = kwargs.get("dtend")
        summary = str(kwargs.get("summary") or "").strip()
        if start is None or end is None or not summary:
            raise HomeAssistantError("Start, Ende und Titel sind erforderlich")

        all_day = isinstance(start, date) and not isinstance(start, datetime)
        if all_day != (isinstance(end, date) and not isinstance(end, datetime)):
            raise HomeAssistantError("Start und Ende müssen denselben Zeittyp verwenden")

        item = {
            "start": start.isoformat(),
            "end": end.isoformat(),
            "all_day": all_day,
            "summary": summary,
            "description": str(kwargs.get("description") or "").strip(),
            "location": str(kwargs.get("location") or "").strip(),
            "art": "Eigener Termin",
        }
        stored = await self.manual_store.async_add(item)
        self._manual_items = self.manual_store.items
        self.async_set_updated_data(self._merged_items())
        return stored

    async def async_delete_manual_event(self, uid: str) -> bool:
        """Delete a locally created event by its calendar UID."""
        changed = await self.manual_store.async_delete(uid)
        if changed:
            self._manual_items = self.manual_store.items
            self.async_set_updated_data(self._merged_items())
        return changed

    def _merged_items(self) -> list[dict]:
        """Merge remote SPH entries with local user-created entries."""
        combined = [*self._sph_items, *self._manual_items]
        return sorted(
            combined,
            key=lambda item: (
                str(item.get("start", "")),
                str(item.get("end", "")),
                str(item.get("summary", "")),
            ),
        )

    async def _async_update_data(self):
        if not self.enabled:
            self._sph_items = []
            return self._merged_items()

        try:
            today = datetime.now().date()
            school_year_start = current_school_year_start(today)
            start, end = school_year_bounds(school_year_start)
            _LOGGER.debug(
                "SPH: Kalender aktuelles Schuljahr %s/%s: %s bis %s",
                school_year_start,
                school_year_start + 1,
                start.date(),
                end.date(),
            )
            events = await self.hass.async_add_executor_job(
                self.client.get_calendar, start, end, school_year_start
            )
            # Holidays are kept apart from the type filter: they suppress
            # timetable lessons even when the calendar view hides them.
            self.free_day_events = [
                dict(item)
                for item in events or []
                if str(item.get("art") or "").strip().casefold() in FREE_DAY_EVENT_TYPES
            ]
            filtered = relevant_calendar_events(events, self.event_types)
            self._sph_items = [
                {**dict(item), "quelle": "sph"}
                for item in filtered
            ]
            if self.event_types:
                _LOGGER.debug(
                    "SPH: Kalender liefert für Schuljahr %s/%s %d Termine der ausgewählten Arten %s von %d insgesamt",
                    school_year_start,
                    school_year_start + 1,
                    len(filtered),
                    ", ".join(self.event_types),
                    len(events or []),
                )
            else:
                _LOGGER.debug(
                    "SPH: Kalender liefert für Schuljahr %s/%s alle %d Termine (kein Artenfilter)",
                    school_year_start,
                    school_year_start + 1,
                    len(filtered),
                )
            return self._merged_items()
        except Exception as err:
            raise UpdateFailed(str(err)) from err
