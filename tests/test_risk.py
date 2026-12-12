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
