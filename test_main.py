# test_main.py
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

DAVE = {
    "user": "dave",
    "anomaly_rate": 0.75,
    "max_failed": 20,
    "mean_failed": 14.0,
    "max_data_mb": 1200,
    "off_hours_logins": 3,
    "fail_burst": 1,
    "exfil_signal": 1,
}

ALICE = {
    "user": "alice",
    "anomaly_rate": 0.0,
    "max_failed": 2,
    "mean_failed": 0.75,
    "max_data_mb": 25,
    "off_hours_logins": 0,
    "fail_burst": 0,
    "exfil_signal": 0,
}


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_dave_high_risk():
    r = client.post("/score", json=DAVE)
    assert r.status_code == 200
    body = r.json()
    assert body["risk_prob"] > 0.9
    assert len(body["top_contributors"]) == 3


def test_alice_low_risk():
    r = client.post("/score", json=ALICE)
    assert r.status_code == 200
    assert r.json()["risk_prob"] < 0.1


def test_batch_ranking():
    r = client.post("/batch-score", json={"users": [ALICE, DAVE]})
    assert r.status_code == 200
    results = r.json()["results"]
    assert results[0]["user"] == "dave"
