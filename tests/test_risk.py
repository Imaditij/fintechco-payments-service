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


def _store(login_dev="dX", change_dev="dX", is_new=True, gap=timedelta(minutes=45), customer="C1", change_customer="C1"):
    s = InMemoryStore()
    s.device_logins.append(DeviceLoginEvent(customer_id=customer, device_id=login_dev, is_new_device=is_new, login_ts=T0))
    s.payout_account_changes.append(PayoutAccountChangeEvent(customer_id=change_customer, device_id=change_dev, change_ts=T0 + gap))
    return s


def _req(amount=500, customer="C1"):
    return PayoutRequest(customer_id=customer, amount_usd=amount, device_id="dX")


def test_ato_step_up_within_window():
    d = evaluate(_req(), _store())
    assert d.action == "step_up" and d.reason == "ATO_NEWDEV_PAYOUT_CHG_1H"


def test_ato_boundary_exactly_one_hour_inclusive():
    assert evaluate(_req(), _store(gap=timedelta(hours=1))).action == "step_up"


def test_ato_boundary_one_second_past_window():
    assert evaluate(_req(), _store(gap=timedelta(hours=1, seconds=1))).action == "allow"


def test_ato_boundary_zero_gap_inclusive():
    assert evaluate(_req(), _store(gap=timedelta(0))).action == "step_up"


def test_ato_change_before_login_not_flagged():
    assert evaluate(_req(), _store(gap=timedelta(minutes=-10))).action == "allow"


def test_ato_login_not_new_not_flagged():
    assert evaluate(_req(), _store(is_new=False)).action == "allow"


def test_ato_different_device_not_flagged():
    assert evaluate(_req(), _store(change_dev="other")).action == "allow"


def test_ato_missing_device_id_not_flagged():
    assert evaluate(_req(), _store(login_dev="", change_dev="")).action == "allow"


def test_ato_other_customer_not_flagged():
    assert evaluate(_req(customer="C2"), _store()).action == "allow"


def test_ato_naive_timestamps_treated_as_utc():
    s = InMemoryStore()
    s.device_logins.append(DeviceLoginEvent(customer_id="C1", device_id="dX", is_new_device=True, login_ts=datetime(2026, 12, 1, 10, 0)))
    s.payout_account_changes.append(PayoutAccountChangeEvent(customer_id="C1", device_id="dX", change_ts=T0 + timedelta(minutes=5)))
    assert evaluate(_req(), s).action == "step_up"


def test_block_over_10k_takes_precedence_over_ato():
    assert evaluate(_req(amount=12000), _store()).action == "block"
