from __future__ import annotations

from datetime import date, datetime, time, timedelta
import logging

from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from ...api.client import SphAuthClient
from ...const import (
    CONF_MODULE_STUNDENPLAN,
    CONF_SCHOOL_DISTRICT,
    CONF_UPDATE_INTERVAL,
    DEFAULT_MODULE_ENABLED,
    DEFAULT_UPDATE_INTERVAL,
    SCHOOL_DISTRICT_NONE,
)
from .client import SphTimetableClient
from .movable_holidays import movable_holiday_calendar_entity_id

_LOGGER = logging.getLogger(__name__)

FREE_DAY_CALENDAR_ENTITY = "calendar.deutschland_he"
FREE_DAY_PAST_WEEKS = 2
FREE_DAY_FUTURE_WEEKS = 8
FREE_DAY_REFRESH_INTERVAL = timedelta(minutes=15)
FREE_DAY_INITIAL_RETRY_SECONDS = 15


class SphTimetableCoordinator(DataUpdateCoordinator):
    """Coordinator for the SPH timetable module."""

    def __init__(self, hass, entry, auth: SphAuthClient):
        self.entry = entry
        self.client = SphTimetableClient(auth, derive_personal_plan=bool(entry.data.get("derive_personal_plan", False)))
        self.enabled = bool(entry.data.get(CONF_MODULE_STUNDENPLAN, DEFAULT_MODULE_ENABLED))
        self._last_successful_data = None
        self._free_day_unsubs: list = []
        self._school_calendar = None
        super().__init__(
            hass,
            logger=_LOGGER,
            name="Schulportal Hessen Stundenplan",
            update_interval=(
                timedelta(minutes=int(entry.data.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL)))
                if self.enabled
                else None
            ),
        )

    def attach_school_calendar(self, calendar) -> None:
        """Use holiday entries of the SPH school calendar as free days.

        The calendar coordinator refreshes after the timetable, so its
        updates trigger a free-day refresh of the timetable.
        """
        self._school_calendar = calendar
        if not self.enabled or not getattr(calendar, "enabled", False):
            return
        self._free_day_unsubs.append(
            calendar.async_add_listener(
                lambda: self.hass.async_create_task(self.async_refresh_free_days())
            )
        )
        self.hass.async_create_task(self.async_refresh_free_days())

    def _school_calendar_free_days(self) -> list[str]:
        """Return free days taken from the SPH school calendar."""
        from ..kalender.coordinator import free_day_dates

        calendar = self._school_calendar
        if calendar is None or not getattr(calendar, "enabled", False):
            return []
        start, end = self._free_day_window()
        return free_day_dates(
            getattr(calendar, "free_day_events", []),
            start.date(),
            end.date(),
        )

    @property
    def last_successful_data(self):
        """Return the last successfully parsed timetable data."""
        return self._last_successful_data

    def _timezone(self):
        return dt_util.get_time_zone(self.hass.config.time_zone)

    def _free_day_window(self) -> tuple[datetime, datetime]:
        """Return the same rolling range used by the timetable calendar."""
        tz = self._timezone()
        today = dt_util.now().astimezone(tz).date()
        start_day = today - timedelta(weeks=FREE_DAY_PAST_WEEKS)
        end_day = today + timedelta(weeks=FREE_DAY_FUTURE_WEEKS) + timedelta(days=1)
        return (
            datetime.combine(start_day, time.min, tzinfo=tz),
            datetime.combine(end_day, time.min, tzinfo=tz),
        )

    def _configured_free_day_calendars(self) -> list[str]:
        """Return calendars that may suppress school timetable entries."""
        result = [FREE_DAY_CALENDAR_ENTITY]
        district = str(self.entry.data.get(CONF_SCHOOL_DISTRICT, SCHOOL_DISTRICT_NONE)).strip()
        if district and district != SCHOOL_DISTRICT_NONE:
            result.append(movable_holiday_calendar_entity_id(self.entry))
        return result

    @staticmethod
    def _parse_calendar_value(value) -> date | datetime | None:
        """Parse a Home Assistant calendar start/end value."""
        if isinstance(value, (date, datetime)):
            return value
        text = str(value or "").strip()
        if not text:
            return None
        try:
            if "T" in text or " " in text:
                return datetime.fromisoformat(text.replace("Z", "+00:00"))
            return date.fromisoformat(text[:10])
        except ValueError:
            return None

    @classmethod
    def _event_dates(cls, event: dict) -> set[str]:
        """Return every local date touched by one calendar event."""
        start_value = cls._parse_calendar_value(event.get("start"))
        end_value = cls._parse_calendar_value(event.get("end"))
        if start_value is None:
            return set()

        start_day = start_value.date() if isinstance(start_value, datetime) else start_value
        if end_value is None:
            end_day = start_day
        elif isinstance(start_value, date) and not isinstance(start_value, datetime) and isinstance(end_value, date) and not isinstance(end_value, datetime):
            # All-day calendar ends are exclusive.
            end_day = max(start_day, end_value - timedelta(days=1))
        else:
            end_dt = end_value if isinstance(end_value, datetime) else datetime.combine(end_value, time.min)
            # A timed event ending exactly at midnight does not occupy the new day.
            if end_dt.time() == time.min and end_dt.date() > start_day:
                end_day = end_dt.date() - timedelta(days=1)
            else:
                end_day = end_dt.date()

        result: set[str] = set()
        target = start_day
        while target <= end_day:
            result.add(target.isoformat())
            target += timedelta(days=1)
        return result

    async def _async_free_days(self) -> tuple[list[str], list[str]]:
        """Return free days from Home Assistant calendars and the SPH school calendar."""
        free_days, calendars = await self._async_free_days_from_calendars()
        school_days = self._school_calendar_free_days()
        if school_days:
            free_days = sorted(set(free_days) | set(school_days))
        return free_days, calendars

    async def _async_free_days_from_calendars(self) -> tuple[list[str], list[str]]:
        """Read all configured free-day calendars and return dates plus used entities."""
        configured = self._configured_free_day_calendars()
        available = [entity_id for entity_id in configured if self.hass.states.get(entity_id) is not None]
        if not available:
            _LOGGER.debug("SPH: kein Kalender für freie Tage verfügbar")
            return [], []
        if not self.hass.services.has_service("calendar", "get_events"):
            _LOGGER.debug(
                "SPH: calendar.get_events noch nicht verfügbar; freie Tage werden vorerst nicht gefiltert"
            )
            return [], available

        start, end = self._free_day_window()
        try:
            response = await self.hass.services.async_call(
                "calendar",
                "get_events",
                {
                    "entity_id": available,
                    "start_date_time": start.isoformat(),
                    "end_date_time": end.isoformat(),
                },
                blocking=True,
                return_response=True,
            )
        except Exception as err:
            _LOGGER.warning(
                "SPH: freie Tage konnten nicht aus %s gelesen werden: %s",
                ", ".join(available),
                err,
            )
            current = self.data or self._last_successful_data or {}
            return list(current.get("free_days", []) or []), list(current.get("free_day_calendars", []) or available)

        free_days: set[str] = set()
        for entity_id in available:
            entity_result = (response or {}).get(entity_id, {})
            events = entity_result.get("events", []) if isinstance(entity_result, dict) else []
            for event in events or []:
                if isinstance(event, dict):
                    free_days.update(self._event_dates(event))

        result = sorted(free_days)
        _LOGGER.debug(
            "SPH: freie-Tage-Kalender %s liefern %d freie Tage im Stundenplan-Zeitraum",
            ", ".join(available),
            len(result),
        )
        return result, available

    async def async_refresh_free_days(self) -> None:
        """Refresh only the free-day overlay without refetching the SPH timetable."""
        if not self.enabled:
            return

        current = self.data or self._last_successful_data or {}
        if not isinstance(current, dict) or not current:
            return

        updated = dict(current)
        new_free_days, calendars = await self._async_free_days()
        primary_calendar = FREE_DAY_CALENDAR_ENTITY if FREE_DAY_CALENDAR_ENTITY in calendars else ""

        if (
            list(updated.get("free_days", []) or []) == new_free_days
            and list(updated.get("free_day_calendars", []) or []) == calendars
            and str(updated.get("free_day_calendar", "")) == primary_calendar
        ):
            return

        updated["free_days"] = new_free_days
        updated["free_day_calendar"] = primary_calendar
        updated["free_day_calendars"] = calendars
        self._last_successful_data = updated
        self.async_set_updated_data(updated)
        _LOGGER.debug(
            "SPH: Stundenplan nach Änderung der freien Tage neu veröffentlicht (%d freie Tage)",
            len(new_free_days),
        )

    def async_start_free_day_tracking(self) -> None:
        """Track calendar readiness/changes and periodically refresh future free days."""
        if not self.enabled or self._free_day_unsubs:
            return

        async def _refresh(_now=None):
            await self.async_refresh_free_days()

        def _calendar_changed(_event):
            self.hass.async_create_task(self.async_refresh_free_days())

        self._free_day_unsubs.append(
            async_track_state_change_event(
                self.hass,
                self._configured_free_day_calendars(),
                _calendar_changed,
            )
        )
        self._free_day_unsubs.append(
            async_track_time_interval(
                self.hass,
                _refresh,
                FREE_DAY_REFRESH_INTERVAL,
            )
        )
        self._free_day_unsubs.append(
            async_call_later(
                self.hass,
                FREE_DAY_INITIAL_RETRY_SECONDS,
                _refresh,
            )
        )

    def async_stop_free_day_tracking(self) -> None:
        """Remove listeners/timers created for the free-day calendars."""
        for unsub in self._free_day_unsubs:
            try:
                unsub()
            except Exception:
                pass
        self._free_day_unsubs.clear()

    async def _async_update_data(self):
        if not self.enabled:
            self._last_successful_data = None
            return {}

        try:
            data = await self.hass.async_add_executor_job(self.client.get_timetable)
            if not isinstance(data, dict) or not data:
                raise ValueError("Stundenplan-Antwort enthält keine gültigen Daten.")

            data = dict(data)
            # Anchor the portal week badge to the successful timetable fetch,
            # not to later free-day updates or sensor publication timestamps.
            today = dt_util.now().date()
            data["week_reference_date"] = (today - timedelta(days=today.weekday())).isoformat()
            free_days, calendars = await self._async_free_days()
            data["free_days"] = free_days
            data["free_day_calendar"] = (
                FREE_DAY_CALENDAR_ENTITY if FREE_DAY_CALENDAR_ENTITY in calendars else ""
            )
            data["free_day_calendars"] = calendars
            self._last_successful_data = data
            return data
        except Exception as err:
            if self._last_successful_data is not None:
                _LOGGER.warning(
                    "SPH: Stundenplan konnte nicht aktualisiert werden (%s); "
                    "letzte erfolgreich geladene Daten bleiben erhalten.",
                    err,
                )
            raise UpdateFailed(str(err)) from err
