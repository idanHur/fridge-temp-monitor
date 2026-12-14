# Fridge temperature monitor

Phone-friendly web app for a bakery chain: upload temperature logger files, see every
fridge's state, answer a health inspector. Python (FastAPI, SQLite) + React (Vite, TypeScript).

- Spec: `docs/requirements.md`. Architecture and step list: `docs/plan.md`.
- AI log: `docs/ai-log.md`. Add only real mistakes and rejected suggestions.

## Working rules
- Test first: write failing tests, commit `test: ...`, then the code, commit `feat: ...`.
- Few, focused tests: one per distinct behaviour, not every input variation.
- One step from the plan at a time. Stop for review after each step.
- If a requirement is unclear, ask. Do not guess.
- `backend/app/domain/` imports nothing from the web or database layers.
- Incidents and status are computed when read, never stored.
- The database stores temperatures in Celsius. Display units are presentation only.

## Commands
- Backend tests: `cd backend && .venv/Scripts/python -m pytest` (macOS/Linux: `.venv/bin/python`)
- Frontend tests: `cd frontend && npm test`
- Run the server: `cd backend && .venv/Scripts/python -m uvicorn app.main:app` (serves `frontend/dist`)
