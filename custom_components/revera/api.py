"""Async HTTP client for Revera Media Hub Add-on API."""

from __future__ import annotations

from typing import Any

import aiohttp
from homeassistant.exceptions import HomeAssistantError


class ReveraCannotConnect(HomeAssistantError):
    """Raised when the Media Hub add-on cannot be reached."""


class ReveraAuthError(HomeAssistantError):
    """Raised when the Media Hub API rejects authentication."""


class ReveraApiClient:
    """Async REST client wrapping Media Hub endpoints."""

    def __init__(
        self,
        host: str,
        port: int,
        session: aiohttp.ClientSession,
        api_key: str = "",
    ) -> None:
        self.base_url = f"http://{host}:{port}"
        self.api_key = api_key
        self._session = session

    def _headers(self) -> dict[str, str]:
        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self.api_key:
            headers["X-Auth-Token"] = self.api_key
        return headers

    async def _request(
        self,
        method: str,
        path: str,
        *,
        json_body: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            async with self._session.request(
                method,
                url,
                json=json_body,
                params=params,
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status in (401, 403):
                    raise ReveraAuthError(f"Authentication failed ({resp.status})")
                if resp.status >= 400:
                    txt = await resp.text()
                    raise ReveraCannotConnect(f"HTTP {resp.status}: {txt[:200]}")
                data = await resp.json()
                return data if isinstance(data, dict) else {}
        except (aiohttp.ClientError, TimeoutError) as exc:
            raise ReveraCannotConnect(str(exc)) from exc

    async def get_status(self) -> dict[str, Any]:
        return await self._request("GET", "/api/v1/status")

    async def get_playback_state(self) -> dict[str, Any]:
        return await self._request("GET", "/api/v1/playback/state")

    async def send_command(self, action: str, **kwargs: Any) -> dict[str, Any]:
        payload = {"action": action, **{k: v for k, v in kwargs.items() if v is not None}}
        return await self._request("POST", "/api/v1/playback/command", json_body=payload)

    async def list_extensions(self) -> dict[str, Any]:
        return await self._request("GET", "/api/v1/extensions")

    async def install_extension(
        self, *, ext_id: str | None = None, url: str | None = None
    ) -> dict[str, Any]:
        return await self._request(
            "POST", "/api/v1/extensions/install", json_body={"id": ext_id, "url": url}
        )

    async def get_library(self, section: str = "playlists") -> dict[str, Any]:
        return await self._request("GET", "/api/v1/library", params={"section": section})

    async def search(self, query: str, limit: int = 20) -> dict[str, Any]:
        return await self._request("GET", "/api/v1/search", params={"q": query, "limit": limit})

    async def get_cast_devices(self) -> list[dict[str, Any]]:
        res = await self._request("GET", "/api/v1/cast/devices")
        return list(res.get("devices") or [])

    async def get_pass_qr(self) -> dict[str, Any]:
        return await self._request("GET", "/api/v1/pass/qr")

    def stream_url(self, fmt: str = "flac") -> str:
        tok = f"&token={self.api_key}" if self.api_key else ""
        return f"{self.base_url}/api/v1/audio/stream?fmt={fmt}{tok}"
