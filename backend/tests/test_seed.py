from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from app.db import Base, create_db_engine
from app.models import (
    Country,
    Feedback,
    Ingredient,
    Pharmacy,
    Price,
    Product,
    Program,
)
from app.seed.seed import seed


def _make_memory_session() -> Session:
    engine = create_db_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionMaker = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SessionMaker()


def _table_counts(db: Session) -> dict[str, int]:
    return {
        "countries": db.scalar(select(func.count()).select_from(Country)) or 0,
        "ingredients": db.scalar(select(func.count()).select_from(Ingredient)) or 0,
        "products": db.scalar(select(func.count()).select_from(Product)) or 0,
        "pharmacies": db.scalar(select(func.count()).select_from(Pharmacy)) or 0,
        "programs": db.scalar(select(func.count()).select_from(Program)) or 0,
        "prices": db.scalar(select(func.count()).select_from(Price)) or 0,
        "feedback": db.scalar(select(func.count()).select_from(Feedback)) or 0,
    }


def test_seed_is_idempotent() -> None:
    with _make_memory_session() as db:
        seed(db)
        first_counts = _table_counts(db)

        assert first_counts["countries"] == 2
        assert first_counts["ingredients"] == 20
        assert first_counts["pharmacies"] == 10
        assert first_counts["programs"] == 6
        assert first_counts["products"] == 80
        assert first_counts["prices"] > 0
        assert first_counts["feedback"] > 0

        seed(db)
        second_counts = _table_counts(db)
        assert second_counts == first_counts


def test_seed_includes_required_demo_cases() -> None:
    with _make_memory_session() as db:
        seed(db)

        # 1. At least one brand where the generic is cheaper (same ingredient, country, strength, form, qty)
        brand = db.scalar(
            select(Product).where(Product.country_code == "US", Product.is_generic.is_(False))
        )
        assert brand is not None
        generic = db.scalar(
            select(Product).where(
                Product.country_code == brand.country_code,
                Product.ingredient_id == brand.ingredient_id,
                Product.strength == brand.strength,
                Product.form == brand.form,
                Product.is_generic.is_(True),
            )
        )
        assert generic is not None
        brand_min_30 = db.scalar(
            select(func.min(Price.amount_minor)).where(
                Price.product_id == brand.id, Price.quantity == 30
            )
        )
        generic_min_30 = db.scalar(
            select(func.min(Price.amount_minor)).where(
                Price.product_id == generic.id, Price.quantity == 30
            )
        )
        assert brand_min_30 is not None and generic_min_30 is not None
        assert generic_min_30 < brand_min_30

        # 2. At least one product where 90 saves >= 5% vs 3 x 30
        s30 = db.scalar(
            select(func.min(Price.amount_minor)).where(
                Price.product_id == generic.id, Price.quantity == 30
            )
        )
        s90 = db.scalar(
            select(func.min(Price.amount_minor)).where(
                Price.product_id == generic.id, Price.quantity == 90
            )
        )
        assert s30 is not None and s90 is not None
        assert (3 * s30 - s90) * 100 >= 5 * (3 * s30)

        # 3. At least one offer with 0 reports and one with >= 5 reports
        report_counts = dict(
            db.execute(
                select(Feedback.price_id, func.count(Feedback.id)).group_by(Feedback.price_id)
            ).all()
        )
        all_price_ids = db.scalars(select(Price.id)).all()
        zero_report_prices = [pid for pid in all_price_ids if pid not in report_counts]
        five_plus_prices = [pid for pid, cnt in report_counts.items() if cnt >= 5]

        assert len(zero_report_prices) >= 1
        assert len(five_plus_prices) >= 1
        assert db.scalar(select(func.count()).where(Feedback.is_sample.is_(False))) == 0
