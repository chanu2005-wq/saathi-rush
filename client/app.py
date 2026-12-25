"""Saathi Rush — UI and browser speech, driven by PyScript.

Game logic lives in client/core.py (pure Python, no browser imports, time and
randomness passed in). This file handles DOM rendering, keyboard input (1-4,
Enter, Backspace), optional voice recognition, speech synthesis for reading
orders, localStorage best score, and the 60-second round timer.
"""

import time as _time_mod

from js import document, window, SpeechSynthesisUtterance
from pyodide.ffi import create_proxy

# core.py is loaded before app.py (see index.html) and both run in PyScript's
# shared __main__ namespace, so fresh_state/start_game/serve/etc. are globals here.

# --- Browser APIs ---
synth = window.speechSynthesis
SR = window.SpeechRecognition or window.webkitSpeechRecognition

# --- Module state ---
state = fresh_state()
game_interval = None
speaking = False
best_score = 0
sound_on = True


def _get(id_):
    return document.getElementById(id_)


def _now():
    return _time_mod.time()


def _signal_ready():
    """Tell the vanilla-JS guard that Python is ready; reveal the app."""
    try:
        window.screensaathiReady()
    except Exception:
        pass


# --- Sound / speech ---

def hush():
    try:
        if synth:
            synth.cancel()
    except Exception:
        pass


def speak(text):
    """Speak text via synthesis. Pauses the timer while speaking; the mic
    stays off for the whole duration so the app never hears itself."""
    global speaking
    if not sound_on:
        return
    hush()
    speaking = True
    pause_timer(state, _now)
    utt = SpeechSynthesisUtterance.new(text)

    def on_end(_):
        global speaking
        speaking = False
        resume_timer(state, _now)

    utt.onend = create_proxy(on_end)
    try:
        synth.speak(utt)
    except Exception:
        speaking = False
        resume_timer(state, _now)


# --- Game rendering ---

def _update_hud():
    _get('score').textContent = str(state['score'])
    _get('streak').textContent = str(state['streak'])
    _get('difficulty').textContent = str(state.get('difficulty', 1))
    _get('best').textContent = str(best_score)
    tr = time_remaining(state)
    _get('timer').textContent = str(int(tr))


def _render_order():
    items_el = _get('orderItems')
    tray_el = _get('tray')
    hint_el = _get('listenHint')
    listen_only = _get('listenOnly').checked if _get('listenOnly') else False

    if listen_only:
        items_el.hidden = True
        hint_el.hidden = False
    else:
        items_el.hidden = False
        hint_el.hidden = True
        items_el.textContent = '  '.join(state['order']) if state['order'] else '—'

    if state['tray']:
        tray_el.textContent = 'Tray: ' + ', '.join(state['tray'])
    else:
        tray_el.textContent = 'Tray: empty'


def _next_order():
    """Show a new order and read it aloud (timer paused while speaking)."""
    new_order(state, state['rng'])
    _render_order()
    _update_hud()
    order_text = ', '.join(state['order']) if state['order'] else ''
    speak('Order: ' + order_text + '.')


def _serve():
    """Serve the current tray, score it, and move to the next order."""
    if state['game_over'] or speaking:
        return
    serve(state)
    state['tray'] = []
    _render_order()
    _update_hud()
    if is_game_over(state):
        _game_over()
    else:
        _next_order()


def _game_over():
    global game_interval, best_score
    if game_interval is not None:
        try:
            window.clearInterval(game_interval)
        except Exception:
            pass
        game_interval = None
    hush()
    end_round(state)
    if state['score'] > best_score:
        best_score = state['score']
    try:
        window.localStorage.setItem('saathirush-best', str(best_score))
    except Exception:
        pass
    _get('hud').hidden = True
    _get('orderPanel').hidden = True
    _get('finalScoreValue').textContent = str(state['score'])
    _get('finalStreakValue').textContent = str(state['streak'])
    if state['score'] >= best_score and state['score'] > 0:
        _get('bestMsg').textContent = 'New best score!'
    else:
        _get('bestMsg').textContent = 'Best score: ' + str(best_score)
    _get('gameOver').hidden = False


def _tick(_=None):
    """Timer tick: update HUD and end the round when time expires."""
    if state['game_over']:
        return
    _update_hud()
    if time_remaining(state) <= 0:
        _game_over()


# --- Keyboard ---

def _on_keydown(ev):
    if state['game_over'] or speaking:
        return
    key = ev.key
    if key in ('1', '2', '3', '4'):
        add_item(state, key)
        _render_order()
        _update_hud()
    elif key == 'Enter':
        _serve()
    elif key == 'Backspace':
        remove_last(state)
        _render_order()
        _update_hud()


# --- Voice recognition (optional) ---

def _start_mic(event):
    if state['game_over'] or speaking or not SR:
        return
    hush()
    rec = SR.new()
    rec.lang = 'en-IN'
    heard = False

    def on_result(ev):
        nonlocal heard
        heard = True
        transcript = ev.results[0][0].transcript
        _get('voiceStatus').textContent = 'Heard: ' + transcript
        if rec:
            try:
                rec.abort()
            except Exception:
                pass
        tl = transcript.lower().strip()
        # Map voice to game actions
        if tl in ('one', '1'):
            add_item(state, 1)
        elif tl in ('two', '2'):
            add_item(state, 2)
        elif tl in ('three', '3'):
            add_item(state, 3)
        elif tl in ('four', '4'):
            add_item(state, 4)
        elif tl in ('serve', 'enter', 'done'):
            _serve()
        elif tl in ('backspace', 'remove', 'undo', 'delete'):
            remove_last(state)
        _render_order()
        _update_hud()

    def on_error(ev):
        if ev.error != 'aborted':
            _get('voiceStatus').textContent = 'Voice unavailable; use taps or keys.'

    def on_end(_):
        if not heard and not state['game_over']:
            pass  # silent, just stop listening

    rec.onresult = create_proxy(on_result)
    rec.onerror = create_proxy(on_error)
    rec.onend = create_proxy(on_end)
    try:
        rec.start()
    except Exception:
        _get('voiceStatus').textContent = 'Microphone unavailable; typing works.'


# --- Event handlers ---

def _on_start(event):
    global state, game_interval, best_score, sound_on
    state = fresh_state()
    try:
        saved = window.localStorage.getItem('saathirush-best')
        if saved is not None:
            best_score = int(saved)
    except Exception:
        pass
    sound_on = True
    start_game(state, _now)
    _get('howto').hidden = True
    _get('hud').hidden = False
    _get('orderPanel').hidden = False
    _get('gameOver').hidden = True
    _render_order()
    _update_hud()
    _next_order()
    game_interval = window.setInterval(create_proxy(_tick), 100)


def _on_replay(event):
    _on_start(event)


def _on_theme_toggle(event):
    cycle = {'system': 'dark', 'dark': 'light', 'light': 'system'}
    html = document.documentElement
    current = html.getAttribute('data-theme') or 'system'
    nxt = cycle[current]
    html.setAttribute('data-theme', nxt)
    btn = _get('themeToggle')
    if btn:
        btn.setAttribute('aria-pressed', 'true' if nxt == 'dark' else 'false')
        btn.textContent = 'Use light theme' if nxt == 'dark' else 'Use dark theme'
    try:
        window.localStorage.setItem('saathirush-theme', nxt)
    except Exception:
        pass


def _on_toggle_sound(event):
    global sound_on
    cb = _get('muteSound')
    sound_on = not cb.checked if cb else True
    if not sound_on:
        hush()
        speaking = False
        resume_timer(state, _now)


# --- Wiring ---

def _wire():
    # Start / replay
    sb = _get('startBtn')
    if sb:
        sb.addEventListener('click', create_proxy(_on_start))
    rb = _get('replayBtn')
    if rb:
        rb.addEventListener('click', create_proxy(_on_replay))

    # Serve / remove buttons
    sv = _get('serveBtn')
    if sv:
        sv.addEventListener('click', create_proxy(lambda ev: _serve()))
    rv = _get('removeBtn')
    if rv:
        rv.addEventListener('click', create_proxy(lambda ev: remove_last(state) or _render_order() or _update_hud()))

    # Item buttons (tap)
    for btn in document.querySelectorAll('.item-btn'):
        btn.addEventListener('click', create_proxy(
            lambda ev, k=btn.getAttribute('data-key'): (
                add_item(state, k), _render_order(), _update_hud()
            )
        ))

    # Keyboard
    document.addEventListener('keydown', create_proxy(_on_keydown))

    # Theme
    tt = _get('themeToggle')
    if tt:
        tt.addEventListener('click', create_proxy(_on_theme_toggle))

    # Mute sound
    ms = _get('muteSound')
    if ms:
        ms.addEventListener('change', create_proxy(_on_toggle_sound))

    # Listen-only toggle (re-renders order visibility)
    lo = _get('listenOnly')
    if lo:
        lo.addEventListener('change', create_proxy(lambda ev: _render_order()))

    # Mic (optional voice)
    mic = _get('micBtn')
    if mic:
        mic.addEventListener('click', create_proxy(_start_mic))


def _apply_theme():
    html = document.documentElement
    try:
        saved = window.localStorage.getItem('saathirush-theme')
    except Exception:
        saved = None
    theme = saved if saved in ('system', 'dark', 'light') else 'system'
    html.setAttribute('data-theme', theme)
    tt = _get('themeToggle')
    if tt:
        tt.setAttribute('aria-pressed', 'true' if theme == 'dark' else 'false')
        tt.textContent = 'Use light theme' if theme == 'dark' else 'Use dark theme'


def main():
    """Entry point once PyScript and the DOM are ready."""
    _signal_ready()
    _apply_theme()
    _wire()
    _update_hud()
    # Seed best score into HUD
    _get('best').textContent = str(best_score)
    _render_order()


main()
