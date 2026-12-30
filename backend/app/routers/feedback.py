import uuid

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import Card, Event, Feedback, Price, Product
from app.schemas import FeedbackIn

router = APIRouter(tags=["feedback"])


def _parse_session_id(x_session_id: str | None) -> uuid.UUID:
    if x_session_id is None or not x_session_id.strip():
        return uuid.uuid4()
    try:
        return uuid.UUID(x_session_id.strip())
    except ValueError as exc:
        raise ApiError(
            422, "INVALID_SESSION_ID", "X-Session-Id must be a valid UUID."
        ) from exc


@router.post("/cards/{card_id}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    card_id: str,
    payload: FeedbackIn,
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Record pickup feedback for a card; one submission per card."""
    try:
        card_uuid = uuid.UUID(card_id)
    except ValueError as exc:
        raise ApiError(422, "INVALID_CARD_ID", "Invalid card ID.") from exc

    if payload.paid_minor is not None and payload.paid_minor < 0:
        raise ApiError(
            422, "INVALID_AMOUNT", "paid_minor must be greater than or equal to 0."
        )

    card = db.get(Card, card_uuid)
    if card is None:
        raise ApiError(404, "CARD_NOT_FOUND", "Card not found.")

    existing = db.scalar(select(Feedback.id).where(Feedback.card_id == card.id))
    if existing is not None:
        raise ApiError(
            409, "FEEDBACK_EXISTS", "Feedback has already been submitted for this card."
        )

    session_id = _parse_session_id(x_session_id)

    db.add(
        Feedback(
            card_id=card.id,
            price_id=card.price_id,
            worked=payload.worked,
            paid_minor=payload.paid_minor,
            is_sample=False,
        )
    )

    if payload.worked:
        price = db.get(Price, card.price_id)
        product = db.get(Product, price.product_id) if price else None
        db.add(
            Event(
                session_id=session_id,
                name="pickup_confirm",
                country_code=product.country_code if product else None,
                card_id=card.id,
            )
        )

    db.commit()
    return {"status": "recorded"}
