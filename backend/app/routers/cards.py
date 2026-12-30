import secrets
import string
import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import Card, Country, Ingredient, Pharmacy, Price, Product, Program
from app.services.pricing import format_medicine_label
from app.schemas import (
    CardCreateIn,
    CardCreateOut,
    CardOut,
    DiscountCardOut,
    PriceSlipOut,
)

router = APIRouter(tags=["cards"])
_CODE_ALPHABET = string.ascii_uppercase + string.digits


def _generate_member_code(redemption_type: str) -> str:
    suffix = "".join(secrets.choice(_CODE_ALPHABET) for _ in range(6))
    prefix = "DEMO" if redemption_type == "discount_card" else "SLIP"
    return f"{prefix}-{suffix}"


@router.post("/cards", response_model=CardCreateOut, status_code=status.HTTP_201_CREATED)
def create_card(payload: CardCreateIn, db: Session = Depends(get_db)) -> CardCreateOut:
    """Create a pharmacy discount card or price slip locked to the quoted price."""
    price = db.get(Price, payload.price_id)
    if price is None:
        raise ApiError(404, "PRICE_NOT_FOUND", "Price offer not found.")

    product = db.get(Product, price.product_id)
    country = db.get(Country, product.country_code) if product else None
    if product is None or country is None:
        raise ApiError(404, "PRICE_NOT_FOUND", "Price offer not found.")

    card = Card(
        id=uuid.uuid4(),
        price_id=price.id,
        quoted_amount_minor=price.amount_minor,
        member_code=_generate_member_code(country.redemption_type),
    )
    db.add(card)
    db.commit()
    return CardCreateOut(card_id=card.id)


@router.get("/cards/{card_id}", response_model=CardOut)
def get_card(card_id: str, db: Session = Depends(get_db)) -> CardOut:
    """Return a US discount_card or India price_slip for display at the counter."""
    try:
        card_uuid = uuid.UUID(card_id)
    except ValueError as exc:
        raise ApiError(422, "INVALID_CARD_ID", "Invalid card ID.") from exc

    card = db.get(Card, card_uuid)
    if card is None:
        raise ApiError(404, "CARD_NOT_FOUND", "Card not found.")

    price = db.get(Price, card.price_id)
    if price is None:
        raise ApiError(404, "CARD_NOT_FOUND", "Card not found.")

    product = db.get(Product, price.product_id)
    pharmacy = db.get(Pharmacy, price.pharmacy_id)
    program = db.get(Program, price.program_id)
    country = db.get(Country, product.country_code) if product else None
    if not (product and pharmacy and program and country):
        raise ApiError(404, "CARD_NOT_FOUND", "Card not found.")

    ingredient = db.get(Ingredient, product.ingredient_id)
    ingredient_name = ingredient.name if ingredient else product.name
    medicine = format_medicine_label(
        product.name,
        ingredient_name,
        product.is_generic,
        product.strength,
        product.form,
    )

    if country.redemption_type == "discount_card":
        return DiscountCardOut(
            type="discount_card",
            medicine=medicine,
            quantity=price.quantity,
            pharmacy=pharmacy.name,
            amount_minor=card.quoted_amount_minor,
            currency=country.currency,
            bin=program.bin or "000000",
            pcn=program.pcn or "DEMO",
            group=program.group_code or "DEMO",
            member_id=card.member_code,
            script="Please run this discount card instead of my insurance.",
            demo=True,
        )

    return PriceSlipOut(
        type="price_slip",
        medicine=medicine,
        quantity=price.quantity,
        pharmacy=pharmacy.name,
        amount_minor=card.quoted_amount_minor,
        currency=country.currency,
        reference_code=card.member_code,
        script="Please confirm the price for this medicine.",
        demo=True,
    )
