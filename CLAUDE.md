# Learning — Local Bank-Style Customer Account Manager

FastAPI + Pydantic + SQLAlchemy backend, SQLite persistence, vanilla HTML/CSS/JS
frontend. Local, single-user learning project. See the design doc for details:
`~/.gstack/projects/Learning/SCIENCE+shantharajus-unknown-design-20260829-123736.md`

## Testing

Run: `venv/Scripts/python.exe -m pytest -v` (from the project root). Test
directory: `tests/`. Each test gets its own isolated temp SQLite DB via the
`client` fixture in `tests/conftest.py` — never touches the real
`accounts.db` (with one known exception tracked in `TODOS.md`).

## Skill routing

When the user's request matches an available skill, invoke it via the Skill tool. When in doubt, invoke the skill.

Key routing rules:
- Product ideas/brainstorming → invoke /office-hours
- Strategy/scope → invoke /plan-ceo-review
- Architecture → invoke /plan-eng-review
- Design system/plan review → invoke /design-consultation or /plan-design-review
- Full review pipeline → invoke /autoplan
- Bugs/errors → invoke /investigate
- QA/testing site behavior → invoke /qa or /qa-only
- Code review/diff check → invoke /review
- Visual polish → invoke /design-review
- Ship/deploy/PR → invoke /ship or /land-and-deploy
- Save progress → invoke /context-save
- Resume context → invoke /context-restore
- Author a backlog-ready spec/issue → invoke /spec
