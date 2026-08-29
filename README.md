# Account Manager

A small local web app for creating and managing bank-style customer accounts.
Built as a learning project covering CRUD, validation, persistence, API/UI
integration, error handling, and testing. See
`~/.gstack/projects/Learning/SCIENCE+shantharajus-unknown-design-20260829-123736.md`
for the full design doc.

## Stack

- **Backend:** FastAPI + Pydantic (validation) + SQLAlchemy (SQLite persistence)
- **Frontend:** plain HTML/CSS/JS, single page, no build step
- **Tests:** pytest + FastAPI's `TestClient`

## Setup

Requires Python 3.10+.

```bash
python -m venv venv
```

Activate it:
- Windows (Git Bash): `source venv/Scripts/activate`
- Windows (PowerShell): `venv\Scripts\Activate.ps1`
- macOS/Linux: `source venv/bin/activate`

Install dependencies:

```bash
pip install -r requirements.txt
```

> **Corporate network / SSL-inspecting proxy note:** if `pip install` fails
> with `CERTIFICATE_VERIFY_FAILED`, your network's TLS-inspecting proxy
> issues certs Python's default trust store doesn't recognize (curl/browsers
> trust it via the OS certificate store; Python's `ssl` module doesn't).
> **Prefer fixing trust properly first:** export your organization's root CA
> and pass it explicitly, e.g. `pip install --cert /path/to/corporate-ca.pem
> -r requirements.txt` (ask your IT team for the cert if you don't have it).
> `--trusted-host pypi.org --trusted-host files.pythonhosted.org` also works,
> but it disables certificate verification for those hosts entirely — not
> just for this proxy — on *any* network you run this command from,
> including ones without a legitimate inspecting proxy. Treat it as a
> last-resort, network-specific workaround, not something to keep in a
> shell history or script that runs elsewhere.

## Run

Two processes, two ports (deliberately kept separate — see the design doc's
Constraints for why):

**Terminal 1 — API (port 8000):**

```bash
venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000
```

Interactive API docs: http://localhost:8000/docs

**Terminal 2 — frontend (port 5500):**

```bash
cd static
python -m http.server 5500
```

Open http://localhost:5500 in a browser.

The SQLite file (`accounts.db`) is created automatically on first run, in
the project root — the path is resolved relative to the app's own
directory, not wherever you happened to launch it from, so it's always in
the same place regardless of your current directory.

## Test

```bash
venv/Scripts/python.exe -m pytest -v
```

Each test's actual data is isolated to its own temporary SQLite file — no
test data ever lands in the real `accounts.db`. One known wrinkle: importing
the app (which the test suite does) currently also creates/schema-checks the
real `accounts.db` as a side effect of module import, independent of the
isolated test data. See `TODOS.md` for the fix.

## Project structure

```
app/
  database.py       engine, session, SQLite path/PRAGMA setup
  models.py         SQLAlchemy Account model
  schemas.py        Pydantic request/response schemas + validation
  crud.py           DB access functions (create/get/update/delete)
  routers/
    accounts.py     FastAPI route handlers
  main.py           app instance, CORS, router registration
tests/
  conftest.py       per-test isolated SQLite DB fixture
  test_accounts.py  full CRUD + validation + edge-case coverage
static/
  index.html        single page, 5 views (create/lookup/details/edit/delete)
  style.css
  script.js         view switching + API calls via fetch()
```

## Manual QA checklist

See the Test Plan Artifact for the frontend flows this project relies on
manual verification for (deliberately not covered by an automated JS test
suite, to avoid a second toolchain): create, lookup, edit, delete, and
switching views without a full page reload — including verifying the API
being down shows a clear "can't reach the server" message rather than a
silent failure.
