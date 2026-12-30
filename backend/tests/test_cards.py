import uuid

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Event, Price, Product


def test_us_discount_card_and_price_lock(
    client: TestClient, db_session: Session
) -> None:
    us_price = db_session.scalar(
        select(Price)
        .join(Product, Price.product_id == Product.id)
        .where(Product.country_code == "US", Price.quantity == 30)
    )
    assert us_price is not None
    original_amount = us_price.amount_minor

    create_resp = client.post("/api/v1/cards", json={"price_id": us_price.id})
    assert create_resp.status_code == 201
    card_id = create_resp.json()["card_id"]

    # Mutate price afterwards; card must keep the quoted price at creation
    us_price.amount_minor = original_amount + 500
    db_session.commit()

    get_resp = client.get(f"/api/v1/cards/{card_id}")
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["type"] == "discount_card"
    assert data["currency"] == "USD"
    assert data["amount_minor"] == original_amount
    assert data["bin"] == "000000"
    assert data["pcn"] == "DEMO"
    assert data["group"] == "DEMO"
    assert data["member_id"].startswith("DEMO-")
    assert len(data["member_id"]) == 11
    assert data["script"] == "Please run this discount card instead of my insurance."
    assert data["demo"] is True


def test_india_price_slip_has_no_bin_or_pcn(
    client: TestClient, db_session: Session
) -> None:
    in_price = db_session.scalar(
        select(Price)
        .join(Product, Price.product_id == Product.id)
        .where(Product.country_code == "IN", Price.quantity == 30)
    )
    assert in_price is not None

    create_resp = client.post("/api/v1/cards", json={"price_id": in_price.id})
    assert create_resp.status_code == 201
    card_id = create_resp.json()["card_id"]

    get_resp = client.get(f"/api/v1/cards/{card_id}")
    assert get_resp.status_code == 200
    data = get_resp.json()
    assert data["type"] == "price_slip"
    assert data["currency"] == "INR"
    assert data["reference_code"].startswith("SLIP-")
    assert len(data["reference_code"]) == 11
    assert data["script"] == "Please confirm the price for this medicine."
    assert data["demo"] is True
    assert "bin" not in data
    assert "pcn" not in data
    assert "group" not in data
    assert "member_id" not in data


def test_unknown_and_invalid_card_id(client: TestClient) -> None:
    missing = client.get(f"/api/v1/cards/{uuid.uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "CARD_NOT_FOUND"

    invalid = client.get("/api/v1/cards/not-a-uuid")
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "INVALID_CARD_ID"

    missing_price = client.post("/api/v1/cards", json={"price_id": 9999999})
    assert missing_price.status_code == 404
    assert missing_price.json()["error"]["code"] == "PRICE_NOT_FOUND"


def test_card_view_recorded_once_per_session_and_card(
    client: TestClient, db_session: Session
) -> None:
    us_price = db_session.scalar(
        select(Price)
        .join(Product, Price.product_id == Product.id)
        .where(Product.country_code == "US")
    )
    assert us_price is not None
    card_id = client.post("/api/v1/cards", json={"price_id": us_price.id}).json()[
        "card_id"
    ]

    session_1 = str(uuid.uuid4())
    session_2 = str(uuid.uuid4())

    r1 = client.post(
        "/api/v1/events",
        json={"name": "card_view", "card_id": card_id},
        headers={"X-Session-Id": session_1},
    )
    r2 = client.post(
        "/api/v1/events",
        json={"name": "card_view", "card_id": card_id},
        headers={"X-Session-Id": session_1},
    )
    r3 = client.post(
        "/api/v1/events",
        json={"name": "card_view", "card_id": card_id},
        headers={"X-Session-Id": session_2},
    )
    assert r1.status_code == 202
    assert r2.status_code == 202
    assert r3.status_code == 202

    count_s1 = db_session.scalar(
        select(func.count())
        .select_from(Event)
        .where(
            Event.session_id == uuid.UUID(session_1),
            Event.name == "card_view",
            Event.card_id == uuid.UUID(card_id),
        )
    )
    count_s2 = db_session.scalar(
        select(func.count())
        .select_from(Event)
        .where(
            Event.session_id == uuid.UUID(session_2),
            Event.name == "card_view",
            Event.card_id == uuid.UUID(card_id),
        )
    )
    assert count_s1 == 1
    assert count_s2 == 1


def test_brand_search_preserves_brand_through_card(client: TestClient) -> None:
    search_resp = client.get("/api/v1/drugs", params={"country": "US", "q": "lipi"})
    assert search_resp.status_code == 200
    item = search_resp.json()["results"][0]
    assert item["matched_name"] == "Lipitor"
    first_opt = item["options"][0]
    assert first_opt["name"] == "Lipitor"
    assert first_opt["is_generic"] is False

    quotes_resp = client.get(
        "/api/v1/quotes",
        params={
            "product_id": first_opt["product_id"],
            "quantity": 30,
            "postal_code": "10001",
        },
        headers={"X-Session-Id": str(uuid.uuid4())},
    )
    assert quotes_resp.status_code == 200
    quotes_data = quotes_resp.json()
    assert quotes_data["medicine"] == "Lipitor (atorvastatin) 20 mg tablet"

    card_id = client.post(
        "/api/v1/cards", json={"price_id": quotes_data["offers"][0]["price_id"]}
    ).json()["card_id"]
    card_data = client.get(f"/api/v1/cards/{card_id}").json()
    assert card_data["medicine"] == "Lipitor (atorvastatin) 20 mg tablet"

    # Switching to generic explicitly shows "atorvastatin (generic)"
    generic_opt = next(o for o in item["options"] if o["is_generic"] is True)
    gen_quotes = client.get(
        "/api/v1/quotes",
        params={
            "product_id": generic_opt["product_id"],
            "quantity": 30,
            "postal_code": "10001",
        },
        headers={"X-Session-Id": str(uuid.uuid4())},
    ).json()
    assert gen_quotes["medicine"] == "atorvastatin (generic) 20 mg tablet"
    gen_card_id = client.post(
        "/api/v1/cards", json={"price_id": gen_quotes["offers"][0]["price_id"]}
    ).json()["card_id"]
    gen_card = client.get(f"/api/v1/cards/{gen_card_id}").json()
    assert gen_card["medicine"] == "atorvastatin (generic) 20 mg tablet"
