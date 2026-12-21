"""Stadtgymnasium Frankfurt school profile."""

from __future__ import annotations

import asyncio
from html.parser import HTMLParser
import logging
import re

import requests

from ..base import SchoolProfile

KOLLEGIUM_URL = "https://stadtgymnasium-frankfurt.de/kollegium/"
_CACHE_KEY = "sph_sgf_kollegium"
_LOGGER = logging.getLogger(__name__)
_NAME = re.compile(r"([^,()]+),\s*([^,()]+?)\s*\(([^\W_]+)\)")
_TITLE = re.compile(r"\s+((?:(?:Prof\.|Dr\.)\s*)+)$")


class _DirectoryParser(HTMLParser):
    """Read the school's FAQ accordion name fields, not its contact details."""

    def __init__(self):
        super().__init__()
        self.fields: list[str] = []
        self._depth = 0
        self._parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag != "span":
            return
        if self._depth:
            self._depth += 1
        elif "uael-question-span" in (dict(attrs).get("class") or "").split():
            self._depth = 1
            self._parts = []

    def handle_endtag(self, tag):
        if tag == "span" and self._depth:
            self._depth -= 1
            if not self._depth:
                self.fields.append(" ".join("".join(self._parts).split()))

    def handle_data(self, data):
        if self._depth:
            self._parts.append(data)


def parse_teacher_directory(html: str) -> dict[str, str]:
    """Convert the published 'surname, given name (code)' fields to names."""
    parser = _DirectoryParser()
    parser.feed(html)
    parser.close()
    teachers: dict[str, str] = {}
    ambiguous: set[str] = set()
    for field in parser.fields:
        match = _NAME.fullmatch(field)
        if not match:
            continue
        surname, given, code = (part.strip() for part in match.groups())
        title = _TITLE.search(surname)
        if title:
            surname = surname[:title.start()].strip()
            given = f"{title.group(1).strip()} {given}"
        key = code.casefold()
        name = f"{given} {surname}"
        if key in teachers and teachers[key] != name:
            ambiguous.add(key)
        teachers[key] = name
    return {key: name for key, name in teachers.items() if key not in ambiguous}


def fetch_teacher_directory() -> dict[str, str]:
    """Fetch the public directory without using any SPH account credentials."""
    response = requests.get(KOLLEGIUM_URL, timeout=(5, 10))
    response.raise_for_status()
    response.encoding = "utf-8"
    teachers = parse_teacher_directory(response.text)
    if not teachers:
        raise ValueError("Keine Lehrerkürzel auf der Kollegiumsseite gefunden")
    return teachers


class SGFProfile(SchoolProfile):
    """Resolve the school's published teacher and subject abbreviations."""

    id = "sgf"
    name = "Stadtgymnasium Frankfurt"
    description = "Schulprofil für das Stadtgymnasium Frankfurt."
    frontend_module = "lovelace.js"
    teacher_entity = "sensor.sgf_kollegium"
    teacher_attribute = "lehrer"
    description_teacher_labels = ("lehrer", "lehrkraft", "verantwortlich")

    subject_names = {
        "KL": "Klassenlehrer",
        "SPA": "Spanisch",
        "SPO": "Sport",
        "ETHI": "Ethik",
        "POWI": "Politik und Wirtschaft",
        "DAZ": "Deutsch als Zweitsprache",
        "GEO": "Geographie",
        "LRS": "Lese-Rechtschreibe-Schwäche",
        # The core already expands LRS before the profile sees timetable data.
        "Lese-Rechtschreib-Schwäche": "Lese-Rechtschreibe-Schwäche",
    }

    async def async_initialize(self, hass) -> None:
        """Load the directory once per HA runtime, shared between children."""
        cache = hass.data.setdefault(_CACHE_KEY, {})
        lock = cache.setdefault("lock", asyncio.Lock())
        async with lock:
            if "teachers" in cache:
                return
            try:
                cache["teachers"] = await hass.async_add_executor_job(
                    fetch_teacher_directory
                )
            except (requests.RequestException, ValueError) as err:
                _LOGGER.warning("SGF-Kollegium konnte nicht geladen werden: %s", err)

    def teacher_map(self, hass) -> dict:
        """Return downloaded names with optional local HA sensor overrides."""
        if hass is None:
            return {}
        mapping = dict(hass.data.get(_CACHE_KEY, {}).get("teachers", {}))
        for key, value in super().teacher_map(hass).items():
            if isinstance(value, str) and value.strip():
                mapping[str(key).strip().casefold()] = value
        return mapping


PROFILE = SGFProfile()
