# AI log

Tool: Claude Code. Real mistakes and rejected suggestions only.

## Planning, before any code
The first plan was pushed back on in several rounds until it fit what was needed.

| AI proposed | Changed to | Why |
|---|---|---|
| Limit fixed at 5 °C | Configurable, with confirmation before a change | The limit may change |
| Label one high reading "Door opening" | "Brief spike, possibly a door opening" | We cannot know the cause |
| Stale loggers only as a fridge status | A "Needs attention" panel | Problems must be visible |
| Pick the logger, branch and fridge from known values | They can also be typed | New or renamed loggers happen |
| Undo only the latest logger move | Full move history; any move can be edited or deleted | Several moves can be entered before the mistake is noticed |
| Deleting a move hands its readings to another fridge | "It really moved back" (new move) is separate from "that move was a mistake" (delete, with confirmation) | The app cannot know which one happened |

## During coding
- **Too many tests.** After step 2 there were 77 tests, mostly one test run over many input
  variations. I rejected that. They were cut to one test per distinct behaviour (see the commit
  `test: keep one test per behaviour`), and later steps follow the same rule.
- **Interval guessed silently.** The code worked out each logger's reading interval from the data,
  with a fixed 15 minute fallback the user could not see or change. I asked for a default in the
  settings and a visible, editable interval per logger.
- **Half-saved uploads.** The first storage code called a function that commits its own transaction
  from inside an import, so a later error left an upload with no readings, which then blocked
  re-uploading that file. All tests passed; the AI found it rereading its own code. Fixed test
  first (`test: failed uploads save nothing, no redundant moves`).
- **One card per issue.** The first overview listed every issue as its own card, so a fridge showed
  up two or three times. Changed to one expandable card per fridge (`test: one attention card per
  fridge`).
- **Leftover fridges.** Deleting a mistaken logger move kept the fridge that the move had created,
  so a typo would stay in the list as "No logger". Unit tests passed; it showed up in a real run of
  the app. Fixed test first (`test: deleting a mistaken move removes the fridge it created`).
- **Docker on the wrong clock.** The first Dockerfile left the container on UTC, so upload times
  showed two hours early. All tests passed; it showed up when the AI ran the container, and was
  fixed before the commit (`feat: run with Docker`).
- **Promised but not built.** The requirements said the preview shows the detected columns and that
  conflicting readings are flagged. Neither is on screen. Found when the docs were checked against
  the app at the end; the docs now say what the app does.
