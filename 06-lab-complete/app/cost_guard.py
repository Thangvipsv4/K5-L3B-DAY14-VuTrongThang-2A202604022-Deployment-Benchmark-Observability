"""Daily cost tracking and budget enforcement backed by Redis."""
from datetime import datetime, timezone

from fastapi import HTTPException

from app.config import settings
from app.redis_client import r

PRICE_INPUT_PER_1K = 0.00015
PRICE_OUTPUT_PER_1K = 0.0006
_COST_TTL_SECONDS = 48 * 60 * 60


def _daily_cost_key() -> str:
    today = datetime.now(timezone.utc).date().isoformat()
    return f"cost:daily:{today}"


def check_budget() -> None:
    current_cost = float(r.get(_daily_cost_key()) or 0)
    if current_cost >= settings.daily_budget_usd:
        raise HTTPException(status_code=402, detail="Daily budget exceeded")


def record_cost(input_tokens: int, output_tokens: int) -> float:
    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token counts must be non-negative")
    cost = (
        input_tokens * PRICE_INPUT_PER_1K / 1000
        + output_tokens * PRICE_OUTPUT_PER_1K / 1000
    )
    key = _daily_cost_key()
    r.incrbyfloat(key, cost)
    r.expire(key, _COST_TTL_SECONDS)
    return cost
