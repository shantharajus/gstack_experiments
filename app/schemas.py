"""Pydantic schemas for request/response validation.

Name/DOB/City are defined once on AccountBase; Create/Response inherit it
directly instead of repeating the three fields.
"""
from datetime import date

from pydantic import BaseModel, ConfigDict, field_validator


def _validate_name_or_city(value: str, field_name: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{field_name} must not be empty")
    if len(stripped) > 100:
        raise ValueError(f"{field_name} must be 100 characters or fewer")
    return stripped


def _validate_dob(value: date) -> date:
    if value >= date.today():
        raise ValueError("dob must be a date in the past")
    return value


class AccountBase(BaseModel):
    name: str
    dob: date
    city: str

    @field_validator("name")
    @classmethod
    def _check_name(cls, v: str) -> str:
        return _validate_name_or_city(v, "name")

    @field_validator("city")
    @classmethod
    def _check_city(cls, v: str) -> str:
        return _validate_name_or_city(v, "city")

    @field_validator("dob")
    @classmethod
    def _check_dob(cls, v: date) -> date:
        return _validate_dob(v)


class AccountCreate(AccountBase):
    pass


class AccountUpdate(BaseModel):
    """Partial update (PATCH semantics) -- all fields optional.

    extra="forbid" means a request that includes `account_number` (or any
    other unrecognized field) gets an honest 422, not a silent no-op --
    account_number is system-generated and immutable, never user-editable.
    """
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    dob: date | None = None
    city: str | None = None

    @field_validator("name")
    @classmethod
    def _check_name(cls, v: str | None) -> str | None:
        return v if v is None else _validate_name_or_city(v, "name")

    @field_validator("city")
    @classmethod
    def _check_city(cls, v: str | None) -> str | None:
        return v if v is None else _validate_name_or_city(v, "city")

    @field_validator("dob")
    @classmethod
    def _check_dob(cls, v: date | None) -> date | None:
        return v if v is None else _validate_dob(v)


class AccountResponse(AccountBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    account_number: str
