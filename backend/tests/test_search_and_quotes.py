import uuid

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Event, Feedback, Ingredient, Pharmacy, Price, Product, Program


def test_list_countries(client: TestClient) -> None:
    resp = client.get("/api/v1/countries")
    assert resp.status_code == 200
    data = resp.json()
    codes = {c["code"]: c for c in data["countries"]}
    assert "US" in codes and "IN" in codes
    assert codes["US"]["demo_postal_code"] == "10001"
    assert codes["IN"]["demo_postal_code"] == "144001"


def test_brand_search_case_insensitive(client: TestClient) -> None:
    resp = client.get("/api/v1/drugs", params={"country": "US", "q": "LIPI"})
    assert resp.status_code == 200
    results = resp.json()["results"]
    assert len(results) == 1
    assert results[0]["ingredient"] == "atorvastatin"
    assert results[0]["matched_name"] == "Lipitor"
    option_names = {opt["name"] for opt in results[0]["options"]}
    assert "Lipitor" in option_names
    assert "atorvastatin" in option_names


def test_generic_search_and_limit(client: TestClient) -> None:
    resp = client.get("/api/v1/drugs", params={"country": "US", "q": "atorva"})
    assert resp.status_code == 200
    results = resp.json()["results"]
    assert len(results) == 1
    assert results[0]["ingredient"] == "atorvastatin"

    broad = client.get("/api/v1/drugs", params={"country": "US", "q": "in"})
    assert broad.status_code == 200
    assert len(broad.json()["results"]) <= 10


def test_unknown_drug_name_and_short_query(client: TestClient) -> None:
    unknown = client.get("/api/v1/drugs", params={"country": "US", "q": "zzzznotadrug"})
    assert unknown.status_code == 200
    assert unknown.json() == {"results": []}

    short = client.get("/api/v1/drugs", params={"country": "US", "q": "a"})
    assert short.status_code == 422
    assert "error" in short.json()
    assert short.json()["error"]["code"] == "INVALID_QUERY"


def test_quotes_sort_order_and_events(client: TestClient, db_session: Session) -> None:
    lipitor = db_session.scalar(
        select(Product).where(Product.country_code == "US", Product.name == "Lipitor")
    )
    assert lipitor is not None

    session_id = str(uuid.uuid4())
    resp = client.get(
        "/api/v1/quotes",
        params={"product_id": lipitor.id, "quantity": 30, "postal_code": "10001"},
        headers={"X-Session-Id": session_id},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["currency"] == "USD"
    offers = body["offers"]
    assert len(offers) > 1

    amounts = [o["amount_minor"] for o in offers]
    assert amounts == sorted(amounts)

    events = db_session.scalars(
        select(Event).where(Event.session_id == uuid.UUID(session_id))
    ).all()
    assert {e.name for e in events} == {"search", "price_found"}


def test_quotes_tie_breaking(client: TestClient, db_session: Session) -> None:
    ing = Ingredient(name="__tie_test_ing__")
    db_session.add(ing)
    db_session.flush()

    prod = Product(
        ingredient_id=ing.id,
        country_code="US",
        name="__tie_test_drug__",
        is_generic=True,
        strength="10 mg",
        form="tablet",
    )
    ph_b = Pharmacy(
        country_code="US", name="Tie Pharmacy B", address="1 B", postal_code="90001"
    )
    ph_a = Pharmacy(
        country_code="US", name="Tie Pharmacy A", address="1 A", postal_code="90001"
    )
    ph_c = Pharmacy(
        country_code="US", name="Tie Pharmacy C", address="1 C", postal_code="90001"
    )
    prog = db_session.scalar(select(Program).where(Program.country_code == "US"))
    assert prog is not None
    db_session.add_all([prod, ph_b, ph_a, ph_c])
    db_session.flush()

    p_b = Price(
        product_id=prod.id, pharmacy_id=ph_b.id, program_id=prog.id, quantity=30, amount_minor=500
    )
    p_a = Price(
        product_id=prod.id, pharmacy_id=ph_a.id, program_id=prog.id, quantity=30, amount_minor=500
    )
    p_c = Price(
        product_id=prod.id, pharmacy_id=ph_c.id, program_id=prog.id, quantity=30, amount_minor=500
    )
    db_session.add_all([p_b, p_a, p_c])
    db_session.flush()

    db_session.add_all(
        [Feedback(price_id=p_b.id, worked=True, is_sample=True) for _ in range(5)]
    )
    db_session.commit()

    session_id = str(uuid.uuid4())
    resp = client.get(
        "/api/v1/quotes",
        params={"product_id": prod.id, "quantity": 30, "postal_code": "90001"},
        headers={"X-Session-Id": session_id},
    )
    assert resp.status_code == 200
    pharmacies = [o["pharmacy"] for o in resp.json()["offers"]]
    assert pharmacies == ["Tie Pharmacy B", "Tie Pharmacy A", "Tie Pharmacy C"]


def test_quotes_unknown_postal_code_and_invalid_quantity(
    client: TestClient, db_session: Session
) -> None:
    lipitor = db_session.scalar(
        select(Product).where(Product.country_code == "US", Product.name == "Lipitor")
    )
    assert lipitor is not None

    session_id = str(uuid.uuid4())
    empty_resp = client.get(
        "/api/v1/quotes",
        params={"product_id": lipitor.id, "quantity": 30, "postal_code": "99999"},
        headers={"X-Session-Id": session_id},
    )
    assert empty_resp.status_code == 200
    assert empty_resp.json()["offers"] == []

    events = db_session.scalars(
        select(Event).where(Event.session_id == uuid.UUID(session_id))
    ).all()
    assert [e.name for e in events] == ["search"]

    bad_qty = client.get(
        "/api/v1/quotes",
        params={"product_id": lipitor.id, "quantity": 0, "postal_code": "10001"},
    )
    assert bad_qty.status_code == 422
    assert bad_qty.json()["error"]["code"] == "INVALID_QUANTITY"

    non_int_qty = client.get(
        "/api/v1/quotes",
        params={"product_id": lipitor.id, "quantity": "abc", "postal_code": "10001"},
    )
    assert non_int_qty.status_code == 422
    assert "error" in non_int_qty.json()
