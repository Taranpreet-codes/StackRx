from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Pharmacy, Price, Program
from app.providers.base import PriceProvider, RawOffer


class MockProvider(PriceProvider):
    """Reads mock demo prices from the local database."""

    def get_offers(
        self,
        db: Session,
        *,
        country_code: str,
        product_id: int,
        quantity: int,
        postal_code: str,
    ) -> list[RawOffer]:
        stmt = (
            select(
                Price.id,
                Pharmacy.name,
                Program.name,
                Price.amount_minor,
            )
            .join(Pharmacy, Price.pharmacy_id == Pharmacy.id)
            .join(Program, Price.program_id == Program.id)
            .where(
                Price.product_id == product_id,
                Price.quantity == quantity,
                Pharmacy.country_code == country_code,
                Pharmacy.postal_code == postal_code,
            )
        )
        rows = db.execute(stmt).all()
        return [
            RawOffer(
                price_id=price_id,
                pharmacy_name=pharmacy_name,
                program_name=program_name,
                amount_minor=amount_minor,
            )
            for price_id, pharmacy_name, program_name, amount_minor in rows
        ]
