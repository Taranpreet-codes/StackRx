from abc import ABC, abstractmethod
from dataclasses import dataclass

from sqlalchemy.orm import Session


@dataclass(frozen=True)
class RawOffer:
    price_id: int
    pharmacy_name: str
    program_name: str
    amount_minor: int


class PriceProvider(ABC):
    """Interface for fetching medicine price quotes."""

    @abstractmethod
    def get_offers(
        self,
        db: Session,
        *,
        country_code: str,
        product_id: int,
        quantity: int,
        postal_code: str,
    ) -> list[RawOffer]:
        """Return matching price offers for the given product, quantity, and postal code."""
