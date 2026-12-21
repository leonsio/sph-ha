"""Shared, persistent KFG teacher directory from the official school website."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import logging
import re

_LOGGER = logging.getLogger(__name__)
KOLLEGIUM_URL = "https://www.kaiserin-friedrich.de/schule/kollegium/"
DATA_KEY = "sph.kfg_kollegium"
UPDATE_INTERVAL = timedelta(hours=24)
RETRY_INTERVAL = timedelta(hours=1)
_ABBREVIATION = re.compile(r"[A-ZÄÖÜẞ]{1,4}")
_HEADERS = {"lehrer und lehrerinnen", "lehrer", "lehrerin", "name"}


def parse_kollegium(body: bytes) -> dict[str, str]:
    """Parse the same abbreviation/name table as kfg-vertretungsplan."""
    from bs4 import BeautifulSoup

    try:
        body = body.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass  # BeautifulSoup detects legacy encodings from the original bytes.
    soup = BeautifulSoup(body, "html.parser")
    mapping = {}
    for table in soup.find_all("table"):
        for row in table.find_all("tr"):
            cells = row.find_all(["td", "th"])
            if len(cells) < 2:
                continue
            code = cells[0].get_text(" ", strip=True).upper()
            name = cells[1].get_text(" ", strip=True)
            if _ABBREVIATION.fullmatch(code) and name and name.casefold() not in _HEADERS:
                mapping[code] = name
    return dict(sorted(mapping.items()))


def _valid_mapping(value) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {
        code: name
        for code, name in value.items()
        if isinstance(code, str) and _ABBREVIATION.fullmatch(code)
        and isinstance(name, str) and name.strip()
    }


class KollegiumDirectory:
    """One directory per Home Assistant instance, shared by all KFG entries."""

    def __init__(self, hass, store, session, track_interval):
        self.hass = hass
        self.store = store
        self.session = session
        self.track_interval = track_interval
        self.mapping: dict[str, str] = {}
        self.updated: datetime | None = None
        self._last_attempt: datetime | None = None
        self._loaded = False
        self._lock = asyncio.Lock()
        self._listeners = set()
        self._unsub = None

    async def async_subscribe(self, listener):
        """Load the cache and refresh, then subscribe until entry unload."""
        async with self._lock:
            if not self._loaded:
                await self._async_load_cache()
                self._loaded = True
            await self._async_refresh()
            self._listeners.add(listener)
            if self._unsub is None:
                self._unsub = self.track_interval(
                    self.hass, self._async_poll, RETRY_INTERVAL
                )

        def unsubscribe():
            self._listeners.discard(listener)
            if not self._listeners and self._unsub is not None:
                self._unsub()
                self._unsub = None

        return unsubscribe

    async def _async_load_cache(self):
        try:
            cached = await self.store.async_load()
            if isinstance(cached, dict):
                self.mapping = _valid_mapping(cached.get("lehrer"))
                if self.mapping and cached.get("aktualisiert"):
                    timestamp = datetime.fromisoformat(cached["aktualisiert"])
                    if timestamp.tzinfo is not None:
                        self.updated = timestamp
        except Exception as err:
            _LOGGER.warning("KFG Kollegium cache could not be loaded: %s", err)

    async def _async_poll(self, _now):
        async with self._lock:
            if self._listeners:
                await self._async_refresh()

    async def _async_refresh(self):
        now = datetime.now(timezone.utc)
        if self.updated is not None and now - self.updated < UPDATE_INTERVAL:
            return
        if self._last_attempt is not None and now - self._last_attempt < RETRY_INTERVAL:
            return
        self._last_attempt = now
        try:
            async with self.session.get(
                KOLLEGIUM_URL,
                timeout=20,
                headers={"User-Agent": "HomeAssistant-SPH/1.0"},
            ) as response:
                response.raise_for_status()
                body = await response.read()
            mapping = await self.hass.async_add_executor_job(parse_kollegium, body)
            if not mapping:
                raise ValueError("No teacher mappings found")
        except Exception as err:
            _LOGGER.warning("KFG Kollegium update failed; keeping cached mapping: %s", err)
            return

        changed = mapping != self.mapping
        self.mapping = mapping
        self.updated = datetime.now(timezone.utc)
        try:
            await self.store.async_save({
                "lehrer": mapping,
                "aktualisiert": self.updated.isoformat(),
            })
        except Exception as err:
            _LOGGER.warning("KFG Kollegium cache could not be saved: %s", err)
        if changed:
            for listener in tuple(self._listeners):
                listener()


async def async_subscribe(hass, listener):
    """Create the profile-owned directory lazily; no HA imports at discovery."""
    from homeassistant.helpers.aiohttp_client import async_get_clientsession
    from homeassistant.helpers.event import async_track_time_interval
    from homeassistant.helpers.storage import Store

    directory = hass.data.get(DATA_KEY)
    if directory is None:
        directory = hass.data[DATA_KEY] = KollegiumDirectory(
            hass, Store(hass, 1, DATA_KEY), async_get_clientsession(hass),
            async_track_time_interval,
        )
    return await directory.async_subscribe(listener)
