"""Pydantic schemas for request/response validation.

Name/DOB/City are defined once on AccountBase; Create/Response inherit it
directly instead of repeating the three fields. The field_validator methods
themselves live on a shared mixin so AccountBase and AccountUpdate don't
each redeclare identical validator classmethods.
"""
from datetime import date

from pydantic import BaseModel, ConfigDict, field_validator

MAX_FIELD_LENGTH = 100  # applies to name and city


def _validate_name_or_city(value: str | None, field_name: str) -> str:
    """Rejects None outright, including an *explicit* JSON `null`.

    Pydantic never calls field_validators for a field that's genuinely
    omitted from the input (AccountUpdate's Optional fields use their
    default without validation in that case) -- so the only way `value`
    can be None here is a client explicitly sending `null`. Passing that
    through used to reach `setattr()` in crud.py and violate the DB's
    NOT NULL constraint with an unhandled 500 instead of a clean 422
    (caught by /review's adversarial pass, verified by direct repro).
    """
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must not be null")
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field_name} must not be empty")
    if len(stripped) > MAX_FIELD_LENGTH:
        raise ValueError(f"{field_name} must be {MAX_FIELD_LENGTH} characters or fewer")
    return stripped


def _validate_dob(value: date | None) -> date:
    """Rejects an explicit `null` dob the same way -- see
    _validate_name_or_city's docstring for why this is safe for omitted
    fields."""
    if value is None:
        raise ValueError("dob must not be null")
    if value >= date.today():
        raise ValueError("dob must be a date in the past")
    return value


class _AccountFieldValidators:
    """Shared field_validator methods for both AccountBase (required fields)
    and AccountUpdate (optional fields) -- the helpers above only ever see
    None when a client explicitly sends `null` for an AccountUpdate field,
    which they now reject rather than silently pass through."""

    @field_validator("name")
    @classmethod
    def _check_name(cls, v):
        return _validate_name_or_city(v, "name")

    @field_validator("city")
    @classmethod
    def _check_city(cls, v):
        return _validate_name_or_city(v, "city")

    @field_validator("dob")
    @classmethod
    def _check_dob(cls, v):
        return _validate_dob(v)


class AccountBase(_AccountFieldValidators, BaseModel):
    name: str
    dob: date
    city: str


class AccountCreate(AccountBase):
    pass


class AccountUpdate(_AccountFieldValidators, BaseModel):
    """Partial update (PATCH semantics) -- all fields optional.

    extra="forbid" means a request that includes `account_number` (or any
    other unrecognized field) gets an honest 422, not a silent no-op --
    account_number is system-generated and immutable, never user-editable.
    """
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    dob: date | None = None
    city: str | None = None


class AccountResponse(AccountBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_number: str
