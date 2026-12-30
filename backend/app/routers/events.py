import uuid

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import Card, Event, Price, Product
from app.schemas import EventIn, FunnelResponse, FunnelStepOut

router = APIRouter(tags=["events"])
_FUNNEL_STEPS = ("search", "price_found", "card_view", "pickup_confirm")


@router.post("/events", status_code=status.HTTP_202_ACCEPTED)
def record_event(
    payload: EventIn,
    x_session_id: str | None = Header(default=None, alias="X-Session-Id"),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Record browser-initiated card_view event once per session and card."""
    if payload.name != "card_view":
        raise ApiError(
            422,
            "INVALID_EVENT",
            "Only 'card_view' events may be submitted by the client.",
        )
    if payload.card_id is None:
        raise ApiError(422, "MISSING_CARD_ID", "card_id is required for card_view.")
    if not x_session_id or not x_session_id.strip():
        raise ApiError(422, "INVALID_SESSION_ID", "X-Session-Id header is required.")
    try:
        session_id = uuid.UUID(x_session_id.strip())
    except ValueError as exc:
        raise ApiError(
            422, "INVALID_SESSION_ID", "X-Session-Id must be a valid UUID."
        ) from exc

    card = db.get(Card, payload.card_id)
    if card is None:
        raise ApiError(404, "CARD_NOT_FOUND", "Card not found.")

    existing = db.scalar(
        select(Event.id).where(
            Event.session_id == session_id,
            Event.name == "card_view",
            Event.card_id == card.id,
        )
    )
    if existing is None:
        price = db.get(Price, card.price_id)
        product = db.get(Product, price.product_id) if price else None
        db.add(
            Event(
                session_id=session_id,
                name="card_view",
                country_code=product.country_code if product else None,
                card_id=card.id,
            )
        )
        db.commit()

    return {"status": "accepted"}


@router.get("/analytics/funnel", response_model=FunnelResponse)
def get_funnel(db: Session = Depends(get_db)) -> FunnelResponse:
    """Return unique session counts for each funnel step."""
    rows = db.execute(
        select(Event.name, func.count(func.distinct(Event.session_id))).group_by(
            Event.name
        )
    ).all()
    counts = {name: int(cnt) for name, cnt in rows}
    return FunnelResponse(
        steps=[
            FunnelStepOut(name=step, unique_sessions=counts.get(step, 0))
            for step in _FUNNEL_STEPS
        ]
    )
