"""Payout risk rules, evaluated in order."""
from __future__ import annotations
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable, Literal
from app.models import PayoutRequest
from app.store import InMemoryStore


logger = logging.getLogger(__name__)

# Spec: fintechco-fraud-analytics docs/specs/new_device_payout_change.md
NEW_DEVICE_PAYOUT_CHANGE_WINDOW = timedelta(hours=1)
NEW_DEVICE_PAYOUT_CHANGE_REASON = "ATO_NEWDEV_PAYOUT_CHG_1H"


def _utc(ts: datetime) -> datetime:
    return ts.replace(tzinfo=timezone.utc) if ts.tzinfo is None else ts.astimezone(timezone.utc)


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


def step_up_new_device_payout_change(req: PayoutRequest, store: InMemoryStore) -> RiskDecision | None:
    """Step up when a payout account change followed a new-device login on the same device
    within 1 hour (inclusive). Both events are the customer's own; the change must not
    precede the login. Changes after the request time are ignored."""
    requested_at = _utc(req.requested_at)
    for change in store.payout_account_changes:
        if change.customer_id != req.customer_id or not change.device_id:
            continue
        change_ts = _utc(change.change_ts)
        if change_ts > requested_at:
            continue
        for login in store.device_logins:
            if (
                login.customer_id != req.customer_id
                or not login.is_new_device
                or login.device_id != change.device_id
            ):
                continue
            login_ts = _utc(login.login_ts)
            gap = change_ts - login_ts
            if timedelta(0) <= gap <= NEW_DEVICE_PAYOUT_CHANGE_WINDOW:
                logger.info(
                    "risk_signal customer_id=%s reason=%s device_id=%s login_ts=%s change_ts=%s "
                    "gap_seconds=%d window_seconds=%d evaluated_at=%s",
                    req.customer_id, NEW_DEVICE_PAYOUT_CHANGE_REASON, change.device_id,
                    login_ts.isoformat(), change_ts.isoformat(), int(gap.total_seconds()),
                    int(NEW_DEVICE_PAYOUT_CHANGE_WINDOW.total_seconds()), requested_at.isoformat(),
                )
                return RiskDecision(action="step_up", reason=NEW_DEVICE_PAYOUT_CHANGE_REASON)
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
