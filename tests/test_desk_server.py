"""Tests for the desk_server HTTP API. The BLE layer is stubbed out."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import desk_server  # noqa: E402

TOKEN = "s3cret-token"
AUTH = {"Authorization": f"Bearer {TOKEN}"}


@pytest.fixture
def desk(monkeypatch):
    """Fake desk: records commands, connection result is controllable."""
    state = {"reachable": True, "sent": [], "send_ok": True}

    async def fake_ensure_connected():
        return state["reachable"]

    async def fake_send(cmd):
        state["sent"].append(cmd)
        return state["send_ok"]

    async def fake_mem(slot):
        state["sent"].append(f"mem{slot}")
        return state["send_ok"]

    monkeypatch.setattr(desk_server, "ensure_connected", fake_ensure_connected)
    monkeypatch.setattr(desk_server, "send_desk_command", fake_send)
    monkeypatch.setattr(desk_server, "send_memory_command", fake_mem)
    monkeypatch.setattr(desk_server, "connected", True)
    monkeypatch.setattr(desk_server, "current_height", 1016.0)
    return state


@pytest.fixture
async def client(aiohttp_client, desk):
    return await aiohttp_client(desk_server.create_app(TOKEN))


@pytest.fixture
async def open_client(aiohttp_client, desk):
    return await aiohttp_client(desk_server.create_app(None))


async def test_status_requires_token_when_set(client):
    resp = await client.get("/api/status")
    assert resp.status == 401


async def test_wrong_token_401(client):
    resp = await client.get("/api/status", headers={"Authorization": "Bearer nope"})
    assert resp.status == 401


async def test_wrong_scheme_401(client):
    resp = await client.get("/api/status", headers={"Authorization": f"Token {TOKEN}"})
    assert resp.status == 401


async def test_all_api_routes_protected(client):
    for method, path in [("GET", "/api/activity"), ("POST", "/api/connect"),
                         ("POST", "/api/disconnect"), ("POST", "/api/command")]:
        resp = await client.request(method, path)
        assert resp.status == 401, path


async def test_status_ok_with_token(client):
    resp = await client.get("/api/status", headers=AUTH)
    assert resp.status == 200
    data = await resp.json()
    assert data["connected"] is True
    assert data["height"] == 1016.0
    assert data["height_mm"] == 1016.0
    assert data["height_in"] == 40.0
    assert "variant" in data


async def test_no_token_configured_allows_api(open_client):
    resp = await open_client.get("/api/status")
    assert resp.status == 200


async def test_index_and_openapi_open(client):
    resp = await client.get("/")
    assert resp.status == 200
    resp = await client.get("/openapi.yaml")
    assert resp.status == 200
    body = await resp.text()
    assert "openapi: 3" in body
    assert "/api/command" in body


async def test_command_ok_200(client, desk):
    resp = await client.post("/api/command", json={"command": "stand"}, headers=AUTH)
    assert resp.status == 200
    assert (await resp.json())["success"] is True
    assert desk["sent"] == ["stand"]


async def test_memory_command(client, desk):
    resp = await client.post("/api/command", json={"command": "mem3"}, headers=AUTH)
    assert resp.status == 200
    assert desk["sent"] == ["mem3"]


async def test_command_unknown_400(client, desk):
    resp = await client.post("/api/command", json={"command": "launch"}, headers=AUTH)
    assert resp.status == 400
    assert (await resp.json())["success"] is False
    assert desk["sent"] == []


async def test_command_missing_400(client):
    resp = await client.post("/api/command", json={}, headers=AUTH)
    assert resp.status == 400


async def test_command_bad_json_400(client):
    resp = await client.post("/api/command", data="not json", headers=AUTH)
    assert resp.status == 400


async def test_command_non_object_json_400(client):
    resp = await client.post("/api/command", json=["sit"], headers=AUTH)
    assert resp.status == 400


async def test_command_desk_unreachable_503(client, desk):
    desk["reachable"] = False
    resp = await client.post("/api/command", json={"command": "sit"}, headers=AUTH)
    assert resp.status == 503
    data = await resp.json()
    assert data["needed_connection"] is True


async def test_command_send_failure_500(client, desk):
    desk["send_ok"] = False
    resp = await client.post("/api/command", json={"command": "sit"}, headers=AUTH)
    assert resp.status == 500
    assert (await resp.json())["success"] is False


def test_empty_token_env_disables_auth(monkeypatch):
    monkeypatch.setenv("DESK_API_TOKEN", "   ")
    assert desk_server.token_from_env() is None
    monkeypatch.setenv("DESK_API_TOKEN", " abc ")
    assert desk_server.token_from_env() == "abc"
