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


def _store(gap: timedelta, *, new=True, change_device="dev_new", customer="C1"):
    s = InMemoryStore()
    s.device_logins.append(DeviceLoginEvent(customer_id="C1", device_id="dev_new", is_new_device=new, login_ts=T0))
    s.payout_account_changes.append(PayoutAccountChangeEvent(customer_id=customer, device_id=change_device, change_ts=T0 + gap))
    return s


def _payout(at=T0 + timedelta(hours=2), amount=500, device="dev_other"):
    return PayoutRequest(customer_id="C1", amount_usd=amount, device_id=device, requested_at=at)


def test_new_device_payout_change_requires_otp():
    d = evaluate(_payout(), _store(timedelta(minutes=20)))
    assert d.action == "step_up" and d.reason == "NEW_DEVICE_PAYOUT_CHANGE_1H"


def test_window_boundary_exactly_60_minutes_flags():
    assert evaluate(_payout(), _store(timedelta(minutes=60))).reason == "NEW_DEVICE_PAYOUT_CHANGE_1H"


def test_window_boundary_one_second_past_60_minutes_allows():
    assert evaluate(_payout(), _store(timedelta(minutes=60, seconds=1))).action == "allow"


def test_change_at_same_instant_as_login_flags():
    assert evaluate(_payout(), _store(timedelta(0))).action == "step_up"


def test_change_before_login_does_not_flag():
    assert evaluate(_payout(), _store(timedelta(seconds=-1))).action == "allow"


def test_change_from_different_device_does_not_flag():
    assert evaluate(_payout(), _store(timedelta(minutes=5), change_device="dev_x")).action == "allow"


def test_known_device_login_does_not_flag():
    assert evaluate(_payout(), _store(timedelta(minutes=5), new=False)).action == "allow"


def test_other_customers_change_does_not_flag():
    s = _store(timedelta(minutes=5), customer="C2")
    s.device_logins.append(DeviceLoginEvent(customer_id="C2", device_id="dev_other_c2", is_new_device=False, login_ts=T0))
    assert evaluate(_payout(), s).action == "allow"


def test_payout_before_the_change_is_not_affected():
    assert evaluate(_payout(at=T0 + timedelta(minutes=10)), _store(timedelta(minutes=20))).action == "allow"


def test_no_events_allows():
    assert evaluate(_payout(), InMemoryStore()).action == "allow"


def test_block_over_10k_still_wins_and_signal_beats_generic_step_up():
    s = _store(timedelta(minutes=5))
    assert evaluate(_payout(amount=12000), s).action == "block"
    assert evaluate(_payout(amount=6000), s).reason == "NEW_DEVICE_PAYOUT_CHANGE_1H"
