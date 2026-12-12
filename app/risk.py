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


def step_up_over_5k(req: PayoutRequest, store: InMemoryStore) -> RiskDecision | None:
    if req.amount_usd > 5_000:
        return RiskDecision(action="step_up", reason="high_value_payout_over_5000")
    return None


def step_up_ato_new_device_payout_change(req: PayoutRequest, store: InMemoryStore) -> RiskDecision | None:
    cutoff = req.requested_at - timedelta(hours=24)
    logins = [
        e for e in store.device_logins
        if e.customer_id == req.customer_id and e.device_id == req.device_id
        and e.is_new_device and cutoff <= e.login_ts <= req.requested_at
    ]
    changes = [
        c for c in store.payout_account_changes
        if c.customer_id == req.customer_id and c.device_id == req.device_id
        and cutoff <= c.change_ts <= req.requested_at
    ]
    for login in logins:
        for change in changes:
            delta = (change.change_ts - login.login_ts).total_seconds()
            if 0 <= delta <= 3600:
                return RiskDecision(action="step_up", reason="ato_new_device_payout_change")
    return None


RULES: list[Callable[[PayoutRequest, InMemoryStore], RiskDecision | None]] = [
    block_over_10k,
    step_up_over_5k,
    step_up_ato_new_device_payout_change,
]


def evaluate(req: PayoutRequest, store: InMemoryStore) -> RiskDecision:
    for rule in RULES:
        decision = rule(req, store)
        if decision is not None:
            return decision
    return RiskDecision(action="allow", reason="passed_all_checks")
