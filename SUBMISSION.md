# Submission drafts ([REVIEW] = yours to confirm)

## Project Story
**Inspiration** [REVIEW: replace with your real reason] Routine checks such as "is this order paid?" should not depend on seeing a screen.

**What it does** ScreenSaathi is a demo where you type, tap or speak commands to hear order and payment status, preview a packing update and draft a restock note. Nothing changes until you confirm. It uses demo data and reads only its own screen.

**How we built it** Plain HTML and CSS, with Python logic running in the browser via PyScript (Pyodide). `client/core.py` is a deterministic command parser with no AI model. `client/app.py` handles the UI and browser speech through PyScript. `server/server.py` serves the client with only the Python standard library. Tests use Python's unittest. [REVIEW: add team, tools and your own work; the first version of the code was generated with AI assistance]

**Challenges** Keeping spoken replies from clashing with screen readers, stopping an old preview from being confirmed by mistake, and keeping names and amounts out of speech by default.

**What we learned** [REVIEW: your own learning. Possible: confirmation design matters as much as recognition.]

## Methodology
The demo addresses a narrow task: checking orders and preparing routine changes without sight. Fixed commands make results predictable. Each change is previewed, then confirmed or cancelled; any other command discards it. Voice is optional. Limits: simulated data, English only, no arbitrary screen reading, no user or screen-reader testing yet.

## Built with
html, css, python, pyscript, pyodide, web-speech-api

## Links
Demo: [ADD]. Repository: [ADD]. Judge credentials: none needed.

## Gallery shot list (not yet created)
1. Start screen. Alt: "ScreenSaathi command box and demo notice."
2. Packing preview. Alt: "Preview to pack order 104 with Confirm and Cancel."
3. Order table. Alt: "Four demo orders (104 to 107) with payment and packing status."
4. Restock draft. Alt: "Saved draft for 5 rice."

## Video script (under 3:00)
- 0:00 "ScreenSaathi is a voice and keyboard demo for small-business tasks. All data is made up."
- 0:20 Turn on speech; say "help".
- 0:45 "check payment 105": "Payment status without reading names or amounts."
- 1:10 "mark 104 packed", then "confirm": "Nothing changes until I confirm."
- 1:40 Keyboard only: restock 5 rice, cancel, then repeat and confirm.
- 2:10 Show typing fallback and privacy note.
- 2:30 Show the work you really did, then limitations.

## JetBrains evidence log
| Date | Tool and version | Task | Files/commit | Screenshot |
|---|---|---|---|---|
| | | | | |
