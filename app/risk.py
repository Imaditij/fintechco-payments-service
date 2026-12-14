"""Payout risk rules, evaluated in order."""
from __future__ import annotations
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable, Literal
from app.models import PayoutRequest
from app.store import InMemoryStore

logger = logging.getLogger(__name__)

ATO_WINDOW = timedelta(hours=1)
ATO_REASON = "ATO_NEWDEV_PAYOUT_CHG_1H"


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


def _utc(ts: datetime) -> datetime:
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone.utc)


def step_up_new_device_payout_change(req: PayoutRequest, store: InMemoryStore) -> RiskDecision | None:
    """Fraud-team ATO signal: payout-account change within 1h after a new-device login on the same device.

    Window is inclusive at both ends; a change before the login never matches; a missing device_id
    on either side never matches.
    """
    for change in store.payout_account_changes:
        if change.customer_id != req.customer_id or not change.device_id:
            continue
        for login in store.device_logins:
            if (
                login.customer_id == req.customer_id
                and login.is_new_device
                and login.device_id == change.device_id
                and timedelta(0) <= _utc(change.change_ts) - _utc(login.login_ts) <= ATO_WINDOW
            ):
                logger.info("step_up customer_id=%s reason=%s", req.customer_id, ATO_REASON)
                return RiskDecision(action="step_up", reason=ATO_REASON)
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
