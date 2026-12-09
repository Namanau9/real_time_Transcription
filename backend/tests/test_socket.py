import time
from fastapi.testclient import TestClient
from app.main import app
from app.security import origins


def test_lifecycle_and_capacity():
    origin = next(iter(origins))
    head = {"origin": origin}
    with TestClient(app, base_url=origin) as client:
        assert client.post("/api/v1/session", headers=head).is_success
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline and not app.state.model_ready:
            time.sleep(0.1)
        assert app.state.model_ready
        start = dict(
            type="start",
            protocol_version=1,
            channels=1,
            sample_rate=16000,
            encoding="pcm_s16le",
            language="auto",
        )

        def connect():
            return client.websocket_connect(
                origin.replace("http", "ws") + "/ws/transcribe", headers=head
            )

        with connect() as ws:
            ws.send_json(start)
            ready = ws.receive_json()
            assert ready["type"] == "ready"
            with connect() as excess:
                assert excess.receive_json()["code"] == "OVERLOADED"
            ws.send_bytes(bytes(1600))
            ws.send_json({"type": "stop"})
            assert ws.receive_json()["type"] == "completed"
        row = client.get("/api/v1/transcriptions/" + ready["transcription_id"]).json()
        assert (
            row["status"] == "completed"
            and row["duration_ms"] == 50
            and not row["content"]
        )
        with connect() as ws:
            ws.send_json(start)
            failed = ws.receive_json()
            ws.send_bytes(b"x")
            assert ws.receive_json()["type"] == "error"
        assert (
            client.get("/api/v1/transcriptions/" + failed["transcription_id"]).json()[
                "status"
            ]
            != "completed"
        )
