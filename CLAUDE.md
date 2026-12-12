# FinTechCo payments service

FastAPI service that releases customer payouts. Money moves here, so changes are small, tested
and reviewed.

## Rules
- All payout risk decisions go through `app/risk.py`. Add a new check as a new rule function in
  the rules list; don't put risk logic in `main.py`.
- A rule returns `RiskDecision(action, reason)` where action is `allow`, `step_up` or `block`.
  Prefer `step_up` (OTP) over `block` for signals that also fire on legitimate customers.
- Never log PII (names, phone numbers, account numbers). Log `customer_id` and reasons only.
- Times are UTC. Window comparisons use event timestamps from `app/store.py`.
- Every change needs tests in `tests/`, including boundary cases. Run `pytest -q` before committing.

## Signals from the fraud team
- Fraud signals arrive as a PR in `fintechco-fraud-analytics` with a spec in `docs/specs/`.
  Read it with `gh` (for example `gh pr view <url>` and `gh api` for the file contents).
  Implement exactly the consumer contract in the spec; if something is ambiguous, say so in
  the PR description rather than guessing.

## Workflow
- Branch `feature/<name>`, clear commit message, `gh pr create` with a summary and test results.
  Never push to `main`. Never merge your own PR.
