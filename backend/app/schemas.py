import uuid
from typing import Literal, Union

from pydantic import BaseModel


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class CountryOut(BaseModel):
    code: str
    currency: str
    redemption_type: str
    demo_postal_code: str


class CountriesResponse(BaseModel):
    countries: list[CountryOut]


class DrugOptionOut(BaseModel):
    product_id: int
    name: str
    is_generic: bool
    strength: str
    form: str
    quantities: list[int]


class DrugSearchItemOut(BaseModel):
    ingredient_id: int
    ingredient: str
    matched_name: str
    options: list[DrugOptionOut]


class DrugSearchResponse(BaseModel):
    results: list[DrugSearchItemOut]


class ConfidenceOut(BaseModel):
    reports: int
    success_rate: float | None
    is_sample: bool


class OfferOut(BaseModel):
    price_id: int
    pharmacy: str
    program: str
    amount_minor: int
    confidence: ConfidenceOut


class SuggestionOut(BaseModel):
    type: str
    product_id: int
    quantity: int
    savings_minor: int
    message: str


class QuotesResponse(BaseModel):
    currency: str
    medicine: str
    offers: list[OfferOut]
    suggestions: list[SuggestionOut]


class CardCreateIn(BaseModel):
    price_id: int


class CardCreateOut(BaseModel):
    card_id: uuid.UUID


class DiscountCardOut(BaseModel):
    type: Literal["discount_card"]
    medicine: str
    quantity: int
    pharmacy: str
    amount_minor: int
    currency: str
    bin: str
    pcn: str
    group: str
    member_id: str
    script: str
    demo: bool


class PriceSlipOut(BaseModel):
    type: Literal["price_slip"]
    medicine: str
    quantity: int
    pharmacy: str
    amount_minor: int
    currency: str
    reference_code: str
    script: str
    demo: bool


CardOut = Union[DiscountCardOut, PriceSlipOut]


class EventIn(BaseModel):
    name: str
    card_id: uuid.UUID | None = None


class FeedbackIn(BaseModel):
    worked: bool
    paid_minor: int | None = None


class FunnelStepOut(BaseModel):
    name: str
    unique_sessions: int


class FunnelResponse(BaseModel):
    steps: list[FunnelStepOut]

