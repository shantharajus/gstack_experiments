import os
import tempfile
from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import crud
from app.database import Base
from app.schemas import AccountCreate, AccountUpdate

VALID_PAYLOAD = {"name": "Ada Lovelace", "dob": "1990-01-01", "city": "London"}


def create_valid_account(client, **overrides):
    payload = {**VALID_PAYLOAD, **overrides}
    return client.post("/accounts", json=payload)


# ---------------------------------------------------------------------------
# Create
# ---------------------------------------------------------------------------


def test_create_account_valid(client):
    resp = create_valid_account(client)
    assert resp.status_code == 201
    body = resp.json()
    assert body["account_number"] == "ACC-000001"
    assert body["name"] == "Ada Lovelace"
    assert body["dob"] == "1990-01-01"
    assert body["city"] == "London"


def test_create_account_missing_field(client):
    resp = client.post("/accounts", json={"name": "Ada", "dob": "1990-01-01"})
    assert resp.status_code == 422


def test_create_account_future_dob_rejected(client):
    future = (date.today() + timedelta(days=1)).isoformat()
    resp = create_valid_account(client, dob=future)
    assert resp.status_code == 422


def test_create_account_dob_today_rejected(client):
    """Boundary case: today itself is the edge of the `>=` comparison, not
    just an arbitrary future date."""
    resp = create_valid_account(client, dob=date.today().isoformat())
    assert resp.status_code == 422


def test_create_account_unicode_name_and_city(client):
    resp = create_valid_account(client, name="José Ñoño", city="Malmö")
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "José Ñoño"
    assert body["city"] == "Malmö"


def test_create_account_empty_name_rejected(client):
    resp = create_valid_account(client, name="   ")
    assert resp.status_code == 422


def test_create_account_name_too_long_rejected(client):
    resp = create_valid_account(client, name="x" * 101)
    assert resp.status_code == 422


def test_create_account_empty_city_rejected(client):
    resp = create_valid_account(client, city="   ")
    assert resp.status_code == 422


def test_create_account_city_too_long_rejected(client):
    resp = create_valid_account(client, city="x" * 101)
    assert resp.status_code == 422


def test_create_account_name_at_max_length_accepted(client):
    """Boundary case: exactly 100 chars is the accepted edge, not just an
    arbitrary passing value -- pins the > vs >= distinction the same way
    the rejected-side test (101 chars) pins the other edge."""
    resp = create_valid_account(client, name="x" * 100, city="y" * 100)
    assert resp.status_code == 201


def test_create_account_name_and_city_are_trimmed(client):
    resp = create_valid_account(client, name="  Ada Lovelace  ", city="  London  ")
    assert resp.status_code == 201
    body = resp.json()
    assert body["name"] == "Ada Lovelace"
    assert body["city"] == "London"


def test_create_duplicate_customer_allowed(client):
    """Same name/dob/city twice -> two separate accounts, not an error."""
    first = create_valid_account(client)
    second = create_valid_account(client)
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["account_number"] != second.json()["account_number"]


# ---------------------------------------------------------------------------
# Get / search by account number
# ---------------------------------------------------------------------------


def test_get_account_found(client):
    created = create_valid_account(client).json()
    resp = client.get(f"/accounts/{created['account_number']}")
    assert resp.status_code == 200
    assert resp.json() == created


def test_get_account_not_found(client):
    resp = client.get("/accounts/ACC-999999")
    assert resp.status_code == 404


def test_get_account_malformed_number_is_not_found(client):
    """No separate 'malformed number' branch -- folds into 404."""
    resp = client.get("/accounts/not-a-real-number")
    assert resp.status_code == 404


@pytest.mark.parametrize(
    "bad_number", ["ACC-", "ACC-12a", "acc-000001", "123", " ACC-000001"]
)
def test_get_account_various_malformed_numbers(client, bad_number):
    """Broader coverage of the parsing regex's edge shapes, including its
    (undocumented-elsewhere) case sensitivity."""
    resp = client.get(f"/accounts/{bad_number}")
    assert resp.status_code == 404


# ---------------------------------------------------------------------------
# Update (PATCH)
# ---------------------------------------------------------------------------


def test_update_account_valid_partial(client):
    created = create_valid_account(client).json()
    resp = client.patch(
        f"/accounts/{created['account_number']}", json={"city": "Manchester"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["city"] == "Manchester"
    # Omitted fields unchanged.
    assert body["name"] == "Ada Lovelace"
    assert body["dob"] == "1990-01-01"


def test_update_account_not_found(client):
    resp = client.patch("/accounts/ACC-999999", json={"city": "Manchester"})
    assert resp.status_code == 404


def test_update_account_validation_failure(client):
    created = create_valid_account(client).json()
    future = (date.today() + timedelta(days=1)).isoformat()
    resp = client.patch(
        f"/accounts/{created['account_number']}", json={"dob": future}
    )
    assert resp.status_code == 422


def test_update_account_invalid_name_rejected(client):
    """AccountUpdate has its own validators, separate from AccountCreate's --
    exercise them directly rather than relying on create-path coverage."""
    created = create_valid_account(client).json()
    resp = client.patch(f"/accounts/{created['account_number']}", json={"name": "   "})
    assert resp.status_code == 422


def test_update_account_invalid_city_rejected(client):
    created = create_valid_account(client).json()
    resp = client.patch(
        f"/accounts/{created['account_number']}", json={"city": "x" * 101}
    )
    assert resp.status_code == 422


def test_update_account_empty_body_is_noop(client):
    created = create_valid_account(client).json()
    resp = client.patch(f"/accounts/{created['account_number']}", json={})
    assert resp.status_code == 200
    assert resp.json() == created


@pytest.mark.parametrize("field", ["name", "dob", "city"])
def test_update_account_explicit_null_rejected(client, field):
    """Regression test: an explicit JSON `null` used to sail through
    validation and hit SQLite's NOT NULL constraint with an unhandled 500,
    caught by /review's adversarial pass."""
    created = create_valid_account(client).json()
    resp = client.patch(f"/accounts/{created['account_number']}", json={field: None})
    assert resp.status_code == 422

    # Persisted value is unchanged.
    unchanged = client.get(f"/accounts/{created['account_number']}").json()
    assert unchanged[field] == created[field]


def test_get_account_oversized_number_is_not_found(client):
    """Regression test: an unbounded digit string used to become an
    arbitrary-precision Python int that overflowed SQLite's 64-bit integer
    binding with an unhandled 500, caught by /review's adversarial pass."""
    resp = client.get("/accounts/ACC-99999999999999999999999999")
    assert resp.status_code == 404


def test_parse_account_number_15_digits_is_valid():
    """Boundary case: pins the regex's {1,15} digit cap directly, so a
    future off-by-one change to the bound is caught here rather than only
    inferred from the oversized-number test above."""
    assert crud.parse_account_number("ACC-" + "9" * 15) == int("9" * 15)


def test_parse_account_number_16_digits_is_rejected():
    assert crud.parse_account_number("ACC-" + "9" * 16) is None


def test_update_after_concurrent_delete_returns_none_not_stale_data_error():
    """Regression test: FastAPI runs sync routes in a threadpool, so a
    concurrent delete can land between update_account's read and its
    commit. That used to surface as an unhandled StaleDataError, caught by
    /review's adversarial pass. Exercised at the crud layer directly (two
    raw sessions against the same file) since a single TestClient request
    always gets a fresh session per call and can't reproduce the stale
    identity-map read that triggers this."""
    db_fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(db_fd)
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    try:
        session_a = Session()
        session_b = Session()

        account = crud.create_account(session_a, AccountCreate(**VALID_PAYLOAD))
        account_number = account.account_number

        # session_a loads the row into its identity map...
        crud.get_account(session_a, account_number)
        # ...then a different session deletes it out from under session_a.
        deleted = crud.delete_account(session_b, account_number)
        assert deleted is True

        # session_a's update now operates on a stale in-memory copy.
        result = crud.update_account(
            session_a, account_number, AccountUpdate(city="Manchester")
        )
        assert result is None

        session_a.close()
        session_b.close()
    finally:
        engine.dispose()
        os.remove(db_path)


def test_update_account_number_in_body_rejected(client):
    """account_number is immutable -- including it is a 422, not a silent no-op."""
    created = create_valid_account(client).json()
    resp = client.patch(
        f"/accounts/{created['account_number']}",
        json={"account_number": "ACC-000042"},
    )
    assert resp.status_code == 422

    # Persisted value is unchanged.
    unchanged = client.get(f"/accounts/{created['account_number']}").json()
    assert unchanged["account_number"] == created["account_number"]


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------


def test_delete_account_found(client):
    created = create_valid_account(client).json()
    resp = client.delete(f"/accounts/{created['account_number']}")
    assert resp.status_code == 204

    follow_up = client.get(f"/accounts/{created['account_number']}")
    assert follow_up.status_code == 404


def test_delete_account_not_found(client):
    resp = client.delete("/accounts/ACC-999999")
    assert resp.status_code == 404


def test_deleted_account_number_never_reused(client):
    """Regression test tied to the AUTOINCREMENT decision."""
    first = create_valid_account(client).json()
    client.delete(f"/accounts/{first['account_number']}")
    second = create_valid_account(client).json()
    assert second["account_number"] != first["account_number"]


# ---------------------------------------------------------------------------
# CORS -- verifies the explicit origin allowlist actually behaves as
# designed, not just that the config line exists.
# ---------------------------------------------------------------------------


def test_cors_allows_configured_origin(client):
    resp = client.options(
        "/accounts",
        headers={
            "Origin": "http://localhost:5500",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5500"


def test_cors_rejects_other_origin(client):
    resp = client.options(
        "/accounts",
        headers={
            "Origin": "http://evil.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in resp.headers
