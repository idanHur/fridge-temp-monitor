# Requirements

**Must have**
1. **Upload** one or many CSV/XLSX files, in two shapes: a logger file (time + temperature only), or Summer's combined sheet (Logger, Branch, Fridge, Time, Temp).
2. **Preview before saving**: unit, fridges, rows rejected and why; for a logger file also the row count and date range.
3. **Overview** with a "Needs attention" panel, then all fridges, worst first. Search by branch, fridge or logger number, and filter by branch or type (the fridge name without its number).
4. **Fridge page**: chart with the limit line, incidents, data gaps.
5. **Inspector report**: one fridge or all fridges + date range gives every period above the limit (start, end, duration, peak), plus gaps and the limit used. Printable, and Excel or CSV download, named with its dates.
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

**If a logger number changes** (TL-0512 one week, TL-0513 the next): we can't know whether it is a renamed, replacement or unrelated logger, so the app never guesses. A new number is a new logger and you say which fridge it is in. If that fridge already has a logger, the preview says "TL-0513 will replace TL-0512 in this fridge", and importing confirms it. History belongs to the **fridge**, so it continues either way. A fridge has one logger at a time.

### Temperature unit (the Haifa logger)
Haifa's old logger writes Fahrenheit: `38.3` means 3.5 °C.
- Each logger has a saved unit, °C by default.
- For a new logger, if the column header says F, or the typical value is 32 or more, the preview says "These numbers look like Fahrenheit" and pre-selects °F.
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

Only the period up to the next move changes. If it was the first move, there is no earlier fridge: the message says so, and the readings are kept but shown under no fridge until you assign one. If the deleted move replaced another logger, that logger goes back into the fridge.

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
| Same logger and time twice | Identical: count once. Different: use the warmer one |
| Rows out of order, "tel aviv" vs "Tel Aviv" | Sort by time; match names ignoring case and spaces |
| One high reading, normal before and after | Labelled **"Brief spike, possibly a door opening"**. Listed in the report, no alarm. Only for loggers recording every 30 minutes or more often; otherwise "Unconfirmed" |
| Two or more high readings in a row | Incident. Duration runs to the first reading back at or below the limit; if the data ends first, "at least X" |
| One high reading with nothing after it | "Unconfirmed", shown as a warning |
| Gap | More than 2× the logger's interval (set per logger). Shown as "unknown", never assumed fine. We don't guess the cause |
| Slowly warming | Median of the last 24 h at least 1 °C above the median of the 3 days before (needs that history) |
| Stale logger | Last reading more than 2 days behind the newest upload |

**Fridge status:** Problem (open incident) > Warning (warming, recent incident, unconfirmed reading, gap) > No recent data / No logger > OK.

**Out of scope:** logins, hosting, email or SMS alerts, reading Summer's mailbox, per-fridge limits, freezers, Hebrew UI.
