import uuid

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Event, Feedback, Price, Product


def _create_card(client: TestClient, db_session: Session) -> str:
    us_price = db_session.scalar(
        select(Price)
        .join(Product, Price.product_id == Product.id)
        .where(Product.country_code == "US", Price.quantity == 30)
    )
    assert us_price is not None
    resp = client.post("/api/v1/cards", json={"price_id": us_price.id})
    assert resp.status_code == 201
    return resp.json()["card_id"]


def test_feedback_success_and_duplicate_409(
    client: TestClient, db_session: Session
) -> None:
    card_id = _create_card(client, db_session)
    session_id = str(uuid.uuid4())

    r1 = client.post(
        f"/api/v1/cards/{card_id}/feedback",
        json={"worked": True, "paid_minor": 1250},
        headers={"X-Session-Id": session_id},
    )
    assert r1.status_code == 201

    fb = db_session.scalar(
        select(Feedback).where(Feedback.card_id == uuid.UUID(card_id))
    )
    assert fb is not None
    assert fb.worked is True
    assert fb.paid_minor == 1250
    assert fb.is_sample is False

    pickup_cnt = db_session.scalar(
        select(func.count())
        .select_from(Event)
        .where(
            Event.session_id == uuid.UUID(session_id),
            Event.name == "pickup_confirm",
            Event.card_id == uuid.UUID(card_id),
        )
    )
    assert pickup_cnt == 1

    # Second submission returns 409
    r2 = client.post(
        f"/api/v1/cards/{card_id}/feedback",
        json={"worked": False},
        headers={"X-Session-Id": session_id},
    )
    assert r2.status_code == 409
    assert r2.json()["error"]["code"] == "FEEDBACK_EXISTS"


def test_feedback_failure_does_not_record_pickup_confirm(
    client: TestClient, db_session: Session
) -> None:
    card_id = _create_card(client, db_session)
    session_id = str(uuid.uuid4())

    resp = client.post(
        f"/api/v1/cards/{card_id}/feedback",
        json={"worked": False},
        headers={"X-Session-Id": session_id},
    )
    assert resp.status_code == 201

    pickup_cnt = db_session.scalar(
        select(func.count())
        .select_from(Event)
        .where(
            Event.session_id == uuid.UUID(session_id),
            Event.name == "pickup_confirm",
        )
    )
    assert pickup_cnt == 0


def test_feedback_negative_amount_and_unknown_card(
    client: TestClient, db_session: Session
) -> None:
    card_id = _create_card(client, db_session)

    neg = client.post(
        f"/api/v1/cards/{card_id}/feedback",
        json={"worked": True, "paid_minor": -10},
    )
    assert neg.status_code == 422
    assert neg.json()["error"]["code"] == "INVALID_AMOUNT"

    missing = client.post(
        f"/api/v1/cards/{uuid.uuid4()}/feedback",
        json={"worked": True},
    )
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "CARD_NOT_FOUND"


def test_funnel_counts_unique_sessions_per_step(
    client: TestClient, db_session: Session
) -> None:
    before = {
        s["name"]: s["unique_sessions"]
        for s in client.get("/api/v1/analytics/funnel").json()["steps"]
    }
    assert set(before.keys()) == {"search", "price_found", "card_view", "pickup_confirm"}

    lipitor = db_session.scalar(
        select(Product).where(Product.country_code == "US", Product.name == "Lipitor")
    )
    assert lipitor is not None

    session_id = str(uuid.uuid4())
    # Run quotes twice in the same session -> should still add only +1 to search & price_found
    q1 = client.get(
        "/api/v1/quotes",
        params={"product_id": lipitor.id, "quantity": 30, "postal_code": "10001"},
        headers={"X-Session-Id": session_id},
    )
    assert q1.status_code == 200
    client.get(
        "/api/v1/quotes",
        params={"product_id": lipitor.id, "quantity": 30, "postal_code": "10001"},
        headers={"X-Session-Id": session_id},
    )

    price_id = q1.json()["offers"][0]["price_id"]
    card_id = client.post("/api/v1/cards", json={"price_id": price_id}).json()[
        "card_id"
    ]

    client.post(
        "/api/v1/events",
        json={"name": "card_view", "card_id": card_id},
        headers={"X-Session-Id": session_id},
    )
    client.post(
        f"/api/v1/cards/{card_id}/feedback",
        json={"worked": True, "paid_minor": 3500},
        headers={"X-Session-Id": session_id},
    )

    after = {
        s["name"]: s["unique_sessions"]
        for s in client.get("/api/v1/analytics/funnel").json()["steps"]
    }
    for step in ("search", "price_found", "card_view", "pickup_confirm"):
        assert after[step] == before[step] + 1
