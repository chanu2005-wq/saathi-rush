# Saathi Rush

One-screen, keyboard-first Python/PyScript arcade game for an event booth. Pack the customer's order and serve it before the 60-second timer expires. Correct serves raise your score and streak, which increases difficulty (longer orders, same time), capped at level 4. Wrong serves reset your streak. Local best score persists across reloads.

## Play
- Keys **1–4** add Bun, Patty, Cheese, Sauce to your tray
- **Enter** serves; **Backspace** removes the last item
- Match the order exactly to score; wrong orders reset your streak
- Tap/click item buttons instead of keys if you prefer
- Voice is **optional** — booths are noisy; typing and taps always work

## Features
- 60-second rounds, one centered column (max-width 672px)
- Four original items (Bun / Patty / Cheese / Sauce) on keys 1–4
- Rising difficulty: streak 0→1→2→3+ maps to levels 1→2→3→4 (capped at 4)
- Listen-only mode hides the order text so you rely on sound
- 4-color high-contrast light/dark themes (#fb972b, #21c2fd, #000, #fff)
- 48px minimum touch targets, visible focus rings, Atkinson Hyperlegible font
- MIT License

## Run
Needs Python 3. No install step.
```
python3 server/server.py
```
Then open http://127.0.0.1:8000.

## Test
```
python3 -m unittest discover -s test
```
42/42 tests pass (scoring, streak, difficulty transitions, timer expiry, voice command parsing, server behavior). `py_compile` is clean on all Python files.

## Architecture
- `client/core.py` — deterministic game logic (pure Python, time and randomness injected for repeatable tests, no browser imports)
- `client/app.py` — UI and browser speech via PyScript (Web Speech API optional); monotonic token guards against stale speech callbacks
- `client/style.css` — flat 4-color design, no shadows or gradients
- `server/server.py` — Python standard library only, serves `client/` on 127.0.0.1:8000
- No backend, AI model, analytics, or storage. Reload resets the round.

## Deploy
Push to a public GitHub repository and enable GitHub Pages. The workflow (`.github/workflows/pages.yml`) publishes only `client/`.

## Accessibility
Keyboard playable, 48px targets, visible focus, light/dark themes, 7:1+ contrast, 200% zoom usable, listen-only mode, voice optional.

## What has not been manually verified
- **Live microphone / real voice audio** — browser tooling could not grant mic access; voice code paths are handled gracefully but not exercised with live audio
- **Exact 360px and 1280px visual review** — no viewport-resize capability available; CSS media queries are in place but not visually verified at those sizes
- **Screen-reader testing** — not performed

## Limitations
English commands only; fixed phrases; number words may not parse. PyScript/Pyodide must load before the app is interactive. Not production-ready.
