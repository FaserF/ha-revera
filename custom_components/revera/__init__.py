"""Integration setup, services, and companion webhook registration for Revera Media Hub."""

from __future__ import annotations

from aiohttp import web
from homeassistant.components import webhook
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import ReveraApiClient
from .const import (
    CONF_API_KEY,
    CONF_HOST,
    CONF_MODE,
    CONF_PORT,
    CONF_WEBHOOK_ID,
    DOMAIN,
    MODE_COMPANION,
    PLATFORMS,
)
from .coordinator import ReveraCoordinator


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Revera Media Hub from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    mode = str(entry.data.get(CONF_MODE) or "addon")

    client: ReveraApiClient | None = None
    if mode != MODE_COMPANION:
        client = ReveraApiClient(
            str(entry.data[CONF_HOST]),
            int(entry.data[CONF_PORT]),
            async_get_clientsession(hass),
            api_key=str(entry.data.get(CONF_API_KEY) or ""),
        )

    coordinator = ReveraCoordinator(hass, client, entry)
    await coordinator.async_config_entry_first_refresh()
    coordinator.start_ws_listener()
    hass.data[DOMAIN][entry.entry_id] = coordinator

    if mode == MODE_COMPANION and entry.data.get(CONF_WEBHOOK_ID):
        wid = str(entry.data[CONF_WEBHOOK_ID])

        async def _handle_webhook(
            _hass: HomeAssistant, _webhook_id: str, request: web.Request
        ) -> web.Response:
            try:
                body = await request.json()
            except ValueError:
                return web.json_response({"error": "invalid json"}, status=400)
            res = coordinator.handle_companion_webhook(body if isinstance(body, dict) else {})
            return web.json_response(res)

        webhook.async_register(hass, DOMAIN, "Revera Companion", wid, _handle_webhook)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    async def _svc_play_uri(call: ServiceCall) -> None:
        uri = str(call.data["uri"])
        for coord in hass.data[DOMAIN].values():
            if isinstance(coord, ReveraCoordinator) and coord.client:
                await coord.client.send_command("play", uri=uri)

    async def _svc_install_extension(call: ServiceCall) -> None:
        ext_id = call.data.get("extension_id")
        url = call.data.get("url")
        for coord in hass.data[DOMAIN].values():
            if isinstance(coord, ReveraCoordinator) and coord.client:
                await coord.client.install_extension(ext_id=ext_id, url=url)

    hass.services.async_register(DOMAIN, "play_uri", _svc_play_uri)
    hass.services.async_register(DOMAIN, "install_extension", _svc_install_extension)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a Revera Media Hub config entry."""
    coordinator: ReveraCoordinator = hass.data[DOMAIN][entry.entry_id]
    await coordinator.stop_ws_listener()
    if entry.data.get(CONF_MODE) == MODE_COMPANION and entry.data.get(CONF_WEBHOOK_ID):
        webhook.async_unregister(hass, str(entry.data[CONF_WEBHOOK_ID]))
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
    return bool(unload_ok)
