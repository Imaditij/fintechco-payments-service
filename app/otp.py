"""Mock OTP challenge store (code '000000' is always valid in demo mode)."""
from __future__ import annotations
import uuid


class OtpService:
    DEMO_VALID_CODE = "000000"

    def __init__(self) -> None:
        self._challenges: dict[str, str] = {}

    def reset(self) -> None:
        self._challenges.clear()

    def create_challenge(self, customer_id: str) -> str:
        cid = f"otp_{uuid.uuid4().hex[:8]}"
        self._challenges[cid] = customer_id
        return cid

    def verify(self, challenge_id: str, code: str) -> bool:
        return challenge_id in self._challenges and code == self.DEMO_VALID_CODE


otp_service = OtpService()
