"""Polls the selected destinations."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from . import fnugg, notices, parser
from .client import SkimoreClient, SkimoreError
from .const import (
    BASE_URL,
    CONF_DESTINATIONS,
    DESTINATIONS,
    KINDS,
    DOMAIN,
    FNUGG_URL,
    SCAN_INTERVAL,
    SLOW_INTERVAL,
    STRANDA_SHOP_URL,
    STRANDA_STREAMS,
)

_LOGGER = logging.getLogger(__name__)

type SkimoreConfigEntry = ConfigEntry["SkimoreCoordinator"]


class SkimoreCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    config_entry: SkimoreConfigEntry

    def __init__(self, hass: HomeAssistant, entry: SkimoreConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=SCAN_INTERVAL)
        self.slugs: list[str] = entry.options.get(CONF_DESTINATIONS) or entry.data[CONF_DESTINATIONS]
        self.client = SkimoreClient(async_get_clientsession(hass))
        self._slow: dict[str, tuple[datetime, dict[str, Any]]] = {}
        self.data = {}  # entities exist before the first fetch has finished
        # Last seen calendars, kept across restarts so that changes are noticed.
        self._store: Store[dict[str, dict[str, str]]] = Store(hass, 1, f"{DOMAIN}_calendars")
        self._calendars: dict[str, dict[str, str]] | None = None
        self._calendar_lock = asyncio.Lock()

    async def _async_check_changes(self, slug: str, season: dict[str, str]) -> None:
        """Notify when the published hours of an upcoming date have changed."""
        if not season:
            return
        async with self._calendar_lock:
            if self._calendars is None:
                self._calendars = await self._store.async_load() or {}
            old = self._calendars.get(slug, {})
            # Dates missing from this fetch keep their last known hours.
            today = dt_util.now().date()
            merged = {d: h for d, h in {**old, **season}.items() if d >= today.isoformat()}
            if merged == old:
                return
            changes = notices.calendar_changes(old, season, today)
            self._calendars[slug] = merged
            await self._store.async_save(self._calendars)
        if not changes:
            return
        name = DESTINATIONS[slug]
        lines = [f"- {day}: {before} → **{after}**" for day, before, after in changes[:15]]
        if len(changes) > 15:
            lines.append(f"- …and {len(changes) - 15} more dates")
        persistent_notification.async_create(
            self.hass,
            "\n".join(lines),
            title=f"Opening hours changed: {name}",
            notification_id=f"{DOMAIN}_hours_{slug}_{int(dt_util.now().timestamp())}",
        )
        self.hass.bus.async_fire(
            f"{DOMAIN}_hours_changed",
            {"destination": slug, "name": name, "changes": [{"date": d, "from": a, "to": b} for d, a, b in changes]},
        )

    async def _async_slow(self, slug: str) -> dict[str, Any]:
        """Calendar, prices and news: they rarely change."""
        now = datetime.now(timezone.utc)
        cached = self._slow.get(slug)
        if cached and now - cached[0] < SLOW_INTERVAL:
            return cached[1]
        data = dict(cached[1]) if cached else {
            "calendar": [], "prices": {"single": [], "tables": []}, "season": {}, "articles": [], "holiday": {}
        }
        complete = True
        for page, parsers in (
            ("apningstider", {"calendar": parser.parse_hours, "season": parser.parse_season}),
            ("priser", {"prices": parser.parse_prices}),
        ):
            try:
                html = await self.client.async_get(slug, page)
                for key, parse in parsers.items():
                    data[key] = await self.hass.async_add_executor_job(parse, html)
            except SkimoreError as err:
                complete = False
                _LOGGER.debug("Could not update %s: %s", page, err)
        try:
            listing = await self.client.async_get(slug, "nyheter")
            articles, holiday = [], {}
            for path in await self.hass.async_add_executor_job(parser.article_links, listing, slug):
                html = await self.client.async_get_url(f"{BASE_URL}{path}")
                dated = await self.hass.async_add_executor_job(parser.parse_holiday, html)
                if dated:
                    holiday = {**dated, **holiday}  # the newest article comes first and wins
                else:
                    articles.append(await self.hass.async_add_executor_job(parser.parse_article, html))
            data["articles"], data["holiday"] = articles, holiday
        except SkimoreError as err:
            complete = False
            _LOGGER.debug("Could not update news: %s", err)
        await self._async_check_changes(slug, data["season"])
        # After a failure, try again at the next poll rather than in an hour.
        self._slow[slug] = (now if complete else now - SLOW_INTERVAL, data)
        return data

    async def _async_stranda(self) -> dict[str, Any]:
        record = json.loads(await self.client.async_get_url(FNUGG_URL))
        today = dt_util.now().date()
        live = await self.hass.async_add_executor_job(fnugg.parse_resort, record, today)
        if not live["id"]:
            raise SkimoreError("strandafjellet: the Fnugg record was not recognised")
        await self._async_check_changes("strandafjellet", fnugg.parse_season(record, today))
        return {
            **parser.close_when_closed(live),
            "slug": "strandafjellet",
            "buy_url": STRANDA_SHOP_URL,
            "live_url": None,
            "streams": STRANDA_STREAMS,
            "shop_name": "Strandafjellet",
            "source": "fnugg.no",
            "kind": "ski",
            "notices": [],
        }

    async def _async_skimore(self, slug: str) -> dict[str, Any]:
        html = await self.client.async_get(slug, "status")
        live = await self.hass.async_add_executor_job(parser.parse_status, html, slug)
        if live["id"] is None:
            raise SkimoreError(f"{slug}: the status page layout was not recognised")
        slow = await self._async_slow(slug)
        today = dt_util.now().date()
        candidates = [
            {**a, "published": notices.published_date(a["published"], today), "max_age": 150} for a in slow["articles"]
        ] + [
            {**m, "published": notices.published_date(m["time"], today), "max_age": 30} for m in live["messages"]
        ]
        kind = KINDS.get(slug, "ski")
        holiday = slow["holiday"]
        if kind != "ski":
            # Ski articles are shared across the news pages: their hours say nothing about this place.
            holiday = {}
            candidates = [c for c in candidates if notices.about_kind(f"{c['title']} {c['text']}", kind)]
            if not live["open"]:
                # A closed climbing park still lists every course as open.
                live = {**live, "slopes": [], "slope_count": {"open": 0, "total": 0}}
        # A dated holiday list replaces the calendar, so compare notices with the corrected hours.
        season = {**slow["season"], **holiday}
        public = {k: slow[k] for k in ("calendar", "prices")}
        return {
            **parser.close_when_closed(parser.apply_holiday({**live, **public}, holiday, dt_util.now())),
            "kind": kind,
            "notices": notices.select(candidates, season, today),
            "streams": [],
            "shop_name": "Skimore",
            "source": "skimore.no",
        }

    async def _async_one(self, slug: str) -> dict[str, Any] | None:
        """Fetch one destination; on failure keep the previous data, marked stale."""
        try:
            if slug == "strandafjellet":
                live = await self._async_stranda()
            else:
                live = await self._async_skimore(slug)
        except (SkimoreError, ValueError) as err:
            _LOGGER.warning("Could not update %s: %s", slug, err)
            previous = (self.data or {}).get(slug)
            return {**previous, "stale": True} if previous else None
        return {**live, "stale": False, "updated": datetime.now(timezone.utc).isoformat()}

    async def _async_update_data(self) -> dict[str, Any]:
        # All destinations at once, so one slow page does not hold up the others.
        fetched = await asyncio.gather(*(self._async_one(slug) for slug in self.slugs))
        result = {slug: data for slug, data in zip(self.slugs, fetched) if data}
        if not result or all(data["stale"] for data in result.values()):
            raise UpdateFailed("Skimore pages unavailable")
        return result
