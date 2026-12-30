import uuid
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.db import Base


class Country(Base):
    __tablename__ = "countries"
    __table_args__ = (
        CheckConstraint(
            "redemption_type IN ('discount_card', 'price_slip')",
            name="ck_countries_redemption_type",
        ),
    )

    code: Mapped[str] = mapped_column(String(2), primary_key=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    redemption_type: Mapped[str] = mapped_column(Text, nullable=False)
    demo_postal_code: Mapped[str] = mapped_column(Text, nullable=False)


class Ingredient(Base):
    __tablename__ = "ingredients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, unique=True, nullable=False)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("form IN ('tablet', 'capsule')", name="ck_products_form"),
        UniqueConstraint(
            "country_code",
            "name",
            "strength",
            "form",
            name="uq_products_country_name_strength_form",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ingredient_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ingredients.id"), nullable=False
    )
    country_code: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.code"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    is_generic: Mapped[bool] = mapped_column(Boolean, nullable=False)
    strength: Mapped[str] = mapped_column(Text, nullable=False)
    form: Mapped[str] = mapped_column(Text, nullable=False)

    ingredient: Mapped[Ingredient] = relationship()


class Pharmacy(Base):
    __tablename__ = "pharmacies"
    __table_args__ = (
        UniqueConstraint("country_code", "name", name="uq_pharmacies_country_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    country_code: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.code"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    address: Mapped[str] = mapped_column(Text, nullable=False)
    postal_code: Mapped[str] = mapped_column(Text, nullable=False)


class Program(Base):
    __tablename__ = "programs"
    __table_args__ = (
        UniqueConstraint("country_code", "name", name="uq_programs_country_name"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    country_code: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.code"), nullable=False
    )
    name: Mapped[str] = mapped_column(Text, nullable=False)
    bin: Mapped[str | None] = mapped_column(Text, nullable=True)
    pcn: Mapped[str | None] = mapped_column(Text, nullable=True)
    group_code: Mapped[str | None] = mapped_column(Text, nullable=True)


class Price(Base):
    __tablename__ = "prices"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_prices_quantity_positive"),
        CheckConstraint("amount_minor > 0", name="ck_prices_amount_positive"),
        UniqueConstraint(
            "product_id",
            "pharmacy_id",
            "program_id",
            "quantity",
            name="uq_prices_product_pharmacy_program_qty",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("products.id"), nullable=False
    )
    pharmacy_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("pharmacies.id"), nullable=False
    )
    program_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("programs.id"), nullable=False
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    product: Mapped[Product] = relationship()
    pharmacy: Mapped[Pharmacy] = relationship()
    program: Mapped[Program] = relationship()


class Card(Base):
    __tablename__ = "cards"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    price_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("prices.id"), nullable=False
    )
    quoted_amount_minor: Mapped[int] = mapped_column(Integer, nullable=False)
    member_code: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    price: Mapped[Price] = relationship()


class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("paid_minor >= 0", name="ck_feedback_paid_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    card_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("cards.id"), unique=True, nullable=True
    )
    price_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("prices.id"), nullable=False
    )
    worked: Mapped[bool] = mapped_column(Boolean, nullable=False)
    paid_minor: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_sample: Mapped[bool] = mapped_column(
        Boolean, server_default="false", nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint(
            "name IN ('search', 'price_found', 'card_view', 'pickup_confirm')",
            name="ck_events_name",
        ),
    )

    id: Mapped[int] = mapped_column(
        BigInteger().with_variant(Integer, "sqlite"),
        primary_key=True,
        autoincrement=True,
    )
    session_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    country_code: Mapped[str | None] = mapped_column(String(2), nullable=True)
    card_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
