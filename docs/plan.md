# Fridge temperature monitor: requirements, architecture, steps

This is the plan agreed before coding. Some things changed or were added later;
[requirements.md](requirements.md) describes the app as it is now.

## Context
Take-home for Triolla. Summer (operations, 12 bakery branches) merges weekly logger files into Excel by hand, misses failing fridges, and cannot tell the health inspector when a fridge was above 5 °C. We build a phone-friendly web app: upload files, see every fridge's state, answer the inspector. Her email is the whole spec, so every assumption gets written down.

Decided: **Python + React**, **6-8 hours**, **test first**, **commit in each step**, **stop for your review after each step**. No code before the plan was approved.

## Requirements

**Must have**
1. **Upload** one or many CSV/XLSX files, in two shapes: a logger file (time + temperature only), or Summer's combined sheet (Logger, Branch, Fridge, Time, Temp).
2. **Preview before saving**: detected columns, unit, date range, rows rejected and why.
3. **Overview** with a "Needs attention" panel, then all fridges, worst first.
4. **Fridge page**: chart with the limit line, incidents, data gaps.
5. **Inspector report**: one fridge or all fridges + date range gives every period above the limit (start, end, duration, peak), plus gaps and the limit used. Printable, and CSV download.
6. **Move a logger** to another fridge, with a move history where any move can be edited or deleted.
7. **Upload history**: what was uploaded, when, for which logger, branch and fridge; a wrong upload can be deleted.
8. **Settings**: temperature limit, and display in °C or °F.
9. Works well on a phone.

### How the app knows the branch and fridge
A logger file contains only times and temperatures, so nothing is read from its contents.
1. **Logger number:** pre-filled from the file name if it contains one (`TL-0512.csv`). You can always pick another from the list or **type it**.
2. **Branch and fridge:** pre-filled from what the app saved for that logger. You can always pick others or **type new ones**.
3. **First time a logger is seen:** you enter the branch and fridge once. Importing Summer's combined sheet once fills all of these in one go.

Nothing is saved until you confirm the preview.

**If a logger number changes** (TL-0512 one week, TL-0513 the next): we can't know whether it is a renamed, replacement or unrelated logger, so the app never guesses. A new number is a new logger and you say which fridge it is in. If that fridge already has a logger, it asks "Does TL-0513 replace TL-0512?". History belongs to the **fridge**, so it continues either way. A fridge has one logger at a time.

### Temperature unit (the Haifa logger)
Haifa's old logger writes Fahrenheit: `38.3` means 3.5 °C.
- Each logger has a saved unit, °C by default.
- For a new logger, if the column header says F, or the typical value is 32 or more, the preview asks: "These look like Fahrenheit. Convert?"
- You confirm once. Later files from that logger are converted automatically, so a really hot fridge on a known °C logger is never mistaken for Fahrenheit.
- The original number is stored next to the converted one, so a wrong choice can be fixed.

### Moving a logger
- **From the fridge page or the upload preview:** "Move logger" → choose the new fridge → give the date and time of the move (pre-filled with now, or the file's first reading).
- **From the combined sheet:** detected automatically when a logger's rows start naming another fridge.
- Readings before that time stay with the old fridge; readings after it belong to the new one.
- A fridge left without a logger is shown as "No logger", not as OK.

**The app only knows what you tell it.** It cannot detect where a logger is. The move list (fridge + start time) decides which fridge shows each reading. A reading is stored once, never copied or deleted by a move change, and never shows in two fridges.

**Move history.** Every move is listed per logger (fridge, start time, made by hand or by an upload). There are two different actions, and the app keeps them separate:

**1. "Move logger": it really moved.** Moving back is just another move. A → B on 5 Sep, then B → A on 10 Sep:

| From | Fridge | Readings show under |
|---|---|---|
| 1 Sep | A | A: 1-5 Sep |
| 5 Sep | B | B: 5-10 Sep (stays on B) |
| 10 Sep | A | A: 10 Sep onward |

The date can be in the past, for when you record the move days later.

**2. "Delete: this move was a mistake": it never happened.** Any move can be deleted, not only the latest. The app first shows what will change and asks to confirm:

> Delete the move to B on 5 Sep? This means the logger stayed in **A**. 480 readings from 5-10 Sep will show under A instead of B.
> If the logger really moved and came back, use "Move logger" instead.

Only the period up to the next move changes. If it was the first move, there is no earlier fridge: the message says so, and the readings are kept but shown under no fridge until you assign one.

**Wrong fridge or date** (it did move, but to D, or on the 6th): edit the move, with the same kind of confirmation.

### Upload history (fixing a wrong upload)
Each upload records the file name, time, and for every logger in it: branch, fridge, date range and row count. If a file went to the wrong logger or fridge, **delete the upload** (after a confirmation) and upload it again. Deleting removes that upload's readings and any moves it created; readings that also came from another upload stay. Uploading the identical file twice is refused with "already uploaded on <date>".

### Settings
- **Temperature limit:** default **5.0 °C**, one limit for all fridges. A reading must be **above** the limit to count. Changing it asks for confirmation first ("Change from 5.0 to 4.0 °C? Past incidents will be recalculated"). Every report prints the limit used. Per-fridge limits are not in scope.
- **Default reading interval:** 15 minutes, used for new loggers.
- **Each logger's interval:** shown when a logger is set up for the first time (pre-filled from its file if possible, otherwise the default) and can be changed later. Changing it recalculates gaps.
- **Show temperatures in °C or °F:** default °C. It only changes what you see (pages, chart, report, CSV, and the unit you type the limit in). The database always stores °C.

The display unit is separate from the logger's unit: the logger's unit says how to **read its file**.

### What the user is told about
The overview opens with a **Needs attention** panel. One card per fridge; tap it to expand all its issues and open the fridge. It covers:
- incidents still open at the end of the data;
- incidents in the last 7 days of data;
- fridges slowly warming;
- loggers that stopped reporting ("TL-0231, Haifa Dairy: nothing since 14/09 06:30");
- fridges with no logger;
- "newest data is N days old" (after 7 days, a missed weekly upload), so silence is visible when nobody uploads.

After each upload the app shows what that file revealed. No email or SMS alerts.

### Data rules

| Case | Rule |
|---|---|
| Columns move or are renamed | Match header names, fall back to looking at the values |
| Dates | `YYYY-MM-DD` and `DD/MM/YYYY` (Israel), local time |
| `ERR` / unreadable | Kept as a failed reading, never counted as a temperature |
| Same logger and time twice | Identical: count once. Different: use the warmer one and flag it |
| Rows out of order, "tel aviv" vs "Tel Aviv" | Sort by time; match names ignoring case and spaces |
| One high reading, normal before and after | Labelled **"Brief spike, possibly a door opening"**. Listed in the report, no alarm. Only for loggers recording every 30 minutes or more often; otherwise "Unconfirmed" |
| Two or more high readings in a row | Incident. Duration runs to the first reading back at or below the limit; if the data ends first, "at least X" |
| One high reading with nothing after it | "Unconfirmed", shown as a warning |
| Gap | More than 2× the logger's interval (set per logger). Shown as "unknown", never assumed fine. We don't guess the cause |
| Slowly warming | Median of the last 24 h at least 1 °C above the median of the 3 days before (needs that history) |
| Stale logger | Last reading more than 2 days behind the newest upload |

**Fridge status:** Problem (open incident) > Warning (warming, recent incident, unconfirmed reading, gap) > No recent data / No logger > OK.

**Out of scope:** logins, hosting, email or SMS alerts, reading Summer's mailbox, per-fridge limits, freezers, Hebrew UI.

## Architecture

```
React (Vite, TypeScript) ──HTTP──> FastAPI ──> domain/   (pure Python: parse, analyse)
                                      └──────> storage/  (SQLite)
```

- One server: FastAPI also serves the built frontend, so there is one thing to run. It listens on the laptop only; the README shows how to open it to a phone on the same Wi-Fi (there is no login).
- `domain/` knows nothing about the web or the database, so it is easy to test. Most tests are here.
- Libraries: fastapi, uvicorn, python-multipart, openpyxl, pytest, httpx; react-router, recharts, vitest, Testing Library.

### Incidents are worked out when you look, not saved
The database stores the readings (what the logger measured), plus branches, fridges, loggers, moves, uploads and settings. It does **not** store "this was an incident".

When you open a page, the server reads that fridge's readings and works out incidents, gaps and status on the spot. Example: you change the limit from 5 to 4. Last month's incidents update immediately, with no re-upload and no old results left behind. This is fast enough for a few thousand rows a week. If the data grew very large, we would save results instead.

### Database tables

| Table | Holds |
|---|---|
| `branches`, `fridges` | Names; a fridge belongs to a branch |
| `loggers` | Logger number, unit and reading interval |
| `assignments` | Move history: which logger is in which fridge, from what time, made by hand or by which upload |
| `readings` | Logger, time, original text, value in °C, which upload |
| `imports` | File name, upload time, file fingerprint (to spot the same file twice) |
| `import_items` | Per logger in an upload: branch, fridge, date range, row count |
| `settings` | Temperature limit, display unit, default interval |

### API

| Endpoint | What it does | Used by |
|---|---|---|
| `POST /api/imports/preview` | Reads a file and returns what it found (logger, fridge, unit, date range, bad rows). **Saves nothing** | Upload screen, step 1 |
| `POST /api/imports` | Receives the file plus your confirmed choices, saves the readings, returns what was added and any new incidents | Upload screen, "Import" |
| `GET /api/fridges` | All fridges with status, latest temperature and the "Needs attention" list | Overview |
| `GET /api/fridges/{id}` | One fridge: readings, incidents, gaps for a date range | Fridge page and report |
| `GET /api/report` | The same report as data, for the report screen | Report |
| `GET /api/report.xlsx` | The same as the CSV, as Excel with readable column widths | "Download Excel" |
| `GET /api/report.csv` | Incidents as a file, for **all fridges** or one (`?fridge_id=`), for a date range | "Download CSV" |
| `GET /api/loggers` | Known logger numbers with unit and interval | Upload screen |
| `PUT /api/loggers/{id}` | Changes a logger's interval or unit | Fridge page |
| `GET /api/loggers/{id}/moves` | The logger's move history | Move history |
| `POST /api/loggers/{id}/moves` | "This logger is in fridge X since time T" | "Move logger" |
| `PUT /api/moves/{id}` | Corrects a move's fridge or time | Move history |
| `DELETE /api/moves/{id}` | Deletes a move that was a mistake (any one) | Move history |
| `GET /api/imports` | List of past uploads | Upload history |
| `DELETE /api/imports/{id}` | Removes a wrong upload | Upload history |
| `GET` / `PUT /api/settings` | Read or change the limit and display unit | Settings page |

### Project folders

```
fridge-temp-monitor/
├── backend/
│   ├── app/
│   │   ├── domain/            # pure logic, no web or database
│   │   │   ├── parsing.py     # files, columns, dates, temperatures
│   │   │   ├── cleaning.py    # units, duplicates, ordering, names
│   │   │   ├── incidents.py   # periods above the limit, gaps
│   │   │   └── status.py      # warming trend, fridge status, attention list
│   │   ├── storage/
│   │   │   ├── db.py          # SQLite schema and connection
│   │   │   └── repository.py  # reads and writes
│   │   ├── api/
│   │   │   ├── imports.py
│   │   │   ├── fridges.py     # overview, detail, CSV report
│   │   │   ├── loggers.py     # moves
│   │   │   └── settings.py
│   │   └── main.py            # starts the app, serves the frontend
│   ├── tests/                 # test_parsing.py, test_incidents.py, ...
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/             # Overview, Upload, History, Fridge, Report, Settings
│   │   ├── components/        # AttentionPanel, StatusList, TempChart, ...
│   │   ├── api/               # calls to the backend
│   │   └── App.tsx
│   └── package.json
├── samples/                   # example logger files and combined sheet
├── scripts/
│   └── make_sample_data.py
├── docs/
│   ├── requirements.md
│   ├── plan.md
│   └── ai-log.md
├── CLAUDE.md                  # instructions for the AI tool
├── README.md                  # clone to running
├── NOTES.md                   # decisions, questions, what's left
└── .gitignore
```

## Test-first routine, every step
1. Write the tests, run them, see them fail. Commit `test: ...`.
2. Write the smallest code that passes, tidy it. Commit `feat: ...`.
3. Add anything worth noting to `docs/ai-log.md` (real mistakes or rejected suggestions only).
4. Stop, explain what was built and why, and wait for your OK.

## Steps

| # | Step | Tests written first |
|---|---|---|
| 0 | Git init, `.gitignore`, CLAUDE.md, docs, NOTES.md skeleton, empty backend and frontend | One smoke test on each side |
| 1 | File parsing | Times, both date formats, `ERR`, moved columns, `,` `;` tab, BOM, XLSX |
| 2 | Cleaning | °F suggestion and conversion, duplicates, order, name matching |
| 3 | Incidents and gaps | Brief spike, sustained, open-ended, gap inside an incident, exactly at the limit, a different limit |
| 4 | Warming, status, attention list | Slow climb, stable, spikes only, too little history, stale logger, no logger |
| 5 | Storage and import | Same file twice, delete upload, move there and back, edit and delete any move (first, middle, latest), saved settings, both file shapes, Summer's 16 sample rows end to end |
| 6 | API | Every endpoint above, plus a bad file and a typed new logger, branch, fridge |
| 7 | UI: overview and upload | Attention panel, status list, preview form with typed values |
| 8 | UI: fridge page, report, CSV | Incident list, one fridge vs all |
| 9 | UI: move history, upload history, settings | Delete confirmations, limit confirmation, °C/°F display |
| 10 | Sample data for 12 branches (incl. a Rishon-style slow failure), README, NOTES.md | Clean-clone run |

**Scope warning:** your two reviews added move history, upload history, settings and °C/°F. I no longer expect this to fit in 6-8 hours. Steps 0-8 give a complete, usable product. If time runs short, cut in this order: °F display, XLSX, chart polish, move history screen (moving stays), upload history screen (the backend stays). Anything cut goes into "what's not done" in NOTES.md.

The assignment PDF stays out of the public repo.

## NOTES.md: how we worked (recorded in step 0)
- We first created a clear plan, and I pushed back on it until it fit what I needed, before any code.
- What I changed in that review: the limit became configurable instead of fixed at 5 °C; the "door opening" label became non-definitive; incidents and stale loggers must be clearly visible; logger-to-fridge matching and moves had to be spelled out. Second review: confirmation before changing the limit; logger, branch and fridge can be typed by hand; a changed logger number is never guessed; upload history to fix wrong uploads; full move history where any move can be edited or deleted; "the logger really moved back" (a new move) is kept separate from "that move was a mistake" (delete, with confirmation); report for one or all fridges; optional °F display.

The same points go into `docs/ai-log.md` as the first entries, and later entries are added as the work goes.

## Draft questions for Summer (go into NOTES.md)
- A weekly upload cannot stop a fridge that dies on Tuesday. Can managers upload daily, or can the loggers send data themselves?
- 36+ fridges every 15 minutes is far more than 3,000 rows a week. What is the real interval, and do all fridges have loggers?
- What limit and duration does the inspector actually treat as a violation? Do some fridges need their own limit?
- When exactly was TL-0417 moved, and what now monitors the walk-in?
- Who else should see this, and does it need logins?

## Verification
- `pytest` and `npm test` pass.
- Upload Summer's sample rows. Expected: Rishon cream cakes = Problem, above 5 °C for at least 30 min; Tel Aviv walk-in 9.4 = brief spike; Haifa 38.3 reads 3.5 °C and `ERR` is listed; Jerusalem shows a gap 06:15-08:30; Display 2 is a separate fridge.
- Change the limit to 4.0 and check that the results update.
- Check the pages at phone width (375 px).
- Fresh clone, follow only the README.

## What you do
Review after each step, note your real time spent, create the public GitHub repo (I push only when you ask).
