# Agent context: hyperhdr-py

## What this is

Python client for **[HyperHDR](https://github.com/awawa-dev/HyperHDR)** ambient lighting. It extends **[hyperion-py](https://github.com/dermotduffy/hyperion-py)** (Dermot Duffy) with HyperHDR-specific behavior and versions **v19–v22+**.

## Install vs import

| | Value |
|---|--------|
| **PyPI package** | `hyperhdr-py-sickkick` |
| **Install** | `pip install hyperhdr-py-sickkick` |
| **Import** | `from hyperhdr import client, const` (and `hyperhdr.stream` for WebSocket helpers) |
| **Optional extras** | `[stream]` → `aiohttp`; `[stream-jpeg]` → `aiohttp` + `Pillow` |

## Repository

- **Canonical remote**: `https://github.com/Shaffer-Softworks/hyperhdr-py` (also redirects from `sickkick/hyperhdr-py`)
- Keep user-facing links (`README`, badges, raw images) consistent with this repo, not older forks.

## Layout

- `hyperhdr/` — library code; `client.py` has JSON API methods (`async_*`).
- `hyperhdr/stream.py` — LED color / gradient WebSocket streaming.
- `examples/stream_leds.py` — streaming example.
- `RELEASING.md` — PyPI release via tags + GitHub Actions.

## Documentation

- **README.md** — quick start, install, streaming / v22 smoothing snippets, pointers to official API docs.
- **HyperHDR JSON API** — https://docs.hyperhdr-project.org/en/json/ (source of truth for request/response shapes).
- Threaded wrapper: `ThreadedHyperHDRClient` (sync-style API, no `async_` prefix).

## Tooling

- **Deps / build**: Poetry (`pyproject.toml`).
- **Tests**: `pytest` (see `[tool.pytest.ini_options]`; coverage threshold in `[tool.coverage.report]`).

## Recent versions

- **Unreleased** — `async_update_config_section`; `async_update_smoothing_config` now writes the full instance config. HyperHDR's `setconfig` treats the payload as the whole config and resets missing sections (LED device to `file`, one LED), see hyperhdr-ha #137.

- **0.2.3** — `async_set_config`, `async_get_smoothing_config`, `async_update_smoothing_config`; legacy `async_set_smoothing` is time-only (HyperHDR v22 schema).
- **0.2.2** — average color via `current-state`/`average-color`; stream auth failure handling.
- **0.2.0** — WebSocket LED streaming module and extras.

Prefer the official JSON docs + `hyperhdr/client.py` for API detail.
