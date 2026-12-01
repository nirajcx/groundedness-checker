import json
from datetime import datetime
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from groundcheck.api import EXAMPLES, LIMIT, app
from groundcheck.checker import check

client = TestClient(app)


def test_health_and_openapi():
    assert client.get("/health").json() == {"status": "ok"}
    assert "/api/v1/check" in client.get("/openapi.json").json()["paths"]


def test_examples():
    expected = [dict(id=p.stem, **json.loads(p.read_text())) for p in sorted(EXAMPLES.glob("*.json"))]
    assert len(expected) == 3
    assert client.get("/api/v1/examples").json() == expected


@pytest.mark.parametrize("path", sorted(EXAMPLES.glob("*.json")), ids=lambda p: p.stem)
def test_check(path):
    fixture = json.loads(path.read_text())
    payload = {key: fixture[key] for key in ("reference_text", "answer_text")}
    response = client.post("/api/v1/check", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert UUID(body.pop("evaluation_id")).version == 4
    assert datetime.fromisoformat(body.pop("created_at")).utcoffset().total_seconds() == 0
    assert body == check(**payload)


@pytest.mark.parametrize("payload", [
    {}, {"reference_text": "", "answer_text": "x"},
    {"reference_text": "x", "answer_text": "   "},
    {"reference_text": "x", "answer_text": 123},
    {"reference_text": "x" * (LIMIT + 1), "answer_text": "x"},
    {"reference_text": "Rules apply.", "answer_text": "Really?"},
])
def test_invalid_payload(payload):
    response = client.post("/api/v1/check", json=payload)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], str)


def test_cors_preflight():
    response = client.options("/api/v1/check", headers={
        "Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST",
    })
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
