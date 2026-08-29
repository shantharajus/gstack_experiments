"""SQLAlchemy models.

Single `accounts` table: one row = one account = one customer's info. No
separate `customers` table, no concept of a customer owning multiple
accounts (out of scope for v1 -- see the design doc's Constraints).
"""
from sqlalchemy import Column, Integer, String, Date

from app.database import Base

# Single source of truth for the account-number prefix -- crud.py's parsing
# regex imports this constant instead of hardcoding "ACC-" independently, so
# the two can never drift out of sync.
ACCOUNT_NUMBER_PREFIX = "ACC-"


class Account(Base):
    __tablename__ = "accounts"
    # NOTE: SQLAlchemy's `autoincrement=True` on the column is just a DDL
    # hint and does NOT emit SQLite's literal AUTOINCREMENT keyword -- SQLite
    # already auto-generates a plain INTEGER PRIMARY KEY (its rowid alias)
    # without it, but that plain form *reuses* the max rowid after the
    # max-rowid row is deleted. `sqlite_autoincrement=True` is what actually
    # forces SQLite to track history in `sqlite_sequence` and never reuse an
    # id -- this table arg is the real fix, not the column-level flag below.
    __table_args__ = {"sqlite_autoincrement": True}

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    dob = Column(Date, nullable=False)
    city = Column(String, nullable=False)

    @property
    def account_number(self) -> str:
        """Formatted from `id` at read time -- never stored separately.

        Storing a second, independently-formatted column would be
        redundant state that could drift from `id`. `:06d` zero-pads to a
        *minimum* of 6 digits and naturally widens past it (e.g.
        "ACC-1000000" once id reaches 1,000,000) rather than truncating,
        so there's no overflow bug to handle.
        """
        return f"{ACCOUNT_NUMBER_PREFIX}{self.id:06d}"
