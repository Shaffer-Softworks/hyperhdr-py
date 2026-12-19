"""Tests for v22 config get/set and smoothing helpers."""
from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

import pytest

from hyperhdr import const
from hyperhdr.client import HyperHDRClient


@pytest.mark.asyncio
async def test_send_set_smoothing_time_only_rpc() -> None:
    """Legacy smoothing RPC must only send subcommand + time."""
    client = HyperHDRClient("127.0.0.1")
    sent: list[dict[str, Any]] = []

    async def capture(data: dict[str, Any]) -> bool:
        sent.append(data)
        return True

    client._async_send_json = AsyncMock(side_effect=capture)  # type: ignore[method-assign]

    assert await client.async_send_set_smoothing(time=150) is True
    assert sent[0][const.KEY_COMMAND] == const.KEY_SMOOTHING
    assert sent[0][const.KEY_SUBCOMMAND] == const.KEY_SMOOTHING_SUBCOMMAND_ALL
    assert sent[0][const.KEY_SMOOTHING_TIME] == 150
    assert "smoothingType" not in sent[0]
    assert "decay" not in sent[0]


@pytest.mark.asyncio
async def test_send_set_config_requires_config() -> None:
    """setconfig must include a config fragment."""
    client = HyperHDRClient("127.0.0.1")
    with pytest.raises(ValueError, match="config"):
        await client.async_send_set_config()


@pytest.mark.asyncio
async def test_send_set_config_payload() -> None:
    """setconfig wraps fragment under config/setconfig."""
    client = HyperHDRClient("127.0.0.1")
    sent: list[dict[str, Any]] = []

    async def capture(data: dict[str, Any]) -> bool:
        sent.append(data)
        return True

    client._async_send_json = AsyncMock(side_effect=capture)  # type: ignore[method-assign]

    fragment = {"smoothing": {"type": "HybridRgbInterpolator", "time_ms": 150}}
    assert await client.async_send_set_config(config=fragment) is True
    assert sent[0][const.KEY_COMMAND] == const.KEY_CONFIG
    assert sent[0][const.KEY_SUBCOMMAND] == const.KEY_SET_CONFIG
    assert sent[0][const.KEY_CONFIG] == fragment


@pytest.mark.asyncio
async def test_get_smoothing_config_caches() -> None:
    """get_smoothing_config reads info.smoothing and caches it."""
    client = HyperHDRClient("127.0.0.1")
    smooth = {
        "antiFlickeringFilter": True,
        "continuousOutput": True,
        "type": "HybridRgbInterpolator",
        "time_ms": 150,
        "updateFrequency": 50,
        "damping": 26,
        "stiffness": 150,
        "smoothingFactor": 0,
        "enable": True,
    }

    async def fake_get_config() -> dict[str, Any]:
        return {
            const.KEY_SUCCESS: True,
            const.KEY_COMMAND: f"{const.KEY_CONFIG}-{const.KEY_GET_CONFIG}",
            const.KEY_INFO: {const.KEY_SMOOTHING: smooth},
        }

    client.async_get_config = AsyncMock(side_effect=fake_get_config)  # type: ignore[method-assign]

    result = await client.async_get_smoothing_config()
    assert result == smooth
    assert client.smoothing == smooth


def _full_config(smoothing: dict[str, Any]) -> dict[str, Any]:
    """A trimmed but complete-looking instance config."""
    return {
        "device": {"type": "ddp", "host": "10.0.0.5", "port": 4048},
        "leds": [{"hmin": 0, "hmax": 0.1, "vmin": 0, "vmax": 0.08}] * 3,
        "color": {"imageToLedMappingType": "multicolor_mean"},
        "automaticToneMapping": {"enable": False, "tone_mapping_mode": 1},
        const.KEY_SMOOTHING: smoothing,
    }


def _get_config_response(info: dict[str, Any]) -> dict[str, Any]:
    return {
        const.KEY_SUCCESS: True,
        const.KEY_COMMAND: f"{const.KEY_CONFIG}-{const.KEY_GET_CONFIG}",
        const.KEY_INFO: info,
    }


def _set_ok() -> dict[str, Any]:
    return {
        const.KEY_SUCCESS: True,
        const.KEY_COMMAND: f"{const.KEY_CONFIG}-{const.KEY_SET_CONFIG}",
    }


@pytest.mark.asyncio
async def test_update_smoothing_config_merge_patch() -> None:
    """update_smoothing_config merges fields and writes the full config back."""
    client = HyperHDRClient("127.0.0.1")
    current = {
        "antiFlickeringFilter": True,
        "continuousOutput": True,
        "type": "HybridRgbInterpolator",
        "time_ms": 150,
        "updateFrequency": 50,
        "damping": 26,
        "stiffness": 150,
        "smoothingFactor": 0,
        "enable": True,
        "y_limit": 0.03,
    }
    full = _full_config(current)
    set_calls: list[dict[str, Any]] = []

    async def fake_set_config(**kwargs: Any) -> dict[str, Any]:
        set_calls.append(kwargs)
        return _set_ok()

    async def fake_get_smoothing() -> dict[str, Any]:
        patched = dict(current)
        patched["antiFlickeringFilter"] = False
        client._update_smoothing(patched)
        return patched

    client.async_get_config = AsyncMock(  # type: ignore[method-assign]
        return_value=_get_config_response(full)
    )
    client.async_set_config = AsyncMock(side_effect=fake_set_config)  # type: ignore[method-assign]
    client.async_get_smoothing_config = AsyncMock(  # type: ignore[method-assign]
        side_effect=fake_get_smoothing
    )

    result = await client.async_update_smoothing_config(antiFlickeringFilter=False)
    assert result is not None
    assert result["antiFlickeringFilter"] is False
    sent = set_calls[0]["config"]
    assert sent["smoothing"]["antiFlickeringFilter"] is False
    assert sent["smoothing"]["type"] == "HybridRgbInterpolator"
    assert sent["smoothing"]["time_ms"] == 150
    # Every other section goes back unchanged (#137 in hyperhdr-ha).
    for key in ("device", "leds", "color", "automaticToneMapping"):
        assert sent[key] == full[key]
    # The caller's copy is not mutated.
    assert full["smoothing"]["antiFlickeringFilter"] is True


@pytest.mark.asyncio
async def test_update_smoothing_config_refuses_partial_config() -> None:
    """No write when getconfig does not return a full instance config."""
    client = HyperHDRClient("127.0.0.1")
    client.async_get_config = AsyncMock(  # type: ignore[method-assign]
        return_value=_get_config_response({const.KEY_SMOOTHING: {"time_ms": 150}})
    )
    client.async_set_config = AsyncMock(return_value=_set_ok())  # type: ignore[method-assign]

    assert await client.async_update_smoothing_config(time_ms=200) is None
    client.async_set_config.assert_not_called()


@pytest.mark.asyncio
async def test_update_smoothing_config_getconfig_fails() -> None:
    """No write when getconfig fails (e.g. no admin auth)."""
    client = HyperHDRClient("127.0.0.1")
    client.async_get_config = AsyncMock(  # type: ignore[method-assign]
        return_value={const.KEY_SUCCESS: False, "error": "No Authorization"}
    )
    client.async_set_config = AsyncMock(return_value=_set_ok())  # type: ignore[method-assign]

    assert await client.async_update_smoothing_config(time_ms=200) is None
    client.async_set_config.assert_not_called()


@pytest.mark.asyncio
async def test_update_config_section_sends_full_config() -> None:
    """update_config_section replaces one section and keeps the rest."""
    client = HyperHDRClient("127.0.0.1")
    full = _full_config({"time_ms": 150})
    client.async_get_config = AsyncMock(  # type: ignore[method-assign]
        return_value=_get_config_response(full)
    )
    client.async_set_config = AsyncMock(return_value=_set_ok())  # type: ignore[method-assign]

    atm = {"enable": True, "tone_mapping_mode": 1}
    written = await client.async_update_config_section("automaticToneMapping", atm)

    assert written is not None
    sent = client.async_set_config.call_args.kwargs["config"]
    assert sent["automaticToneMapping"] == atm
    assert sent["device"] == full["device"]
    assert sent["leds"] == full["leds"]
    assert sent["smoothing"] == full["smoothing"]
    assert set(sent) == set(full)


@pytest.mark.asyncio
async def test_update_config_section_set_fails() -> None:
    """A rejected setconfig returns None."""
    client = HyperHDRClient("127.0.0.1")
    client.async_get_config = AsyncMock(  # type: ignore[method-assign]
        return_value=_get_config_response(_full_config({}))
    )
    client.async_set_config = AsyncMock(  # type: ignore[method-assign]
        return_value={const.KEY_SUCCESS: False, "error": "Save settings failed"}
    )
    assert await client.async_update_config_section("smoothing", {}) is None


@pytest.mark.asyncio
async def test_update_config_section_rejects_partial_current_config() -> None:
    """A partial current_config is never written back."""
    client = HyperHDRClient("127.0.0.1")
    client.async_set_config = AsyncMock(return_value=_set_ok())  # type: ignore[method-assign]
    assert (
        await client.async_update_config_section(
            "smoothing", {}, current_config={"smoothing": {}}
        )
        is None
    )
    client.async_set_config.assert_not_called()
