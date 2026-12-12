"""Pydantic request/response and event schemas."""
from __future__ import annotations
from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PayoutRequest(BaseModel):
    customer_id: str
    amount_usd: float = Field(..., gt=0)
    device_id: str
    requested_at: datetime = Field(default_factory=utc_now)


class PayoutResponse(BaseModel):
    status: Literal["released", "step_up_required", "blocked"]
    payout_id: str
    reason: str
    challenge_id: str | None = None


class VerifyOtpRequest(BaseModel):
    code: str


class DeviceLoginEvent(BaseModel):
    customer_id: str
    device_id: str
    is_new_device: bool
    login_ts: datetime = Field(default_factory=utc_now)


class PayoutAccountChangeEvent(BaseModel):
    customer_id: str
    device_id: str
    change_ts: datetime = Field(default_factory=utc_now)
