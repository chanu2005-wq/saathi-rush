# AI Showcase — Saathi Rush

**Event:** Cloud9 x JetBrains Hackathon 2026  
**Project:** Saathi Rush — accessible 60-second order-packing mini game  
**Status:** Submission-ready (code complete; see unverified items below)

## What it is
Saathi Rush is a one-screen, keyboard-first mini game for an event booth. A customer order appears (and is read aloud by speech synthesis); the player packs the matching items using keys 1–4, tap buttons, or optional voice, then serves with Enter before the 60-second timer expires. Correct serves raise the score and streak, which increases difficulty (longer orders, same time). Wrong serves reset the streak. Local best score persists across reloads.

## Built with
- HTML5, CSS3 (flat design, no shadows/gradients, 4-color palette)
- Python 3 standard library only (no frameworks)
- PyScript 2026.7.3 / Pyodide (runs Python in the browser)
- Web Speech API (optional voice input + output)
- Google Fonts (Atkinson Hyperlegible 400/700, Spline Sans Mono 500)

## Accessibility
- Keyboard playable: 1–4 add items, Enter serves, Backspace removes last
- 48px minimum touch targets, visible focus rings, logical tab order
- Light/dark theme toggle (system preference respected)
- 7:1+ text contrast, Atkinson Hyperlegible font, 200% zoom usable
- Listen-only mode hides order text (sound-only play)
- Voice is optional; typing/taps always work

## How to run
```
python3 server/server.py
# open http://localhost:8000
python3 -m unittest discover -s test
```
No install step. The client also works on static hosting (GitHub Pages) — PyScript runs the Python in the browser.

## Verified
- 42/42 unit tests pass (scoring, streak, difficulty transitions, timer expiry, voice command parsing, server behavior)
- py_compile clean on all Python files
- Page loads with 0 console errors; theme toggle, keyboard controls, listen-only, mute, and replay all verified in a real browser

## Unverified items (could not test in this environment)
- **Live microphone / real voice audio** — browser tooling cannot grant mic access; voice recognition code paths are handled gracefully but not exercised with live audio
- **Exact 360px and 1280px viewport testing** — no viewport-resize capability available; CSS media queries are in place but not visually verified at those exact sizes
- **Screen-reader testing** — not performed
- **Timer expiry via real 60-second wait** — covered by fast-clock unit test

## Submission readiness
- [x] MIT LICENSE at repo root
- [x] README with Saathi Rush run instructions and correct test command (`discover -s test`)
- [x] `.idea/` project and run configurations provided for JetBrains IDE usage (no `.junie/` or `.air/` artifacts)
- [x] `vercel.json` at repo root with `rootDirectory: "client"`
- [x] `saathi-rush-logo.svg` copied into `client/assets/` for static hosting
- [x] Google Fonts `<link>` added so Atkinson Hyperlegible and Spline Sans Mono actually load
- [x] Git history clean on `main`

### JetBrains / IDE tooling
PyCharm / IntelliJ IDEA run configurations are provided under `.idea/runConfigurations/`:
- **Run Saathi Rush Server** — launches `server/server.py` from `$PROJECT_DIR$`.
- **Run Saathi Rush Tests** — runs `python -m unittest discover -s test` from `$PROJECT_DIR$`.

`.idea/modules.xml` and `saathi-rush.iml` mark `client/` and `server/` as source folders and `test/` as the test source folder. Personal/machine-local `.idea/` files (`workspace.xml`, `tasks.xml`, `shelf/`, `caches/`) are ignored via `.gitignore`. No `.junie/` or `.air/` artifacts exist in the repository.
