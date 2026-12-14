# Fridge temperature monitor

Upload the weekly logger files, see how every fridge is doing, and answer the health inspector's
"when did this fridge go above 5 °C, and for how long?". Built for a phone first.

Python (FastAPI, SQLite) and React (Vite, TypeScript). Runs on a laptop: no accounts, no paid
services.

## Run it with Docker

Needs only Docker (with Docker Desktop running on Windows or macOS).

```bash
git clone https://github.com/idanHur/fridge-temp-monitor.git
cd fridge-temp-monitor
docker compose up --build
```

Open **http://127.0.0.1:8000**. The sample files to upload are in [samples/](samples/).

- **Stop:** Ctrl+C. Your data stays in a Docker volume.
- **Start again from empty:** `docker compose down -v`.
- **Time zone:** the container runs on Israel time, like the branches.
- **Port 8000 busy:** set `PORT`, for example `PORT=8080 docker compose up` (PowerShell:
  `$env:PORT=8080; docker compose up`).
- **From a phone:** set `BIND=0.0.0.0` the same way. Read the warning below first.

## Run it without Docker

You need **Python 3.11 or newer** (tested with 3.14) and **Node.js 22.22.2+ or 24.15+**.

**Windows (PowerShell)**

```powershell
git clone https://github.com/idanHur/fridge-temp-monitor.git
cd fridge-temp-monitor

cd frontend
npm ci
npm run build

cd ..\backend
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app
```

**macOS or Linux**

```bash
git clone https://github.com/idanHur/fridge-temp-monitor.git
cd fridge-temp-monitor

cd frontend && npm ci && npm run build

cd ../backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn app.main:app
```

Open **http://127.0.0.1:8000**.

## Try it

The app starts empty. On the **Upload** tab, choose a file from [samples/](samples/):

| File | What it is |
|---|---|
| `twelve_branches.csv` | Made-up week for 12 branches, pasted like Summer's sheet. **Start here.** |
| `TL-0999.csv` | A raw file from a new logger (time and temperature only). You choose its branch and fridge. |
| `summer_week.csv` | The 16 rows from Summer's email. Load it into an empty app, not on top of the others. |

In `twelve_branches.csv` you should find:

- **Rishon LeZion, Dairy:** slowly dying over two days (Problem).
- **Ashdod, Walk-in:** two warm hours that recovered. **Jerusalem, Dairy:** three hours with no data.
- **Tel Aviv:** a logger moved from the walk-in to Display 2 during the week.
- **Haifa:** an old logger (TL-1005) that writes Fahrenheit.
- Door openings all over, which raise no alarm.

The data is dated September 2026, so the app also says how old the newest data is.

**Start again from empty:** stop the server and delete `backend/fridge.db`.

## Use it from a phone

With the phone on the same Wi-Fi as the laptop, start the server with `--host 0.0.0.0` and open
`http://<the laptop's IP address>:8000` on the phone.

There is **no login**, so anyone on that network can see and change the data. Only do this on a
network you trust.

## Tests

```powershell
cd backend; .venv\Scripts\python -m pytest
cd frontend; npm test
```

On macOS or Linux use `.venv/bin/python`.

## Developing

Run the backend with `--reload`, and in `frontend` run `npm run dev` (it forwards `/api` to port
8000).

```
backend/app/domain/    parsing, cleaning, incidents, status (no web or database code)
backend/app/storage/   SQLite: uploads, logger moves, settings
backend/app/api/       HTTP endpoints
frontend/src/          pages and components
scripts/               make_sample_data.py
docs/                  requirements, plan, AI log
```

- [NOTES.md](NOTES.md): decisions, open questions, what is not done.
- [docs/requirements.md](docs/requirements.md): the rules the app follows.
- [CLAUDE.md](CLAUDE.md): working rules for the AI tool.
