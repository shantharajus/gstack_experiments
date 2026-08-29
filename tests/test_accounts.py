from datetime import date, timedelta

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


def test_create_account_empty_name_rejected(client):
    resp = create_valid_account(client, name="   ")
    assert resp.status_code == 422


def test_create_account_name_too_long_rejected(client):
    resp = create_valid_account(client, name="x" * 101)
    assert resp.status_code == 422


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
