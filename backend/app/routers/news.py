"""Optional GDELT public market news endpoint."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from ..auth import get_current_user
from ..services.news import fetch_market_news

router = APIRouter(prefix="/api/news", tags=["news"])


@router.get("")
def get_news(query: str = "consumer electronics India", _user: dict = Depends(get_current_user)):
    return fetch_market_news(query=query)
