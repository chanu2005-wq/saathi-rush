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

- **Core Order & Tray Loop (`client/core.py`):** Random 1–4 item orders, tray management (`1–4` add, `Backspace` remove last, `Enter` serve), streak tracking (`+10 + streak×2`), `localStorage` best score, and a 60-second timer with pause/resume.
- **Rising Difficulty:** Streak-driven difficulty levels (1–4, capped at 4) that scale order length while preserving the 1–4 tray/key layout; wrong serves reset streak and level.
- **Voice & Audio Hardening (`client/app.py`):** Optional speech recognition (`isFinal`-gated, spoken-digit normalization, command classification), speech synthesis with mute toggle, timer pause during speech, mic kept off while speaking, and monotonic `round_token` guards against stale callbacks on mute, order change, game-over, or replay.
- **Accessibility & Modes:** Listen-only mode (hides order text, shows hint), light/dark high-contrast themes, Atkinson Hyperlegible + Spline Sans Mono typography, visible focus rings, and no shadows or gradients.

## Project Structure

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
