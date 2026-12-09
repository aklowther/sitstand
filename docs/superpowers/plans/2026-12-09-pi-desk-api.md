# Pi Desk API Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Make `desk_server.py` a LAN-reachable, token-protected API on the Pi that LiteLLM can wrap as MCP tools via OpenAPI.

**Architecture:** Add env config, an aiohttp auth middleware, proper status codes and an `/openapi.yaml` route to the existing server; split `main()` into `create_app()` + `main()` so tests can build the app. Deploy with systemd.

**Tech Stack:** Python 3, aiohttp, bleak, pytest, pytest-aiohttp.

**Spec:** `docs/superpowers/specs/2026-12-09-pi-desk-api-design.md`

## Global Constraints
- Env vars: `DESK_HOST` (default `127.0.0.1`), `DESK_PORT` (default `8080`), `DESK_API_TOKEN` (unset = no auth), `DESK_ID` (default `99B319`).
- Auth header: `Authorization: Bearer <token>`; compare with `hmac.compare_digest`.
- Open routes: `GET /`, `GET /openapi.yaml`. Everything under `/api/` requires auth when a token is set.
- Allowed commands: `sit`, `stand`, `up`, `down`, `stop`, `mem3`, `mem4`.

## Review Focus
- Token set but header uses wrong scheme (`Token x`) or empty bearer -> 401.
- Request body not JSON / not an object -> 400, not 500.
- `command` missing -> 400.
- Desk unreachable -> 503 with `needed_connection: true`.
- `DESK_API_TOKEN` set to empty string -> treat as unset (auth off) and log a warning.

---

### Task 1: App factory, env config, auth, status codes, OpenAPI route

**Files:**
- Modify: `desk_server.py` (handlers + `main()`), `desk_control.py` (`DESK_ID` from env)
- Create: `openapi.yaml`, `tests/test_desk_server.py`, `requirements.txt`, `requirements-dev.txt`

**Interfaces:**
- Produces: `create_app(token: str | None) -> web.Application`; `VALID_COMMANDS: frozenset[str]`.
- `/api/status` JSON: `{connected, height, height_mm, height_in, variant}` (mm/in rounded to 1 decimal, null when disconnected).

- [ ] Step 1: Tests (BLE stubbed by monkeypatching `desk_server.ensure_connected` / `send_desk_command`):
  `test_status_requires_token_when_set` (401), `test_status_ok_with_token` (200, keys present),
  `test_wrong_scheme_401`, `test_no_token_configured_allows_api`,
  `test_index_and_openapi_open`, `test_command_unknown_400`, `test_command_bad_json_400`,
  `test_command_missing_400`, `test_command_desk_unreachable_503`, `test_command_ok_200`.
- [ ] Step 2: Run `pytest -q` -> fails (no `create_app`).
- [ ] Step 3: Implement.
- [ ] Step 4: Run `pytest -q` -> all pass.
- [ ] Step 5: Commit.

### Task 2: Deployment artifacts + README

**Files:**
- Create: `deploy/sitstand.service`, `deploy/sitstand.env.example`
- Modify: `README.md` (Raspberry Pi deployment + LiteLLM section)

- [ ] Step 1: systemd unit runs `/opt/sitstand/.venv/bin/python desk_server.py` as user `sitstand` (in `bluetooth` group), `EnvironmentFile=/etc/sitstand/sitstand.env`, `Restart=on-failure`.
- [ ] Step 2: README: clone, venv, token generation (`openssl rand -hex 32`), enable service, curl checks, LiteLLM snippet.
- [ ] Step 3: `systemd-analyze verify` unavailable on macOS; review by eye. Commit.
