# TODOS

## Account Manager

### Browse/list all accounts

**What:** Add a paginated `GET /accounts` listing endpoint plus a "browse" screen in the frontend.

**Why:** Once there are more than a couple of test accounts, there's no way to see everything without knowing a specific account number. Completes the CRUD picture (currently only a targeted lookup exists, no "index" view).

**Context:** Deferred from v1 during /plan-eng-review because it isn't one of the 5 originally named flows (create, view, update, delete, search-by-account-number). If built, needs pagination (SQLite `LIMIT`/`OFFSET`) since it's an unbounded table scan otherwise — flagged in the Performance review as the one place pagination would eventually matter.

**Effort:** S
**Priority:** P3
**Depends on:** v1 shipped first

### Fuzzy/partial name search

**What:** Extend `GET /accounts` to also accept a `name` query param doing a partial/`LIKE` match, in addition to exact account-number lookup.

**Why:** Useful if you forget an account number and only remember the customer's name.

**Context:** Deferred from v1 — the original spec calls for exact-match search by account number only. If built, watch for SQLite `LIKE`'s case-sensitivity and wildcard-escaping behavior (`%`/`_` in a user-supplied name need escaping or they'll be treated as wildcards).

**Effort:** S
**Priority:** P4
**Depends on:** v1 shipped first
