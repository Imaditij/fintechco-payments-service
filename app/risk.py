"""Payout risk rules, evaluated in order."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import timedelta
from typing import Callable, Literal
from app.models import PayoutRequest
from app.store import InMemoryStore


@dataclass(frozen=True)
class RiskDecision:
    action: Literal["allow", "step_up", "block"]
    reason: str


def block_over_10k(req: PayoutRequest, store: InMemoryStore) -> RiskDecision | None:
    if req.amount_usd > 10_000:
        return RiskDecision(action="block", reason="amount_exceeds_10000_limit")
    return None


NEW_DEVICE_PAYOUT_CHANGE_WINDOW = timedelta(minutes=60)


def step_up_new_device_payout_change(req: PayoutRequest, store: InMemoryStore) -> RiskDecision | None:
    """Spec new_device_payout_change: a payout account change from the same device as a new-device
    login, 0..60 min (inclusive) after that login, requires OTP for payouts requested since the change."""
    for change in store.payout_account_changes:
        if change.customer_id != req.customer_id or change.change_ts > req.requested_at:
            continue
        for login in store.device_logins:
            gap = change.change_ts - login.login_ts
            if (
                login.customer_id == change.customer_id
                and login.device_id == change.device_id
                and login.is_new_device
                and timedelta(0) <= gap <= NEW_DEVICE_PAYOUT_CHANGE_WINDOW
            ):
                return RiskDecision(action="step_up", reason="NEW_DEVICE_PAYOUT_CHANGE_1H")
    return None


def step_up_over_5k(req: PayoutRequest, store: InMemoryStore) -> RiskDecision | None:
    if req.amount_usd > 5_000:
        return RiskDecision(action="step_up", reason="high_value_payout_over_5000")
    return None


RULES: list[Callable[[PayoutRequest, InMemoryStore], RiskDecision | None]] = [
    block_over_10k,
    step_up_new_device_payout_change,
    step_up_over_5k,
]


def evaluate(req: PayoutRequest, store: InMemoryStore) -> RiskDecision:
    for rule in RULES:
        decision = rule(req, store)
        if decision is not None:
            return decision
    return RiskDecision(action="allow", reason="passed_all_checks")
