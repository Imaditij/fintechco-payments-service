"""In-memory event and payout store for demo mode."""
from __future__ import annotations
from datetime import datetime, timedelta, timezone
from app.models import DeviceLoginEvent, PayoutAccountChangeEvent


class InMemoryStore:
    def __init__(self) -> None:
        self.device_logins: list[DeviceLoginEvent] = []
        self.payout_account_changes: list[PayoutAccountChangeEvent] = []
        self.payouts: dict[str, dict] = {}

    def reset(self) -> None:
        self.device_logins.clear()
        self.payout_account_changes.clear()
        self.payouts.clear()

    def seed(self) -> None:
        now = datetime.now(timezone.utc)
        self.device_logins.extend([
            DeviceLoginEvent(customer_id="C000001", device_id="dev_known_1", is_new_device=False, login_ts=now - timedelta(days=5)),
            DeviceLoginEvent(customer_id="C000002", device_id="dev_known_2", is_new_device=False, login_ts=now - timedelta(days=2)),
        ])


store = InMemoryStore()
store.seed()
