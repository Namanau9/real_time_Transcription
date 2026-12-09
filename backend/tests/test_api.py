"""Requires a dedicated migrated PostgreSQL database and environment from .env.example."""

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
import pytest
from app.main import app
from app.security import Limits, origins


def test_owned_crud_and_stream():
    origin = next(iter(origins))
    with TestClient(app, base_url=origin) as client:
        headers = {"origin": origin}

        def login():
            token = client.post("/api/v1/session", headers=headers)
            assert token.status_code == 200
            return {**headers, "x-csrf-token": token.json()["csrf"]}

        auth = login()
        base = "/api/v1/transcriptions"
        r = client.post(
            base, headers=auth, json={"title": "Test", "content": "<b>आज</b>"}
        )
        assert r.status_code == 201, r.text
        url = base + "/" + r.json()["id"]
        cookie = client.cookies.get("vox_session")
        assert client.patch(url, json={"version": 1, "title": "x"}).status_code == 403
        assert (
            client.patch(
                url, headers=auth, json={"version": 1, "content": "edited"}
            ).status_code
            == 200
        )
        assert (
            client.patch(
                url, headers=auth, json={"version": 1, "title": "stale"}
            ).status_code
            == 409
        )
        assert client.get(url + "/export").text == "edited"
        assert client.get(base + "?q=edited").json()
        assert (
            client.post(
                base,
                headers=auth,
                json={"owner_id": "bad", "title": "x", "content": ""},
            ).status_code
            == 422
        )
        client.cookies.clear()
        other = login()
        for method, path, body in [
            ("GET", url, None),
            ("GET", url + "/export", None),
            ("PATCH", url, {"version": 2, "title": "other"}),
            ("DELETE", url, None),
        ]:
            assert (
                client.request(method, path, headers=other, json=body).status_code
                == 404
            )
        client.cookies.clear()
        client.cookies.set("vox_session", cookie)
        assert client.delete(url, headers=auth).status_code == 204
        assert client.get(url).status_code == 404
        with pytest.raises(WebSocketDisconnect):
            with client.websocket_connect(
                "/ws/transcribe", headers={"origin": "https://invalid.example"}
            ):
                pass
        assert (
            client.post(base, headers=auth, content=b"x" * 1048577).status_code == 413
        )


def test_rate_limit():
    limits = Limits()
    assert limits.allow("alice", 1, 60)
    assert not limits.allow("alice", 1, 60)
    assert limits.allow("bob", 1, 60)
