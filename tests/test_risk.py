from app.models import PayoutRequest
from app.risk import evaluate
from app.store import InMemoryStore


def test_allow_normal_payout():
    d = evaluate(PayoutRequest(customer_id="C1", amount_usd=500, device_id="d1"), InMemoryStore())
    assert d.action == "allow"


def test_step_up_over_5k():
    d = evaluate(PayoutRequest(customer_id="C1", amount_usd=6000, device_id="d1"), InMemoryStore())
    assert d.action == "step_up"


def test_block_over_10k():
    d = evaluate(PayoutRequest(customer_id="C1", amount_usd=12000, device_id="d1"), InMemoryStore())
    assert d.action == "block"


from datetime import datetime, timedelta, timezone
from app.models import DeviceLoginEvent, PayoutAccountChangeEvent

T0 = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)
ATO = "ATO_NEWDEV_PAYOUT_CHG_1H"


def _store(gap: timedelta, *, new=True, login_dev="d1", change_dev="d1", cust="C1"):
    s = InMemoryStore()
    s.device_logins.append(DeviceLoginEvent(customer_id="C1", device_id=login_dev, is_new_device=new, login_ts=T0))
    s.payout_account_changes.append(PayoutAccountChangeEvent(customer_id=cust, device_id=change_dev, change_ts=T0 + gap))
    return s


def _req(amount=500, device="d1", at=None):
    return PayoutRequest(customer_id="C1", amount_usd=amount, device_id=device, requested_at=at or T0 + timedelta(hours=3))


def test_ato_steps_up_within_window():
    d = evaluate(_req(), _store(timedelta(minutes=45)))
    assert (d.action, d.reason) == ("step_up", ATO)


def test_ato_window_boundary_exactly_one_hour_is_flagged():
    assert evaluate(_req(), _store(timedelta(hours=1))).reason == ATO


def test_ato_window_boundary_one_second_over_is_not_flagged():
    assert evaluate(_req(), _store(timedelta(hours=1, seconds=1))).action == "allow"


def test_ato_change_at_same_instant_as_login_is_flagged():
    assert evaluate(_req(), _store(timedelta(0))).reason == ATO


def test_ato_change_before_login_is_not_flagged():
    assert evaluate(_req(), _store(timedelta(seconds=-1))).action == "allow"


def test_ato_login_not_new_device_is_not_flagged():
    assert evaluate(_req(), _store(timedelta(minutes=5), new=False)).action == "allow"


def test_ato_different_device_is_not_flagged():
    assert evaluate(_req(), _store(timedelta(minutes=5), change_dev="d2")).action == "allow"


def test_ato_other_customers_change_is_not_flagged():
    assert evaluate(_req(), _store(timedelta(minutes=5), cust="C2")).action == "allow"


def test_ato_change_after_request_time_is_ignored():
    assert evaluate(_req(at=T0 + timedelta(minutes=10)), _store(timedelta(minutes=30))).action == "allow"


def test_ato_naive_timestamps_treated_as_utc():
    s = InMemoryStore()
    s.device_logins.append(DeviceLoginEvent(customer_id="C1", device_id="d1", is_new_device=True, login_ts=datetime(2026, 12, 1, 10, 0)))
    s.payout_account_changes.append(PayoutAccountChangeEvent(customer_id="C1", device_id="d1", change_ts=datetime(2026, 12, 1, 10, 30)))
    assert evaluate(_req(), s).reason == ATO


def test_ato_does_not_override_block_over_10k():
    assert evaluate(_req(amount=12000), _store(timedelta(minutes=5))).action == "block"


def test_ato_reason_takes_precedence_over_5k_step_up():
    assert evaluate(_req(amount=6000), _store(timedelta(minutes=5))).reason == ATO
