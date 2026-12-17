import time
from uuid import UUID

from fastapi import Request
from slowapi import Limiter
from slowapi.util import get_remote_address

# BR-7: answers call a paid model, so they get the tighter budget.
ANSWER_LIMIT = "10/minute"
SEARCH_LIMIT = "60/minute"


def _user_key(request: Request) -> str:
    """Budget key. Only used after get_current_user has accepted the id.

    The id is normalized so different spellings of one UUID can't earn extra budgets.
    """
    try:
        return str(UUID(request.headers.get("x-user-id", "")))
    except ValueError:
        return get_remote_address(request)


limiter = Limiter(key_func=_user_key)


def retry_after_seconds(request: Request, active: Limiter) -> int:
    item, args = request.state.view_rate_limit
    reset_at, _remaining = active.limiter.get_window_stats(item, *args)
    return max(int(reset_at - time.time()), 1)


@limiter.limit(ANSWER_LIMIT)
async def enforce_answer_limit(request: Request) -> None:
    """Spend one answer from the user's budget. Handlers call this first."""


@limiter.limit(SEARCH_LIMIT)
async def enforce_search_limit(request: Request) -> None:
    """Spend one search from the user's budget. Handlers call this first."""
