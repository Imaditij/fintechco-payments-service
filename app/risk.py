"""Payout risk rules, evaluated in order."""
from __future__ import annotations
from dataclasses import dataclass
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


RULES: list[Callable[[PayoutRequest, InMemoryStore], RiskDecision | None]] = [
    block_over_10k,
    step_up_over_5k,
]


def evaluate(req: PayoutRequest, store: InMemoryStore) -> RiskDecision:
    for rule in RULES:
        decision = rule(req, store)
        if decision is not None:
            return decision
    return RiskDecision(action="allow", reason="passed_all_checks")
