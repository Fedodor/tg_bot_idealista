import httpx
import pytest

from app.api import app



@pytest.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as session:
        yield session


async def test_demo_budget_and_order(client):
    response = await client.get("/v1/demo")
    assert response.status_code == 200
    assert [(row["price"], row["score"]) for row in response.json()] == [(550, 70), (950, 60)]
    assert (await client.get("/v1/demo?budget=500")).json() == []


async def test_filter_and_deduplicate(client):
    room = {"title": "Room", "price": 650, "rental_type": "room"}
    response = await client.post("/v1/rank", json={
        "preferences": {"rental_type": "room", "max_price": 700},
        "listings": [room, dict(room, title=" ROOM "), dict(room, city="Madrid"),
                     dict(room, price=800), dict(room, rental_type="apartment")],
    })
    assert response.status_code == 200
    assert [row["title"] for row in response.json()] == ["Room"]
    assert "Fits your budget" in response.json()[0]["reasons"]


async def test_reject_invalid_inputs(client):
    assert (await client.get("/v1/demo?budget=-1")).status_code == 422
    for listings in ([], [{"title": "No price"}], [{"title": "Room", "price": 5}] * 101):
        response = await client.post("/v1/rank", json={"preferences": {}, "listings": listings})
        assert response.status_code == 422
