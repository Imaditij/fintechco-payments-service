def test_payout_allow(client):
    r = client.post("/payouts", json={"customer_id": "C000001", "amount_usd": 200, "device_id": "dev_known_1"})
    assert r.status_code == 200 and r.json()["status"] == "released"


def test_payout_block(client):
    r = client.post("/payouts", json={"customer_id": "C000001", "amount_usd": 15000, "device_id": "dev_known_1"})
    assert r.status_code == 403 and r.json()["status"] == "blocked"


def test_payout_step_up_and_verify_otp(client):
    r = client.post("/payouts", json={"customer_id": "C000001", "amount_usd": 6000, "device_id": "dev_x"})
    assert r.status_code == 202
    body = r.json()
    assert body["status"] == "step_up_required" and body["challenge_id"]
    bad = client.post(f"/payouts/{body['payout_id']}/verify-otp", json={"code": "999999"})
    assert bad.status_code == 400
    ok = client.post(f"/payouts/{body['payout_id']}/verify-otp", json={"code": "000000"})
    assert ok.status_code == 200 and ok.json()["status"] == "released"


def test_ato_signal_requires_otp_before_release(client):
    client.post("/events/device-login", json={"customer_id": "C9", "device_id": "dev_new", "is_new_device": True, "login_ts": "2026-12-01T10:00:00Z"})
    client.post("/events/payout-account-change", json={"customer_id": "C9", "device_id": "dev_new", "change_ts": "2026-12-01T10:30:00Z"})
    r = client.post("/payouts", json={"customer_id": "C9", "amount_usd": 200, "device_id": "dev_new"})
    assert r.status_code == 202
    body = r.json()
    assert body["status"] == "step_up_required" and body["reason"] == "ATO_NEWDEV_PAYOUT_CHG_1H"
    ok = client.post(f"/payouts/{body['payout_id']}/verify-otp", json={"code": "000000"})
    assert ok.status_code == 200 and ok.json()["status"] == "released"
