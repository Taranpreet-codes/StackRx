from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import ApiError
from app.models import Country, Ingredient, Price, Product
from app.schemas import (
    CountriesResponse,
    CountryOut,
    DrugOptionOut,
    DrugSearchItemOut,
    DrugSearchResponse,
)

router = APIRouter(tags=["drugs"])


@router.get("/countries", response_model=CountriesResponse)
def list_countries(db: Session = Depends(get_db)) -> CountriesResponse:
    """Return supported countries and their demo postal codes."""
    rows = db.scalars(select(Country).order_by(Country.code)).all()
    return CountriesResponse(
        countries=[
            CountryOut(
                code=c.code,
                currency=c.currency,
                redemption_type=c.redemption_type,
                demo_postal_code=c.demo_postal_code,
            )
            for c in rows
        ]
    )


@router.get("/drugs", response_model=DrugSearchResponse)
def search_drugs(
    country: str = Query(..., min_length=2, max_length=2),
    q: str = Query(...),
    db: Session = Depends(get_db),
) -> DrugSearchResponse:
    """Search medicines by brand or generic name (case-insensitive, min 2 chars, max 10 results)."""
    country_code = country.strip().upper()
    if db.get(Country, country_code) is None:
        raise ApiError(404, "COUNTRY_NOT_FOUND", f"Country '{country_code}' not found.")

    query_text = q.strip()
    if len(query_text) < 2:
        raise ApiError(
            422,
            "INVALID_QUERY",
            "Search query must be at least 2 characters.",
        )

    pattern = f"%{query_text}%"
    matched_rows = db.execute(
        select(Product, Ingredient)
        .join(Ingredient, Product.ingredient_id == Ingredient.id)
        .where(
            Product.country_code == country_code,
            or_(
                Product.name.ilike(pattern),
                Ingredient.name.ilike(pattern),
            ),
        )
        .order_by(Ingredient.name, Product.is_generic, Product.name)
    ).all()

    grouped: dict[int, tuple[Ingredient, str]] = {}
    q_lower = query_text.lower()
    for product, ingredient in matched_rows:
        if ingredient.id not in grouped:
            matched_name = (
                product.name
                if q_lower in product.name.lower()
                else ingredient.name
            )
            grouped[ingredient.id] = (ingredient, matched_name)
        elif q_lower in product.name.lower():
            # Prefer a brand/product name match if the first match was via ingredient
            existing_ing, existing_match = grouped[ingredient.id]
            if existing_match == existing_ing.name:
                grouped[ingredient.id] = (existing_ing, product.name)

    results: list[DrugSearchItemOut] = []
    for ingredient_id, (ingredient, matched_name) in list(grouped.items())[:10]:
        products = db.scalars(
            select(Product)
            .where(
                Product.country_code == country_code,
                Product.ingredient_id == ingredient_id,
            )
            .order_by(Product.is_generic, Product.name, Product.strength, Product.form)
        ).all()
        # Put the product matching matched_name first so brand searches preselect the brand
        products = sorted(
            products,
            key=lambda p: (
                0 if p.name.lower() == matched_name.lower() else 1,
                p.is_generic,
                p.name,
            ),
        )

        product_ids = [p.id for p in products]
        qty_rows = db.execute(
            select(Price.product_id, Price.quantity)
            .where(Price.product_id.in_(product_ids))
            .distinct()
            .order_by(Price.quantity)
        ).all()
        qty_map: dict[int, list[int]] = {}
        for pid, qty in qty_rows:
            qty_map.setdefault(pid, []).append(qty)

        options = [
            DrugOptionOut(
                product_id=p.id,
                name=p.name,
                is_generic=p.is_generic,
                strength=p.strength,
                form=p.form,
                quantities=qty_map.get(p.id, []),
            )
            for p in products
        ]
        results.append(
            DrugSearchItemOut(
                ingredient_id=ingredient.id,
                ingredient=ingredient.name,
                matched_name=matched_name,
                options=options,
            )
        )

    return DrugSearchResponse(results=results)
