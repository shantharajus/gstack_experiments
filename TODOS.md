# TODOS

## Account Manager

### Browse/list all accounts

**What:** Add a paginated `GET /accounts` listing endpoint plus a "browse" screen in the frontend.

**Why:** Once there are more than a couple of test accounts, there's no way to see everything without knowing a specific account number. Completes the CRUD picture (currently only a targeted lookup exists, no "index" view).

**Context:** Deferred from v1 during /plan-eng-review because it isn't one of the 5 originally named flows (create, view, update, delete, search-by-account-number). If built, needs pagination (SQLite `LIMIT`/`OFFSET`) since it's an unbounded table scan otherwise — flagged in the Performance review as the one place pagination would eventually matter.

**Effort:** S
**Priority:** P3
**Depends on:** v1 shipped first

### Upgrade off the SQLite WAL-reset corruption bug

**What:** Either upgrade the bundled SQLite to 3.51.3+ (via a newer Python, or the `pysqlite3-binary` package which bundles its own SQLite), or disable WAL mode (`app/database.py`) and rely on `busy_timeout` alone.

**Why:** SQLite 3.40.1 (bundled with this project's Python 3.10.11) has a real, publicly-disclosed data-corruption bug (all versions 3.7.0-3.51.2 affected, fixed in 3.44.6/3.50.7/3.51.3+) triggered by two+ connections writing/checkpointing at the same instant in WAL mode -- it caused real Tailscale production outages when publicly disclosed 2026-03-03.

**Context:** Flagged by Codex's adversarial pass during `/review` on 2026-08-29, verified via web search (not taken on faith), and consciously accepted as a risk rather than fixed -- the trigger requires tight concurrent-write timing that's rare for genuinely single-user local usage, and WAL's only real benefit here (readers don't block a writer) is already marginal. Revisit if this project's data durability ever needs to be trusted for real, or if OneDrive-sync corruption of the `-wal`/`-shm` sidecar files (a related risk, since this project lives in a OneDrive-synced folder) ever actually bites.

**Effort:** S (disable WAL) / M (upgrade SQLite)
**Priority:** P3
**Depends on:** None

### Fix schema-creation touching the real accounts.db during tests

**What:** Move `Base.metadata.create_all(bind=engine)` out of `app/main.py`'s module level into a FastAPI `lifespan` handler, and drop the `with` context manager around `TestClient(app)` in `tests/conftest.py` so lifespan (and thus production schema creation) never triggers during tests.

**Why:** Currently, importing `app.main` (which `tests/conftest.py` does) runs schema creation against the real `accounts.db`, contradicting the explicit "tests must never touch the real accounts.db" design requirement and the README's claim that they don't. Verified directly during `/review` (2026-08-29): importing `app.main` after clearing the DB recreates it via the production engine.

**Context:** Not a data-correctness bug — the test *data* is fully isolated via the `get_db` dependency override, only the empty schema/file gets created as a side effect. Flagged and consciously skipped during `/review` on 2026-08-29 (low real-world impact for a single-user local tool) but worth fixing if this project's test hygiene ever matters to someone else, or before treating the README's isolation claim as accurate.

**Effort:** S
**Priority:** P3
**Depends on:** None

### Concurrent-write test for WAL + busy_timeout

**What:** Add a test using `ThreadPoolExecutor` to fire several concurrent POST/PATCH requests at the same `TestClient`/temp DB, asserting none fail with a 500/`OperationalError`.

**Why:** `app/database.py`'s WAL + `busy_timeout=5000` PRAGMAs were added specifically to prevent "database is locked" under concurrent local requests (e.g. two browser tabs), but nothing currently proves the mechanism actually works under contention.

**Context:** Flagged by the testing specialist during `/review` on 2026-08-29, consciously skipped for now — arguably tests SQLite's own documented guarantees rather than this app's code, and a threading-based test is more involved / has more moving parts than the rest of the suite.

**Effort:** S
**Priority:** P4
**Depends on:** None

### Fuzzy/partial name search

**What:** Extend `GET /accounts` to also accept a `name` query param doing a partial/`LIKE` match, in addition to exact account-number lookup.

**Why:** Useful if you forget an account number and only remember the customer's name.

**Context:** Deferred from v1 — the original spec calls for exact-match search by account number only. If built, watch for SQLite `LIKE`'s case-sensitivity and wildcard-escaping behavior (`%`/`_` in a user-supplied name need escaping or they'll be treated as wildcards).

**Effort:** S
**Priority:** P4
**Depends on:** v1 shipped first
