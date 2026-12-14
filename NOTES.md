# Notes

## Time spent
_To be filled in._

## Decisions Summer didn't ask for, and why

The full rules are in [docs/requirements.md](docs/requirements.md). The ones that matter most:

**What counts as a problem**
- **One high reading is "possibly a door opening".** Listed for the inspector, no alarm. Not
  definitive, because we can't know. For a logger recording less often than every 30 minutes it is
  "Unconfirmed" instead: that reading could stand for an hour of warmth.
- **Two or more high readings are an incident.** If the data ends or has a gap before we see it
  recover, the duration says "at least".
- **A gap is "no data", never "fine".** We don't guess whether it was the battery or the logger.
- **Slow warming is flagged before the limit is crossed:** the last day's median against the three
  days before. This is the Rishon case.
- **`ERR` is a failed reading,** not a temperature. Of two values for the same minute, the warmer
  one wins, so a problem is never hidden.

**Not trusting a guess**
- **Fahrenheit is suggested, then confirmed once per logger.** After that a hot fridge is never
  mistaken for Fahrenheit.
- **The app never guesses where a logger is** or that a new number is an old logger renamed. You say.
- **"It really moved back" and "that move was a mistake" are different actions,** because they put
  the same readings in different fridges.
- **Nothing is saved before a preview,** and a wrong upload can be deleted.

**Also added:** configurable limit (with confirmation) and °C/°F display; one "Needs attention" card
per fridge; a note when nobody has uploaded for over a week; a printable, Excel and CSV report that
states the limit used.

**Technical:** incidents are calculated when you look and never stored, so changing the limit or a
logger's unit also corrects past results. SQLite and one server process, so there is nothing to
set up.

## Questions for Summer before this goes live
- A weekly upload cannot stop a fridge that dies on Tuesday. Can managers upload daily, or can the
  loggers send data themselves?
- Twelve branches with a few fridges, every 15 minutes, is about 20,000 rows a week, not 3,000. What
  is the real interval, and does every fridge have a logger?
- Can you send one raw, untouched file from each kind of logger? We only saw rows pasted into Excel,
  so the column names and layouts we support are guesses.
- What limit and duration does the inspector treat as a violation? Do some fridges need their own
  limit?
- When exactly was TL-0417 moved, and what monitors the Tel Aviv walk-in now?
- Should short incidents that are close together count as one? A warming fridge swings around the
  limit, and today each swing is listed.
- Who else should see this, and does it need logins?

## What's not done
- **No logins.** It listens on the laptop only unless you choose otherwise.
- **No alerts or automatic collection.** Problems are seen only after an upload.
- **Deleting a move that replaced another logger** doesn't put the old logger back by itself; you
  also delete its "Taken out of its fridge" entry.
- **Times are local, with no timezone.** A duration across the autumn clock change can be an hour
  off.
- **Slash dates are read day first.** A US-style file would be misread or rejected.
- One limit for all fridges. No old `.xls` files. No Hebrew interface.
- A misspelt fridge name in the combined sheet creates a new fridge. The preview marks it "New".
- Screen tests cover the components with logic, not every page.

**With one more hour:** put the replaced logger back when a move is deleted, then join incidents
that are only a short time apart in the report.

## How we worked
- We first created a clear plan, and I pushed back on it until it fit what I needed, before any
  code. It changed in several rounds: the limit became configurable, the "door opening" label
  non-definitive, stale loggers clearly visible, and logger moves were spelled out.
- Then one step at a time, tests committed first (`test:`) and the code after (`feat:`), with my
  review between steps.
- After the screens worked I asked for a redesign, because it looked like an assignment rather than
  a product.

## Working with AI tools

I used Claude Code. Everything I rejected or that went wrong is in
[docs/ai-log.md](docs/ai-log.md).

**One I rejected:** it wrote far too many tests, 77 after two small steps, mostly one test repeated
over input variations. I saw the count, rejected it, and asked for one test per behaviour.
See the commit `test: keep one test per behaviour` and the rule added to [CLAUDE.md](CLAUDE.md).

**One that passed its tests and was still wrong:** a failed upload could be left half saved, and the
same file was then refused as "already uploaded". All tests were green; the AI found it rereading
its own code, then wrote a failing test before fixing it. See the commits
`test: failed uploads save nothing, no redundant moves` and the `feat:` commit after it.
