# Pi-hosted desk API for agents — design

## Intent
Let AI agents raise/lower the standing desk. Agents reach it through the user's
authenticated LiteLLM gateway (MCP). The desk is driven over BLE from the
Raspberry Pi `raspbian2`, which sits in range of the desk.

## Goals
- `desk_server.py` runs on the Pi as a systemd service, reachable on the LAN.
- Its REST API is protected by a bearer token.
- LiteLLM exposes the API to agents as MCP tools generated from an OpenAPI spec
  served by the app (`/openapi.yaml`).
- nginx fronts it as `sitstand.internal.lowther.me` (handled by the docker-compose session).

## Non-goals
- Containerizing (rejected: host BLE/D-Bus access makes it awkward).
- A separate MCP server process (rejected: LiteLLM can wrap the REST API).
- Schedules, cooldowns, autonomous movement policies.

## Approaches considered
- A. Standalone MCP server: one process, but duplicates desk_server and loses the dashboard.
- B. MCP shim in front of desk_server: two processes.
- C. MCP inside desk_server: aiohttp/ASGI mismatch.
- **Chosen:** none of the above. Harden desk_server's existing REST API and let
  LiteLLM turn its OpenAPI spec into MCP tools. Fewest moving parts; dashboard kept.

## Changes
1. Env config: `DESK_HOST` (default 127.0.0.1), `DESK_PORT` (8080),
   `DESK_API_TOKEN` (unset = auth disabled, for local use), `DESK_ID`.
2. Auth middleware on `/api/*`: `Authorization: Bearer <token>`, constant-time
   compare, 401 otherwise. `/` and `/openapi.yaml` stay open.
3. Status codes: 400 for invalid JSON/unknown command, 503 when the desk can't
   be reached, 500 on command failure. Body keeps `success`/`error`.
4. `/api/status` adds `height_mm` and `height_in` (keeps `height` for the dashboard).
5. `openapi.yaml` describing status + command (+ activity), served at `/openapi.yaml`.
6. Deploy: `requirements.txt`, `deploy/sitstand.service`,
   `deploy/sitstand.env.example`, README Pi section with LiteLLM snippet.
7. Tests (pytest + aiohttp test client) for auth, validation, status shape,
   with the BLE layer stubbed.

## Left to the builder
Exact OpenAPI wording; README layout.
