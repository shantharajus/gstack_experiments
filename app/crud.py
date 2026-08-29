"""CRUD/service layer -- all DB access lives here, not in route handlers.

Kept separate from routers so business logic is testable without going
through the HTTP layer, and separate from models/schemas so each module has
one job (maintainable-structure learning goal).
"""
import re

from sqlalchemy.orm import Session

from app.models import Account
from app.schemas import AccountCreate, AccountUpdate

_ACCOUNT_NUMBER_RE = re.compile(r"^ACC-(\d+)$")


def parse_account_number(account_number: str) -> int | None:
    """Extract the integer id from a formatted account number.

    Returns None for anything that doesn't match the expected shape (not a
    ValueError) -- an unparseable account number is not-found, not a
    validation error, matching the "no separate malformed-number branch"
    decision in the design doc.
    """
    match = _ACCOUNT_NUMBER_RE.match(account_number)
    if match is None:
        return None
    return int(match.group(1))


def create_account(db: Session, data: AccountCreate) -> Account:
    """Duplicate customers (same name/dob/city) are allowed -- no
    uniqueness check. Two real people can legitimately share all three
    fields."""
    account = Account(name=data.name, dob=data.dob, city=data.city)
    db.add(account)
    db.commit()
    db.refresh(account)
    return account


def get_account(db: Session, account_number: str) -> Account | None:
    account_id = parse_account_number(account_number)
    if account_id is None:
        return None
    return db.get(Account, account_id)


def update_account(
    db: Session, account_number: str, data: AccountUpdate
) -> Account | None:
    """Partial update -- only fields explicitly supplied are changed."""
    account = get_account(db, account_number)
    if account is None:
        return None
    updates = data.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(account, field, value)
    db.commit()
    db.refresh(account)
    return account


def delete_account(db: Session, account_number: str) -> bool:
    """Hard delete. Returns True if a row was deleted, False if not found.

    AUTOINCREMENT on the id column (see models.py) guarantees this
    account's number is never reused by a future insert.
    """
    account = get_account(db, account_number)
    if account is None:
        return False
    db.delete(account)
    db.commit()
    return True
