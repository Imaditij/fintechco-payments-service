from datetime import datetime, timedelta, timezone


def test_ato_step_up_fires_at_59_min(client):
    t0 = datetime(2026, 11, 10, 10, 0, tzinfo=timezone.utc)
    client.post("/events/device-login", json={"customer_id": "C1", "device_id": "d_new", "is_new_device": True, "login_ts": t0.isoformat()})
    client.post("/events/payout-account-change", json={"customer_id": "C1", "device_id": "d_new", "change_ts": (t0 + timedelta(minutes=59)).isoformat()})
    r = client.post("/payouts", json={"customer_id": "C1", "amount_usd": 400, "device_id": "d_new", "requested_at": (t0 + timedelta(minutes=65)).isoformat()})
    assert r.status_code == 202 and r.json()["reason"] == "ato_new_device_payout_change"


def test_ato_does_not_fire_at_61_min(client):
    t0 = datetime(2026, 11, 10, 10, 0, tzinfo=timezone.utc)
    client.post("/events/device-login", json={"customer_id": "C1", "device_id": "d_new", "is_new_device": True, "login_ts": t0.isoformat()})
    client.post("/events/payout-account-change", json={"customer_id": "C1", "device_id": "d_new", "change_ts": (t0 + timedelta(minutes=61)).isoformat()})
    r = client.post("/payouts", json={"customer_id": "C1", "amount_usd": 400, "device_id": "d_new", "requested_at": (t0 + timedelta(minutes=70)).isoformat()})
    assert r.status_code == 200 and r.json()["status"] == "released"


def test_ato_does_not_fire_for_known_device(client):
    t0 = datetime(2026, 11, 10, 10, 0, tzinfo=timezone.utc)
    client.post("/events/device-login", json={"customer_id": "C1", "device_id": "d_old", "is_new_device": False, "login_ts": t0.isoformat()})
    client.post("/events/payout-account-change", json={"customer_id": "C1", "device_id": "d_old", "change_ts": (t0 + timedelta(minutes=10)).isoformat()})
    r = client.post("/payouts", json={"customer_id": "C1", "amount_usd": 400, "device_id": "d_old", "requested_at": (t0 + timedelta(minutes=15)).isoformat()})
    assert r.status_code == 200 and r.json()["status"] == "released"
