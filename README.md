# ScreenSaathi

Voice and keyboard demo that helps a small-business owner who is visually impaired review orders and draft a restock note. Demo data only.

## Run
Needs Python 3 (server) and Node 18+ (tests use Python's unittest). No install step.
`python server/server.py`, then open http://localhost:8000. `python -m unittest discover tests`. The client also works on static hosting (GitHub Pages) — PyScript runs the Python in the browser.

## Architecture
One responsive HTML page with Home, Orders and Restock draft views. Data persists when you switch views because all views share one state. `client/core.py` is a deterministic command parser (pure Python, no browser imports); `client/app.py` is the UI and browser speech, driven by PyScript; `client/style.css` provides the ledger design. `server/server.py` serves `client/` with only the Python standard library. No backend, AI model, analytics or storage. Reload resets data.

The page is published to GitHub Pages from `client/` only.

## Views
- **Home** — latest reply, command box, voice button, confirm/cancel, repeat/stop, speak/replies and private/names toggles, help.
- **Orders** — demo orders 104 to 107; read all orders or unpaid orders; mark an order packed.
- **Restock draft** — preview a restock draft, then confirm to save it (drafts are never hard-coded).

While a change is pending a confirmation view appears showing the preview; confirm or cancel before anything else. A new command cancels a pending change. Nothing is saved without confirmation.

## Commands
- `read orders` — hear all demo orders
- `check payment 105` / `check order 105` — hear one order's status
- `unpaid orders` — hear unpaid orders
- `mark 104 packed` — preview packing, then `confirm` or `cancel`
- `restock 5 rice` — preview a draft, then `confirm` or `cancel`
- `confirm` / `cancel` — apply or drop the pending change
- `repeat` — repeat the last reply; `stop` — stop speaking

## Accessibility
Semantic headings, labels, table headers, a live status region, skip link, visible focus, light and dark themes (system preference plus manual toggle), relative text sizes, 48px touch targets, inline SVG-free design. Speech is off by default to avoid talking over screen readers. Every voice action also works by keyboard. Each reply is announced once through the live region.

## Privacy and safety
Names and amounts are left out of replies unless you turn them on (they stay visible in the table). Changes need a preview and confirmation. Voice recognition is provided by the browser and may send audio to a remote service; typing avoids this. Spoken output uses your browser or system voice, which may also be remote.

## Test it
Type `read orders`, `check payment 105`, `check order 104`, `mark 104 packed`, `confirm`, `restock 5 rice`, `cancel`, `repeat`.

## Deploy
Push to a public GitHub repository and enable GitHub Pages. The workflow publishes only `client/`. Test the microphone on the HTTPS URL.

## Limitations
English commands only; fixed phrases; number words may not parse. Reads only this demo. Speech recognition varies by browser. PyScript/Pyodide must load before the app is interactive. Not tested with screen readers or by visually impaired users. Not production-ready.
