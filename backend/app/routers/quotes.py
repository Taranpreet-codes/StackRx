import uuid

from fastapi import APIRouter, Depends, Header, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.providers.mock import MockProvider
from app.schemas import QuotesResponse
from app.services.pricing import get_quotes

router = APIRouter(tags=["quotes"])
_provider = MockProvider()


def _parse_session_id(x_session_id: str | None) -> uuid.UUID:
    if x_session_id is None or not x_session_id.strip():
        return uuid.uuid4()
    try:
        return uuid.UUID(x_session_id.strip())
    except ValueError as exc:
        raise ApiError(
            422,
            "INVALID_SESSION_ID",
            "X-Session-Id must be a valid UUID.",
        ) from exc


@router.get("/quotes", response_model=QuotesResponse)
def read_quotes(
    product_id: int = Query(...),
    quantity: int = Query(...),
    postal_code: str = Query(...),
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
    db: Session = Depends(get_db),
) -> QuotesResponse:
    """Return sorted price offers for a product, quantity, and postal code."""
    session_id = _parse_session_id(x_session_id)
    return get_quotes(
        db,
        provider=_provider,
        product_id=product_id,
        quantity=quantity,
        postal_code=postal_code,
        session_id=session_id,
    )
