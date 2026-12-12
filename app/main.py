"""FastAPI application for FinTechCo payouts."""
from __future__ import annotations
import uuid
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from app import risk
from app.models import DeviceLoginEvent, PayoutAccountChangeEvent, PayoutRequest, PayoutResponse, VerifyOtpRequest
from app.otp import otp_service
from app.store import store

app = FastAPI(title="FinTechCo Payments Service")


@app.post("/events/device-login", status_code=201)
def record_device_login(event: DeviceLoginEvent) -> dict:
    store.device_logins.append(event)
    return {"status": "recorded"}


@app.post("/events/payout-account-change", status_code=201)
def record_payout_account_change(event: PayoutAccountChangeEvent) -> dict:
    store.payout_account_changes.append(event)
    return {"status": "recorded"}


@app.post("/payouts", response_model=PayoutResponse)
def create_payout(req: PayoutRequest):
    payout_id = f"po_{uuid.uuid4().hex[:8]}"
    decision = risk.evaluate(req, store)
    if decision.action == "block":
        store.payouts[payout_id] = {"status": "blocked", "customer_id": req.customer_id, "reason": decision.reason}
        return JSONResponse(status_code=403, content=PayoutResponse(status="blocked", payout_id=payout_id, reason=decision.reason).model_dump())
    if decision.action == "step_up":
        cid = otp_service.create_challenge(req.customer_id)
        store.payouts[payout_id] = {"status": "step_up_required", "customer_id": req.customer_id, "reason": decision.reason, "challenge_id": cid}
        return JSONResponse(status_code=202, content=PayoutResponse(status="step_up_required", payout_id=payout_id, reason=decision.reason, challenge_id=cid).model_dump())
    store.payouts[payout_id] = {"status": "released", "customer_id": req.customer_id, "reason": decision.reason}
    return PayoutResponse(status="released", payout_id=payout_id, reason=decision.reason)


@app.post("/payouts/{payout_id}/verify-otp", response_model=PayoutResponse)
def verify_otp(payout_id: str, body: VerifyOtpRequest) -> PayoutResponse:
    payout = store.payouts.get(payout_id)
    if not payout:
        raise HTTPException(status_code=404, detail="payout_not_found")
    if payout["status"] != "step_up_required":
        raise HTTPException(status_code=400, detail="payout_not_awaiting_otp")
    if not otp_service.verify(payout["challenge_id"], body.code):
        raise HTTPException(status_code=400, detail="invalid_otp_code")
    payout["status"] = "released"
    return PayoutResponse(status="released", payout_id=payout_id, reason="otp_verified")
