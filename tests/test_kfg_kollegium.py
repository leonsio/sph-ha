"""Regression coverage for the KFG online teacher directory."""

import asyncio
from datetime import datetime, timedelta, timezone
from importlib.util import find_spec
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock

from test_school_profiles import KFGProfile
from custom_components.sph.school_profiles.kfg.kollegium import (
    DATA_KEY, KOLLEGIUM_URL, KollegiumDirectory, parse_kollegium,
)


class KollegiumParserTest(unittest.TestCase):
    @unittest.skipUnless(find_spec("bs4"), "beautifulsoup4 not installed")
    def test_extracts_only_valid_rows_and_preserves_umlauts(self):
        html = """
        <table><tr><th>Kürzel</th><th>Name</th></tr>
        <tr><td>ab</td><td>Frau Beispiel</td></tr>
        <tr><td>BÄR</td><td>Herr <b>Muster</b></td></tr>
        <tr><td>123</td><td>Ignored</td></tr>
        <tr><td>XY</td><td>Lehrer</td></tr></table>
        """
        self.assertEqual(parse_kollegium(html.encode("utf-8")), {
            "AB": "Frau Beispiel", "BÄR": "Herr Muster",
        })
        self.assertEqual(parse_kollegium(b"<html>not a directory</html>"), {})


class KollegiumDirectoryTest(unittest.IsolatedAsyncioTestCase):
    def make_directory(self, cached=None, mapping=None):
        store = SimpleNamespace(async_load=AsyncMock(return_value=cached), async_save=AsyncMock())
        response = SimpleNamespace(raise_for_status=Mock(), read=AsyncMock(return_value=b"html"))
        context = AsyncMock()
        context.__aenter__.return_value = response
        session = SimpleNamespace(get=Mock(return_value=context))
        hass = SimpleNamespace(
            data={}, states={}, async_add_executor_job=AsyncMock(return_value=mapping or {}),
        )
        track = Mock(return_value=Mock())
        directory = KollegiumDirectory(hass, store, session, track)
        hass.data[DATA_KEY] = directory
        return directory, response

    async def test_initial_fetch_shared_by_entries_and_saved(self):
        directory, _ = self.make_directory(mapping={"AB": "Frau Beispiel"})
        first, second = Mock(), Mock()
        stop_first, stop_second = await asyncio.gather(
            directory.async_subscribe(first), directory.async_subscribe(second)
        )
        directory.session.get.assert_called_once()
        self.assertEqual(directory.session.get.call_args.args[0], KOLLEGIUM_URL)
        directory.store.async_save.assert_awaited_once()
        self.assertEqual(directory.store.async_save.call_args.args[0]["lehrer"], directory.mapping)
        self.assertEqual(KFGProfile().resolve_teacher("ab", directory.hass), "Frau Beispiel")
        self.assertEqual(KFGProfile().resolve_teacher("UNKNOWN", directory.hass), "UNKNOWN")
        directory.track_interval.assert_called_once()
        stop_first()
        directory.track_interval.return_value.assert_not_called()
        stop_second()
        directory.track_interval.return_value.assert_called_once()

    async def test_restart_with_stale_cache_survives_http_failure_and_empty_html(self):
        cached = {"lehrer": {"AB": "Frau Beispiel"},
                  "aktualisiert": (datetime.now(timezone.utc) - timedelta(days=2)).isoformat()}
        directory, response = self.make_directory(cached=cached)
        response.raise_for_status.side_effect = TimeoutError()
        listener = Mock()
        await directory.async_subscribe(listener)
        self.assertEqual(directory.mapping, cached["lehrer"])
        directory.store.async_save.assert_not_awaited()
        response.raise_for_status.side_effect = None
        directory._last_attempt -= timedelta(hours=2)
        await directory._async_poll(None)
        self.assertEqual(directory.mapping, cached["lehrer"])
        directory.store.async_save.assert_not_awaited()
        listener.assert_not_called()
        directory.hass.async_add_executor_job.return_value = {"AB": "Herr Muster"}
        directory._last_attempt -= timedelta(hours=2)
        await directory._async_poll(None)
        self.assertEqual(directory.mapping, {"AB": "Herr Muster"})
        listener.assert_called_once()
        directory.store.async_save.assert_awaited_once()

    async def test_first_start_without_cache_or_network_leaves_codes_intact(self):
        directory, response = self.make_directory()
        response.raise_for_status.side_effect = TimeoutError()
        await directory.async_subscribe(Mock())
        self.assertEqual(KFGProfile().resolve_teacher("AB", directory.hass), "AB")
        directory.store.async_save.assert_not_awaited()

    async def test_fresh_cache_does_not_trigger_network_request(self):
        cached = {"lehrer": {"AB": "Frau Beispiel"},
                  "aktualisiert": datetime.now(timezone.utc).isoformat()}
        directory, _ = self.make_directory(cached=cached)
        await directory.async_subscribe(Mock())
        directory.session.get.assert_not_called()
        self.assertEqual(directory.mapping, cached["lehrer"])
