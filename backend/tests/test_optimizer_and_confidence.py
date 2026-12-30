import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Feedback, Ingredient, Pharmacy, Price, Product, Program


def _setup_custom_drug(
    db: Session,
    *,
    tag: str,
    postal_code: str,
    s30: int,
    s90: int,
    is_generic: bool = True,
    strength: str = "10 mg",
    form: str = "tablet",
    ingredient: Ingredient | None = None,
) -> tuple[Product, Price]:
    if ingredient is None:
        ingredient = Ingredient(name=f"__opt_ing_{tag}__")
        db.add(ingredient)
        db.flush()

    prod = Product(
        ingredient_id=ingredient.id,
        country_code="US",
        name=f"__opt_prod_{tag}__",
        is_generic=is_generic,
        strength=strength,
        form=form,
    )
    pharmacy = Pharmacy(
        country_code="US",
        name=f"__opt_pharm_{tag}__",
        address="1 Test Way",
        postal_code=postal_code,
    )
    program = db.scalar(select(Program).where(Program.country_code == "US"))
    assert program is not None
    db.add_all([prod, pharmacy])
    db.flush()

    p30 = Price(
        product_id=prod.id,
        pharmacy_id=pharmacy.id,
        program_id=program.id,
        quantity=30,
        amount_minor=s30,
    )
    p90 = Price(
        product_id=prod.id,
        pharmacy_id=pharmacy.id,
        program_id=program.id,
        quantity=90,
        amount_minor=s90,
    )
    db.add_all([p30, p90])
    db.commit()
    return prod, p30


def test_quantity_savings_five_percent_boundary(
    client: TestClient, db_session: Session
) -> None:
    # 3 * 1000 = 3000; 5% of 3000 = 150.
    # Just below 5%: savings = 149 (S90 = 2851) -> no suggestion
    below, _ = _setup_custom_drug(
        db_session, tag="below5", postal_code="91001", s30=1000, s90=2851
    )
    resp_below = client.get(
        "/api/v1/quotes",
        params={"product_id": below.id, "quantity": 30, "postal_code": "91001"},
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert resp_below.status_code == 200
    assert resp_below.json()["suggestions"] == []

    # Exactly 5%: savings = 150 (S90 = 2850) -> shown
    exact, _ = _setup_custom_drug(
        db_session, tag="at5", postal_code="91002", s30=1000, s90=2850
    )
    resp_exact = client.get(
        "/api/v1/quotes",
        params={"product_id": exact.id, "quantity": 30, "postal_code": "91002"},
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert resp_exact.status_code == 200
    sugs_exact = resp_exact.json()["suggestions"]
    assert len(sugs_exact) == 1
    assert sugs_exact[0]["type"] == "quantity"
    assert sugs_exact[0]["quantity"] == 90
    assert sugs_exact[0]["savings_minor"] == 150
    assert (
        sugs_exact[0]["message"]
        == "90 tablets may cost less than buying 30 three times. Needs a prescription for this quantity. Ask your doctor."
    )

    # Above 5% with capsule form -> uses "capsules"
    above, _ = _setup_custom_drug(
        db_session, tag="above5", postal_code="91003", s30=1000, s90=2849, form="capsule"
    )
    resp_above = client.get(
        "/api/v1/quotes",
        params={"product_id": above.id, "quantity": 30, "postal_code": "91003"},
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert resp_above.status_code == 200
    sugs_above = resp_above.json()["suggestions"]
    assert len(sugs_above) == 1
    assert sugs_above[0]["savings_minor"] == 151
    assert (
        sugs_above[0]["message"]
        == "90 capsules may cost less than buying 30 three times. Needs a prescription for this quantity. Ask your doctor."
    )

    # Selecting 90 does not show quantity suggestion
    resp_90 = client.get(
        "/api/v1/quotes",
        params={"product_id": above.id, "quantity": 90, "postal_code": "91003"},
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert resp_90.status_code == 200
    assert resp_90.json()["suggestions"] == []


def test_confidence_four_vs_five_reports(
    client: TestClient, db_session: Session
) -> None:
    prod4, p4 = _setup_custom_drug(
        db_session, tag="conf4", postal_code="92001", s30=500, s90=1500
    )
    for _ in range(4):
        db_session.add(Feedback(price_id=p4.id, worked=True, is_sample=False))
    db_session.commit()

    resp4 = client.get(
        "/api/v1/quotes",
        params={"product_id": prod4.id, "quantity": 30, "postal_code": "92001"},
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert resp4.status_code == 200
    conf4 = resp4.json()["offers"][0]["confidence"]
    assert conf4 == {"reports": 4, "success_rate": None, "is_sample": False}

    prod5, p5 = _setup_custom_drug(
        db_session, tag="conf5", postal_code="92002", s30=500, s90=1500
    )
    # 4 worked + 1 failed = 0.8 success rate; 1 sample row -> is_sample=True
    db_session.add(Feedback(price_id=p5.id, worked=True, is_sample=True))
    for _ in range(3):
        db_session.add(Feedback(price_id=p5.id, worked=True, is_sample=False))
    db_session.add(Feedback(price_id=p5.id, worked=False, is_sample=False))
    db_session.commit()

    resp5 = client.get(
        "/api/v1/quotes",
        params={"product_id": prod5.id, "quantity": 30, "postal_code": "92002"},
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert resp5.status_code == 200
    conf5 = resp5.json()["offers"][0]["confidence"]
    assert conf5 == {"reports": 5, "success_rate": 0.8, "is_sample": True}


def test_generic_suggestion_requires_same_strength_and_form(
    client: TestClient, db_session: Session
) -> None:
    ing = Ingredient(name="__gen_match_ing__")
    db_session.add(ing)
    db_session.flush()

    brand, _ = _setup_custom_drug(
        db_session,
        tag="brand_20tab",
        postal_code="93001",
        s30=2000,
        s90=6000,
        is_generic=False,
        strength="20 mg",
        form="tablet",
        ingredient=ing,
    )
    # Cheaper generics with DIFFERENT strength or DIFFERENT form -> must NOT be suggested
    _setup_custom_drug(
        db_session,
        tag="gen_10tab",
        postal_code="93001",
        s30=300,
        s90=900,
        is_generic=True,
        strength="10 mg",
        form="tablet",
        ingredient=ing,
    )
    _setup_custom_drug(
        db_session,
        tag="gen_20cap",
        postal_code="93001",
        s30=300,
        s90=900,
        is_generic=True,
        strength="20 mg",
        form="capsule",
        ingredient=ing,
    )

    resp_no_match = client.get(
        "/api/v1/quotes",
        params={"product_id": brand.id, "quantity": 30, "postal_code": "93001"},
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert resp_no_match.status_code == 200
    assert resp_no_match.json()["suggestions"] == []

    # Now add a cheaper generic with the EXACT same strength and form -> MUST be suggested
    gen_match, _ = _setup_custom_drug(
        db_session,
        tag="gen_20tab",
        postal_code="93001",
        s30=700,
        s90=2100,
        is_generic=True,
        strength="20 mg",
        form="tablet",
        ingredient=ing,
    )

    resp_match = client.get(
        "/api/v1/quotes",
        params={"product_id": brand.id, "quantity": 30, "postal_code": "93001"},
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert resp_match.status_code == 200
    sugs = resp_match.json()["suggestions"]
    assert len(sugs) == 1
    assert sugs[0]["type"] == "generic"
    assert sugs[0]["product_id"] == gen_match.id
    assert sugs[0]["savings_minor"] == 1300
    assert "Ask your doctor or pharmacist" in sugs[0]["message"]
