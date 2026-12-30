import random

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import (
    Country,
    Feedback,
    Ingredient,
    Pharmacy,
    Price,
    Product,
    Program,
)
from app.seed.data.catalog import COUNTRIES, MEDICINES, PHARMACIES, PROGRAMS


def _get_or_create_country(db: Session, data: dict) -> Country:
    obj = db.get(Country, data["code"])
    if obj is None:
        obj = Country(**data)
        db.add(obj)
        db.flush()
    return obj


def _get_or_create_ingredient(db: Session, name: str) -> Ingredient:
    obj = db.scalar(select(Ingredient).where(Ingredient.name == name))
    if obj is None:
        obj = Ingredient(name=name)
        db.add(obj)
        db.flush()
    return obj


def _get_or_create_product(
    db: Session,
    *,
    ingredient_id: int,
    country_code: str,
    name: str,
    is_generic: bool,
    strength: str,
    form: str,
) -> Product:
    obj = db.scalar(
        select(Product).where(
            Product.country_code == country_code,
            Product.name == name,
            Product.strength == strength,
            Product.form == form,
        )
    )
    if obj is None:
        obj = Product(
            ingredient_id=ingredient_id,
            country_code=country_code,
            name=name,
            is_generic=is_generic,
            strength=strength,
            form=form,
        )
        db.add(obj)
        db.flush()
    return obj


def _get_or_create_pharmacy(
    db: Session,
    *,
    country_code: str,
    name: str,
    address: str,
    postal_code: str,
) -> Pharmacy:
    obj = db.scalar(
        select(Pharmacy).where(
            Pharmacy.country_code == country_code,
            Pharmacy.name == name,
        )
    )
    if obj is None:
        obj = Pharmacy(
            country_code=country_code,
            name=name,
            address=address,
            postal_code=postal_code,
        )
        db.add(obj)
        db.flush()
    return obj


def _get_or_create_program(
    db: Session,
    *,
    country_code: str,
    name: str,
    bin: str | None,
    pcn: str | None,
    group_code: str | None,
) -> Program:
    obj = db.scalar(
        select(Program).where(
            Program.country_code == country_code,
            Program.name == name,
        )
    )
    if obj is None:
        obj = Program(
            country_code=country_code,
            name=name,
            bin=bin,
            pcn=pcn,
            group_code=group_code,
        )
        db.add(obj)
        db.flush()
    return obj


def _get_or_create_price(
    db: Session,
    *,
    product_id: int,
    pharmacy_id: int,
    program_id: int,
    quantity: int,
    amount_minor: int,
) -> Price:
    obj = db.scalar(
        select(Price).where(
            Price.product_id == product_id,
            Price.pharmacy_id == pharmacy_id,
            Price.program_id == program_id,
            Price.quantity == quantity,
        )
    )
    if obj is None:
        obj = Price(
            product_id=product_id,
            pharmacy_id=pharmacy_id,
            program_id=program_id,
            quantity=quantity,
            amount_minor=amount_minor,
        )
        db.add(obj)
        db.flush()
    return obj


def _seed_sample_feedback(db: Session, prices: list[Price], rng: random.Random) -> None:
    """Seed deterministic sample feedback with 0, 1-4, and >=5 report tiers."""
    for idx, price in enumerate(prices):
        existing = db.scalar(
            select(Feedback.id).where(
                Feedback.price_id == price.id,
                Feedback.is_sample.is_(True),
            )
        )
        if existing is not None:
            continue

        bucket = idx % 3
        if bucket == 0:
            # 0 reports
            continue
        elif bucket == 1:
            # 3 reports (< 5 -> "Not enough reports")
            report_count = 3
        else:
            # 6 reports (>= 5 -> shows success rate)
            report_count = 6

        for r in range(report_count):
            worked = not (report_count >= 5 and r == report_count - 1 and rng.random() < 0.4)
            db.add(
                Feedback(
                    card_id=None,
                    price_id=price.id,
                    worked=worked,
                    paid_minor=price.amount_minor if worked else None,
                    is_sample=True,
                )
            )


def seed(db: Session) -> None:
    """Populate demo countries, medicines, pharmacies, programs, prices, and sample feedback."""
    rng = random.Random(42)

    for country_data in COUNTRIES:
        _get_or_create_country(db, country_data)

    pharmacies_by_country: dict[str, list[Pharmacy]] = {}
    for country_code, items in PHARMACIES.items():
        pharmacies_by_country[country_code] = [
            _get_or_create_pharmacy(
                db,
                country_code=country_code,
                name=name,
                address=address,
                postal_code=postal_code,
            )
            for name, address, postal_code in items
        ]

    programs_by_country: dict[str, list[Program]] = {}
    for country_code, items in PROGRAMS.items():
        programs_by_country[country_code] = [
            _get_or_create_program(
                db,
                country_code=country_code,
                name=name,
                bin=bin_code,
                pcn=pcn,
                group_code=group_code,
            )
            for name, bin_code, pcn, group_code in items
        ]

    created_prices: list[Price] = []
    for med in MEDICINES:
        ingredient = _get_or_create_ingredient(db, med["ingredient"])

        country_specs = [
            ("US", med["us_brand"], med["us_generic_base"]),
            ("IN", med["in_brand"], med["in_generic_base"]),
        ]
        for country_code, brand_name, generic_base in country_specs:
            generic_product = _get_or_create_product(
                db,
                ingredient_id=ingredient.id,
                country_code=country_code,
                name=med["ingredient"],
                is_generic=True,
                strength=med["strength"],
                form=med["form"],
            )
            brand_product = _get_or_create_product(
                db,
                ingredient_id=ingredient.id,
                country_code=country_code,
                name=brand_name,
                is_generic=False,
                strength=med["strength"],
                form=med["form"],
            )

            for product, base_price in (
                (generic_product, generic_base),
                (brand_product, int(generic_base * 3.8)),
            ):
                for pharmacy in pharmacies_by_country[country_code]:
                    for program in programs_by_country[country_code]:
                        factor_30 = rng.uniform(0.85, 1.20)
                        amount_30 = max(100, int(round(base_price * factor_30)))
                        # 90-day supply saves ~10-18% vs 3x 30-day supply
                        factor_90 = rng.uniform(2.45, 2.70)
                        amount_90 = max(100, int(round(amount_30 * factor_90)))

                        p30 = _get_or_create_price(
                            db,
                            product_id=product.id,
                            pharmacy_id=pharmacy.id,
                            program_id=program.id,
                            quantity=30,
                            amount_minor=amount_30,
                        )
                        p90 = _get_or_create_price(
                            db,
                            product_id=product.id,
                            pharmacy_id=pharmacy.id,
                            program_id=program.id,
                            quantity=90,
                            amount_minor=amount_90,
                        )
                        created_prices.extend([p30, p90])

    _seed_sample_feedback(db, created_prices, rng)
    db.commit()


def main() -> None:
    with SessionLocal() as db:
        seed(db)


if __name__ == "__main__":
    main()
