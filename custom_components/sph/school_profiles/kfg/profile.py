"""Kaiserin-Friedrich-Gymnasium school profile."""

from __future__ import annotations

import re
from typing import Any

from ...api.subjects import subject_name
from ..base import SchoolProfile
from .kollegium import DATA_KEY, async_subscribe


_EPOCH_MARKER = re.compile(r"\s*\(\s*epo\d+\s*\)", re.IGNORECASE)


class KFGProfile(SchoolProfile):
    """School-specific data and behaviour required by the KFG."""

    id = "kfg"
    name = "Kaiserin-Friedrich-Gymnasium Bad Homburg"
    description = "Schulprofil für das Kaiserin-Friedrich-Gymnasium Bad Homburg."
    frontend_module = "lovelace.js"

    week_badges = ("A", "B")
    unbadged_fallback = True
    hide_week_badges = True
    grid_week_heading = True
    advance_week_after_friday = True

    teacher_entity = "sensor.kfg_kollegium"
    teacher_attribute = "lehrer"
    description_teacher_labels = ("lehrer", "lehrkraft", "verantwortlich")

    substitution_labels = {
        "Betr": "Betreuung",
        "Vertr": "Vertretung",
        "Entf": "Entfall",
        "Taus": "Tausch",
        "Freis": "Freistunde",
        "Raum": "Raumänderung",
        "Statt-Vertretung": "Statt-Vertretung",
        "Paus": "Pausenaufsicht",
        "SES": "Sonderunterricht",
        "Vtr. ohne Lehrer": "Vertretung ohne Lehrer",
    }

    substitution_news = True

    @property
    def state_entities(self) -> tuple[str, ...]:
        """Republish KFG profile data when its teacher directory changes."""
        return (self.teacher_entity,)

    async def async_subscribe(self, hass, on_change):
        """Start the shared online teacher directory for this entry."""
        return await async_subscribe(hass, on_change)

    def teacher_map(self, hass) -> dict:
        if hass is not None:
            directory = getattr(hass, "data", {}).get(DATA_KEY)
            if directory is not None and directory.mapping:
                return directory.mapping
        # Preserve compatibility with an existing legacy sensor when no
        # website data (live or cached) is available yet.
        return super().teacher_map(hass)

    def resolve_subject(self, value: Any) -> Any:
        """Normalize KFG epoch markers and expand the remaining subject code."""
        if not isinstance(value, str) or not value.strip():
            return value

        raw = value.strip()
        cleaned = _EPOCH_MARKER.sub(" ", raw)
        cleaned = " ".join(cleaned.split())
        if cleaned != raw:
            cleaned = subject_name(cleaned)

        return super().resolve_subject(cleaned)


PROFILE = KFGProfile()
