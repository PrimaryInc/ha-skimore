"""Fetch Skimore's public pages."""

from __future__ import annotations

import asyncio

import aiohttp

from .const import BASE_URL


class SkimoreError(Exception):
    """A page could not be fetched."""


class SkimoreClient:
    def __init__(self, session: aiohttp.ClientSession) -> None:
        self._session = session

    async def async_get(self, slug: str, page: str) -> str:
        return await self.async_get_url(f"{BASE_URL}/{slug}/{page}")

    async def async_get_url(self, url: str) -> str:
        try:
            async with self._session.get(
                url,
                headers={"User-Agent": "HomeAssistant-Skimore"},
                timeout=aiohttp.ClientTimeout(total=30),
            ) as response:
                response.raise_for_status()
                return await response.text()
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise SkimoreError(f"{url}: {err}") from err
