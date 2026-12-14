# Notes

## Time spent
_To be filled in at the end._

## How we worked
- We first created a clear plan, and I pushed back on it until it fit what I needed, before any code.
- What I changed in the first review: the limit became configurable instead of fixed at 5 °C; the
  "door opening" label became non-definitive; incidents and stale loggers must be clearly visible;
  logger-to-fridge matching and moves had to be spelled out.
- Later reviews: confirmation before changing the limit; logger, branch and fridge can be typed by
  hand; a changed logger number is never guessed; upload history to fix wrong uploads; any logger
  move can be edited or deleted; "it really moved back" is separate from "that move was a mistake";
  report for one or all fridges; optional °F display.
- Code is written test first, one step at a time, with a review after each step.

## Decisions Summer didn't ask for
See `docs/requirements.md`. _Summary to be written at the end._

## Questions for Summer before this goes live
- A weekly upload cannot stop a fridge that dies on Tuesday. Can managers upload daily, or can the
  loggers send data themselves?
- 36+ fridges every 15 minutes is far more than 3,000 rows a week. What is the real interval, and do
  all fridges have loggers?
- What limit and duration does the inspector actually treat as a violation? Do some fridges need
  their own limit?
- Can you send one raw, untouched file from each kind of logger? We only saw rows pasted into Excel,
  so the column names and file layouts we support are guesses.
- When exactly was TL-0417 moved, and what now monitors the walk-in?
- Who else should see this, and does it need logins?

## What's not done, and one more hour
_To be written at the end._

## Working with AI tools
Details in `docs/ai-log.md`.
