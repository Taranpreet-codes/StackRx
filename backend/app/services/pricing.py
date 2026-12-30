import uuid

from sqlalchemy.orm import Session

from app.errors import ApiError
from app.models import Country, Event, Ingredient, Product
from app.providers.base import PriceProvider
from app.schemas import ConfidenceOut, OfferOut, QuotesResponse
from app.services.confidence import get_confidence_map
from app.services.optimizer import get_suggestions


def format_medicine_label(
    product_name: str,
    ingredient_name: str,
    is_generic: bool,
    strength: str,
    form: str,
) -> str:
    """Format product as 'atorvastatin (generic) ...' or 'Lipitor (atorvastatin) ...'."""
    label = (
        f"{product_name} (generic)"
        if is_generic
        else f"{product_name} ({ingredient_name})"
    )
    return f"{label} {strength} {form}"


def get_quotes(
    db: Session,
    *,
    provider: PriceProvider,
    product_id: int,
    quantity: int,
    postal_code: str,
    session_id: uuid.UUID,
) -> QuotesResponse:
    """Fetch, sort, and return price offers + suggestions while recording search funnel events."""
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

    confidence_map = get_confidence_map(db, [o.price_id for o in raw_offers])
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

    suggestions = get_suggestions(
        db,
        provider=provider,
        product=product,
        quantity=quantity,
        postal_code=clean_postal,
        offers=offers,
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

    ingredient = db.get(Ingredient, product.ingredient_id)
    ingredient_name = ingredient.name if ingredient else product.name
    medicine_label = format_medicine_label(
        product.name,
        ingredient_name,
        product.is_generic,
        product.strength,
        product.form,
    )

    return QuotesResponse(
        currency=country.currency,
        medicine=medicine_label,
        offers=offers,
        suggestions=suggestions,
    )
