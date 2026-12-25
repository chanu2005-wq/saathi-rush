<p align="center">
  <img
    src="./saathi-rush-logo.svg"
    alt="SAATHI RUSH"
    width="600"
  />
</p>

# Saathi Rush

A single-screen Python/PyScript arcade game built for fast keyboard, touch, and optional voice play—designed around a 4-color high-contrast system (`#fb972b`, `#21c2fd`, `#000`, `#fff`), 48px minimum interactive targets, and deterministic unit tests.

- **Live Demo:** https://saathi-rush-client.vercel.app/
- **Repository:** https://github.com/chanu2005-wq/saathi-rush
- **License:** MIT

## Features
<<<<<<< HEAD
=======
- 60-second rounds, one centered column (max-width 672px)
- Four original items (Bun / Patty / Cheese / Sauce) on keys 1–4
- Rising difficulty: streak 0→1→2→3+ maps to levels 1→2→3→4 (capped at 4)
- Listen-only mode hides the order text so you rely on sound
- 4-color high-contrast light/dark themes (#fb972b, #21c2fd, #000, #fff)
- 48px minimum touch targets, visible focus rings, Atkinson Hyperlegible and Spline Sans Mono fonts (loaded via Google Fonts)
- MIT License
>>>>>>> ad3e253 (fix: audit gaps - fonts, logo asset, vercel config, JetBrains docs)

- **Core Order & Tray Loop (`client/core.py`):** Random 1–4 item orders, tray management (`1–4` add, `Backspace` remove last, `Enter` serve), streak tracking (`+10 + streak×2`), `localStorage` best score, and a 60-second timer with pause/resume.
- **Rising Difficulty:** Streak-driven difficulty levels (1–4, capped at 4) that scale order length while preserving the 1–4 tray/key layout; wrong serves reset streak and level.
- **Voice & Audio Hardening (`client/app.py`):** Optional speech recognition (`isFinal`-gated, spoken-digit normalization, command classification), speech synthesis with mute toggle, timer pause during speech, mic kept off while speaking, and monotonic `round_token` guards against stale callbacks on mute, order change, game-over, or replay.
- **Accessibility & Modes:** Listen-only mode (hides order text, shows hint), light/dark high-contrast themes, Atkinson Hyperlegible + Spline Sans Mono typography, visible focus rings, and no shadows or gradients.

## Project Structure

<<<<<<< HEAD
```text
├── client/
│   ├── index.html      # Single-screen UI, HUD (Score, Streak, Level, Timer, Best), controls
│   ├── style.css       # 4-color palette, responsive layout, 48px targets, theme rules
│   ├── core.py         # Pure game logic, difficulty scaling, transcript/command helpers
│   └── app.py          # PyScript game loop, keyboard/voice glue, speech/timer guards
├── server/
│   └── server.py       # Local dev server serving client/
├── test/
│   ├── test_core.py    # Unit tests (core, difficulty, voice commands, timer expiry)
│   └── test_server.py  # HTTP & static-serving integration tests
└── AI_SHOWCASE.md      # Workflow notes for hackathon / bonus-prize documentation
=======
## Architecture
- `client/core.py` — deterministic game logic (pure Python, time and randomness injected for repeatable tests, no browser imports)
- `client/app.py` — UI and browser speech via PyScript (Web Speech API optional); monotonic token guards against stale speech callbacks
- `client/style.css` — flat 4-color design, no shadows or gradients
- `server/server.py` — Python standard library only, serves `client/` on 127.0.0.1:8000
- No backend, AI model, analytics, or storage. Reload resets the round.

## Deploy
Push to a public GitHub repository and enable GitHub Pages. The workflow (`.github/workflows/pages.yml`) publishes only `client/`.

A `vercel.json` at the repo root sets `rootDirectory: "client"` for optional Vercel deployment.

## Accessibility
Keyboard playable, 48px targets, visible focus, light/dark themes, 7:1+ contrast, 200% zoom usable, listen-only mode, voice optional.

## What has not been manually verified
- **Live microphone / real voice audio** — browser tooling could not grant mic access; voice code paths are handled gracefully but not exercised with live audio
- **Exact 360px and 1280px visual review** — no viewport-resize capability available; CSS media queries are in place but not visually verified at those sizes
- **Screen-reader testing** — not performed

## Development environment
No `.idea/`, `.junie/`, or `.air/` directories exist in the repository, and no JetBrains IDE-specific configurations were created or fabricated. Development and checks were performed using standard command-line tools (Python, unittest, py_compile, curl) and a real browser for manual review.

## Limitations
English commands only; fixed phrases; number words may not parse. PyScript/Pyodide must load before the app is interactive. Not production-ready.
>>>>>>> ad3e253 (fix: audit gaps - fonts, logo asset, vercel config, JetBrains docs)
