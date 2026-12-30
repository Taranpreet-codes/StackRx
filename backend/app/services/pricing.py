import uuid

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import Country, Event, Feedback, Product
from app.providers.base import PriceProvider
from app.schemas import ConfidenceOut, OfferOut, QuotesResponse


def _load_confidence_map(
    db: Session, price_ids: list[int]
) -> dict[int, ConfidenceOut]:
    if not price_ids:
        return {}

    stmt = (
        select(
            Feedback.price_id,
            func.count(Feedback.id),
            func.sum(case((Feedback.worked.is_(True), 1), else_=0)),
            func.sum(case((Feedback.is_sample.is_(True), 1), else_=0)),
        )
        .where(Feedback.price_id.in_(price_ids))
        .group_by(Feedback.price_id)
    )
    result: dict[int, ConfidenceOut] = {}
    for price_id, total_reports, worked_count, sample_count in db.execute(stmt).all():
        reports = int(total_reports or 0)
        worked = int(worked_count or 0)
        is_sample = int(sample_count or 0) > 0
        success_rate = round(worked / reports, 4) if reports >= 5 else None
        result[price_id] = ConfidenceOut(
            reports=reports,
            success_rate=success_rate,
            is_sample=is_sample,
        )
    return result


def get_quotes(
    db: Session,
    *,
    provider: PriceProvider,
    product_id: int,
    quantity: int,
    postal_code: str,
    session_id: uuid.UUID,
) -> QuotesResponse:
    """Fetch, sort, and return price offers while recording search funnel events."""
    if quantity <= 0:
        raise ApiError(422, "INVALID_QUANTITY", "Quantity must be greater than 0.")

    product = db.get(Product, product_id)
    if product is None:
        raise ApiError(404, "PRODUCT_NOT_FOUND", "Product not found.")

    country = db.get(Country, product.country_code)
    if country is None:
        raise ApiError(404, "COUNTRY_NOT_FOUND", "Country not found.")

    clean_postal = postal_code.strip()
    raw_offers = provider.get_offers(
        db,
        country_code=product.country_code,
        product_id=product_id,
        quantity=quantity,
        postal_code=clean_postal,
    )

    confidence_map = _load_confidence_map(db, [o.price_id for o in raw_offers])
    offers = [
        OfferOut(
            price_id=o.price_id,
            pharmacy=o.pharmacy_name,
            program=o.program_name,
            amount_minor=o.amount_minor,
            confidence=confidence_map.get(
                o.price_id,
                ConfidenceOut(reports=0, success_rate=None, is_sample=False),
            ),
        )
        for o in raw_offers
    ]

    offers.sort(
        key=lambda o: (
            o.amount_minor,
            -(
                o.confidence.success_rate
                if o.confidence.success_rate is not None
                else -1.0
            ),
            o.pharmacy.lower(),
            o.pharmacy,
        )
    )

    db.add(
        Event(
            session_id=session_id,
            name="search",
            country_code=product.country_code,
        )
    )
    if offers:
        db.add(
            Event(
                session_id=session_id,
                name="price_found",
                country_code=product.country_code,
            )
        )
    db.commit()

    return QuotesResponse(
        currency=country.currency,
        offers=offers,
        suggestions=[],
    )
