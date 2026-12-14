import sys
from pathlib import Path

import pytest

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.main import create_app  # noqa: E402


@pytest.fixture
def client(tmp_path):
    app = create_app(str(tmp_path / "test_expenses.db"))
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def make_expense(client, **overrides):
    payload = {
        "title": "Groceries",
        "amount": 45.5,
        "category": "Food",
        "date": "2026-03-10",
        "description": "Weekly shopping",
    }
    payload.update(overrides)
    response = client.post("/api/expenses", json=payload)
    assert response.status_code == 201
    return response.get_json()


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_create_expense_returns_201(client):
    expense = make_expense(client)
    assert expense["id"] == 1
    assert expense["title"] == "Groceries"
    assert expense["amount"] == 45.5
    assert expense["category"] == "Food"
    assert expense["date"] == "2026-03-10"
    assert expense["description"] == "Weekly shopping"
    assert "created_at" in expense and "updated_at" in expense


def test_create_expense_description_is_optional(client):
    response = client.post(
        "/api/expenses",
        json={"title": "Bus", "amount": 2, "category": "Transport", "date": "2026-03-11"},
    )
    assert response.status_code == 201
    assert response.get_json()["description"] == ""


def test_create_expense_missing_fields_returns_400(client):
    response = client.post("/api/expenses", json={"title": "Only title"})
    assert response.status_code == 400
    details = response.get_json()["details"]
    assert {"amount", "category", "date"} <= set(details)


def test_create_expense_invalid_amount_returns_400(client):
    for amount in (-5, 0, "abc", True, None):
        response = client.post(
            "/api/expenses",
            json={"title": "X", "amount": amount, "category": "Food", "date": "2026-03-10"},
        )
        assert response.status_code == 400
        assert "amount" in response.get_json()["details"]


def test_create_expense_invalid_date_returns_400(client):
    response = client.post(
        "/api/expenses",
        json={"title": "X", "amount": 5, "category": "Food", "date": "2026-13-01"},
    )
    assert response.status_code == 400
    assert "date" in response.get_json()["details"]


def test_create_expense_invalid_json_returns_400(client):
    response = client.post("/api/expenses", data="not json", content_type="application/json")
    assert response.status_code == 400


def test_get_all_expenses(client):
    make_expense(client, title="A")
    make_expense(client, title="B")
    response = client.get("/api/expenses")
    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 2
    assert {item["title"] for item in body["expenses"]} == {"A", "B"}


def test_get_expense_by_id(client):
    created = make_expense(client)
    response = client.get(f"/api/expenses/{created['id']}")
    assert response.status_code == 200
    assert response.get_json()["title"] == "Groceries"


def test_get_missing_expense_returns_404(client):
    response = client.get("/api/expenses/999")
    assert response.status_code == 404
    assert "error" in response.get_json()


def test_update_expense_partial(client):
    created = make_expense(client)
    response = client.put(f"/api/expenses/{created['id']}", json={"amount": 60})
    assert response.status_code == 200
    body = response.get_json()
    assert body["amount"] == 60
    assert body["title"] == "Groceries"


def test_update_expense_full_payload(client):
    created = make_expense(client)
    response = client.put(
        f"/api/expenses/{created['id']}",
        json={
            "title": "Dinner",
            "amount": 80,
            "category": "Dining",
            "date": "2026-04-01",
            "description": "Restaurant",
        },
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["title"] == "Dinner"
    assert body["category"] == "Dining"
    assert body["date"] == "2026-04-01"


def test_update_missing_expense_returns_404(client):
    response = client.put("/api/expenses/999", json={"amount": 10})
    assert response.status_code == 404


def test_update_with_no_valid_fields_returns_400(client):
    created = make_expense(client)
    response = client.put(f"/api/expenses/{created['id']}", json={"unknown": 1})
    assert response.status_code == 400


def test_update_with_invalid_amount_returns_400(client):
    created = make_expense(client)
    response = client.put(f"/api/expenses/{created['id']}", json={"amount": -1})
    assert response.status_code == 400


def test_delete_expense(client):
    created = make_expense(client)
    response = client.delete(f"/api/expenses/{created['id']}")
    assert response.status_code == 200
    assert client.get(f"/api/expenses/{created['id']}").status_code == 404


def test_delete_missing_expense_returns_404(client):
    response = client.delete("/api/expenses/999")
    assert response.status_code == 404


def test_search_by_title_is_case_insensitive(client):
    make_expense(client, title="Coffee beans")
    make_expense(client, title="Tea")
    response = client.get("/api/expenses/search", query_string={"title": "coffee"})
    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 1
    assert body["expenses"][0]["title"] == "Coffee beans"


def test_search_treats_wildcards_as_plain_text(client):
    make_expense(client, title="Tea")
    response = client.get("/api/expenses/search", query_string={"title": "%"})
    assert response.get_json()["count"] == 0


def test_search_without_title_returns_400(client):
    response = client.get("/api/expenses/search")
    assert response.status_code == 400


def test_filter_by_category(client):
    make_expense(client, title="Lunch", category="Food")
    make_expense(client, title="Taxi", category="Transport")
    response = client.get("/api/expenses/category/food")
    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 1
    assert body["expenses"][0]["title"] == "Lunch"


def test_filter_by_date_range(client):
    make_expense(client, title="Early", date="2026-01-05")
    make_expense(client, title="Middle", date="2026-02-15")
    make_expense(client, title="Late", date="2026-03-20")
    response = client.get(
        "/api/expenses/date-range",
        query_string={"start_date": "2026-02-01", "end_date": "2026-02-28"},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert [item["title"] for item in body["expenses"]] == ["Middle"]


def test_filter_by_date_range_requires_both_bounds(client):
    response = client.get("/api/expenses/date-range", query_string={"start_date": "2026-01-01"})
    assert response.status_code == 400


def test_filter_by_date_range_rejects_inverted_range(client):
    response = client.get(
        "/api/expenses/date-range",
        query_string={"start_date": "2026-03-01", "end_date": "2026-01-01"},
    )
    assert response.status_code == 400


def test_total_expenses(client):
    make_expense(client, amount=10.25, category="Food")
    make_expense(client, amount=20.5, category="Transport")
    response = client.get("/api/expenses/total")
    assert response.status_code == 200
    assert response.get_json()["total"] == 30.75


def test_total_expenses_with_category_filter(client):
    make_expense(client, amount=10, category="Food")
    make_expense(client, amount=20, category="Transport")
    response = client.get("/api/expenses/total", query_string={"category": "Food"})
    assert response.get_json()["total"] == 10


def test_total_is_zero_when_empty(client):
    response = client.get("/api/expenses/total")
    assert response.get_json()["total"] == 0


def test_category_summary(client):
    make_expense(client, amount=10, category="Food")
    make_expense(client, amount=15, category="Food")
    make_expense(client, amount=50, category="Transport")
    response = client.get("/api/expenses/summary")
    assert response.status_code == 200
    body = response.get_json()
    assert body["grand_total"] == 75
    assert body["categories"][0] == {
        "category": "Transport",
        "expense_count": 1,
        "total_amount": 50,
    }
    assert body["categories"][1] == {
        "category": "Food",
        "expense_count": 2,
        "total_amount": 25,
    }


def test_sql_injection_payload_is_treated_as_text(client):
    make_expense(client, title="Safe")
    response = client.get("/api/expenses/search", query_string={"title": "' OR '1'='1"})
    assert response.status_code == 200
    assert response.get_json()["count"] == 0
    assert client.get("/api/expenses").get_json()["count"] == 1
