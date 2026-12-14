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
