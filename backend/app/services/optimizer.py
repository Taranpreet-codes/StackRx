from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Ingredient, Product
from app.providers.base import PriceProvider
from app.schemas import OfferOut, SuggestionOut


def get_suggestions(
    db: Session,
    *,
    provider: PriceProvider,
    product: Product,
    quantity: int,
    postal_code: str,
    offers: list[OfferOut],
) -> list[SuggestionOut]:
    """Compute generic and 90-day quantity savings suggestions."""
    if not offers:
        return []

    suggestions: list[SuggestionOut] = []
    cheapest_current = min(o.amount_minor for o in offers)

    # 1. Generic suggestion: only when a brand is selected, same ingredient/strength/form/country/qty/postal.
    if not product.is_generic:
        generics = db.scalars(
            select(Product).where(
                Product.ingredient_id == product.ingredient_id,
                Product.country_code == product.country_code,
                Product.strength == product.strength,
                Product.form == product.form,
                Product.is_generic.is_(True),
            )
        ).all()

        best_generic: tuple[int, int] | None = None  # (amount_minor, product_id)
        for gen in generics:
            gen_offers = provider.get_offers(
                db,
                country_code=product.country_code,
                product_id=gen.id,
                quantity=quantity,
                postal_code=postal_code,
            )
            if gen_offers:
                min_gen = min(o.amount_minor for o in gen_offers)
                if best_generic is None or min_gen < best_generic[0]:
                    best_generic = (min_gen, gen.id)

        if best_generic is not None and best_generic[0] < cheapest_current:
            ingredient = db.get(Ingredient, product.ingredient_id)
            ingredient_name = ingredient.name if ingredient else "generic"
            suggestions.append(
                SuggestionOut(
                    type="generic",
                    product_id=best_generic[1],
                    quantity=quantity,
                    savings_minor=cheapest_current - best_generic[0],
                    message=(
                        f"Generic {ingredient_name} may cost less. "
                        "Ask your doctor or pharmacist whether you can switch."
                    ),
                )
            )

    # 2. Quantity suggestion: only when 30 is selected; savings = 3*S30 - S90 >= 5% of 3*S30.
    if quantity == 30:
        offers_90 = provider.get_offers(
            db,
            country_code=product.country_code,
            product_id=product.id,
            quantity=90,
            postal_code=postal_code,
        )
        if offers_90:
            s30 = cheapest_current
            s90 = min(o.amount_minor for o in offers_90)
            three_x_30 = 3 * s30
            savings = three_x_30 - s90
            if savings > 0 and savings * 20 >= three_x_30:
                unit = "capsules" if product.form == "capsule" else "tablets"
                suggestions.append(
                    SuggestionOut(
                        type="quantity",
                        product_id=product.id,
                        quantity=90,
                        savings_minor=savings,
                        message=(
                            f"90 {unit} may cost less than buying 30 three times. "
                            "Needs a prescription for this quantity. Ask your doctor."
                        ),
                    )
                )

    return suggestions
