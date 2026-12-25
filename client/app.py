"""UI and browser speech for ScreenSaathi, driven by PyScript.

Imports the deterministic command parser from core.py (no browser imports
there) and handles DOM rendering, speech recognition, and speech synthesis
here.
"""

from js import document, window, SpeechSynthesisUtterance
from pyodide.ffi import create_proxy

# core.py is loaded before app.py (see index.html) and both run in PyScript's
# shared __main__ namespace, so fresh/run/HELP/normalize_command/STOP_LISTENING
# are available as globals here.

# --- Browser APIs ---
synth = window.speechSynthesis
SR = window.SpeechRecognition or window.webkitSpeechRecognition

# --- State ---
state = fresh()
last = ''
rec = None
assistant_active = False
silent_attempts = 0


def _get(id_):
    return document.getElementById(id_)


def hush():
    try:
        if synth:
            synth.cancel()
    except Exception:
        pass


def announce(text):
    """Update the live region and optionally speak. Announces each reply once."""
    global last
    last = text
    el = _get('status')
    if el:
        el.textContent = text
    hush()
    speak_cb = _get('speak')
    if speak_cb and speak_cb.checked and synth:
        try:
            utt = SpeechSynthesisUtterance.new(text)
            synth.speak(utt)
        except Exception:
            pass


# --- Loading readiness ---

def _signal_ready():
    try:
        window.screensaathiReady()
    except Exception:
        pass


# --- Voice assistant ---

def _assistant_heard(text):
    el = _get('heard')
    if el:
        el.textContent = text


def _assistant_ui(active):
    ab = _get('assistant')
    asb = _get('assistantStop')
    if ab:
        ab.hidden = active
    if asb:
        asb.hidden = not active


def _assistant_speak_and_listen(text, final=False):
    """Speak text via synthesis, then re-enter listening when done.

    Never listens while the app is speaking, so it cannot hear its own replies.
    """
    global assistant_active
    if assistant_active is False and not final:
        return
    el = _get('status')
    if el:
        el.textContent = text
    global last
    last = text
    hush()
    utt = SpeechSynthesisUtterance.new(text)

    def on_end(_):
        if not assistant_active:
            return
        if final:
            stop_voice_assistant(None)
            return
        window.setTimeout(create_proxy(lambda __: _assistant_listen()), 400)

    utt.onend = create_proxy(on_end)
    try:
        synth.speak(utt)
    except Exception:
        if assistant_active and not final:
            window.setTimeout(create_proxy(lambda __: _assistant_listen()), 400)


def start_voice_assistant(event):
    global assistant_active, silent_attempts, rec
    assistant_active = True
    silent_attempts = 0
    hush()
    if rec:
        try:
            rec.abort()
        except Exception:
            pass
    speak_cb = _get('speak')
    if speak_cb:
        speak_cb.checked = True
    _assistant_ui(True)
    _assistant_heard('')
    _assistant_speak_and_listen(
        'Hello. I am your voice assistant. Say a command, or say stop listening.'
    )


def stop_voice_assistant(event=None):
    global assistant_active, silent_attempts, rec
    assistant_active = False
    silent_attempts = 0
    hush()
    if rec:
        try:
            rec.abort()
        except Exception:
            pass
    _assistant_ui(False)
    _assistant_heard('')
    announce('Voice assistant stopped.')


def _assistant_listen():
    global rec, assistant_active, silent_attempts
    if not assistant_active:
        return
    hush()
    if rec:
        try:
            rec.abort()
        except Exception:
            pass
    if not SR:
        announce('Voice input is not supported in this browser. Typing still works.')
        assistant_active = False
        _assistant_ui(False)
        _assistant_heard('')
        return
    try:
        speaking = bool(getattr(synth, 'speaking', False))
    except Exception:
        speaking = False
    if speaking:
        window.setTimeout(create_proxy(lambda _: _assistant_listen()), 600)
        return
    rec = SR.new()
    rec.lang = 'en-IN'
    heard = [False]
    failed = [False]

    def on_result(ev):
        global state
        heard[0] = True
        transcript = ev.results[0][0].transcript
        _assistant_heard('Heard: ' + transcript)
        if rec:
            try:
                rec.abort()
            except Exception:
                pass
        tl = transcript.lower().strip()
        if tl in ('stop listening', 'stop voice', 'quit listening', 'stop assistant'):
            stop_voice_assistant(None)
            return
        result = run(state, transcript,
                     _get('private').checked if _get('private') else False)
        if result['say'] == STOP_LISTENING:
            stop_voice_assistant(None)
            return
        state = result['state']
        render()
        _assistant_speak_and_listen(result['say'])

    def on_error(ev):
        if ev.error == 'aborted':
            return
        failed[0] = True
        if ev.error in ('not-allowed', 'service-not-allowed'):
            _assistant_speak_and_listen(
                'Microphone permission was denied. Typing still works.', final=True
            )
        else:
            _assistant_speak_and_listen(
                'Voice input failed. Typing still works.', final=True
            )

    def on_end(_):
        global silent_attempts
        if not assistant_active:
            return
        if not heard[0] and not failed[0]:
            silent_attempts += 1
            if silent_attempts >= 2:
                _assistant_speak_and_listen(
                    'I did not hear anything twice. Stopping voice assistant.',
                    final=True,
                )
                return
            _assistant_speak_and_listen(
                'I did not hear that. Try again, or say stop listening.'
            )

    rec.onresult = create_proxy(on_result)
    rec.onerror = create_proxy(on_error)
    rec.onend = create_proxy(on_end)
    try:
        rec.start()
    except Exception:
        announce('Voice input could not start. Type your command.')
        assistant_active = False
        _assistant_ui(False)
        _assistant_heard('')


# --- Rendering ---

def _describe_words(o, priv=False):
    paid = 'paid' if o['paid'] else 'not paid'
    packed = 'packed' if o['packed'] else 'not packed'
    base = "Order {id}: {paid}, {packed}.".format(id=o['id'], paid=paid, packed=packed)
    if priv:
        return "Order {id}: {customer}, {amount} rupees, {paid}, {packed}.".format(
            id=o['id'], customer=o['customer'], amount=o['amount'], paid=paid, packed=packed)
    return base


def render():
    """Redraw all derived UI from current state."""
    # Orders panel: one card per order
    ul = _get('orders-list')
    if ul:
        ul.innerHTML = ''
        for o in state['orders']:
            card = document.createElement('div')
            card.className = 'order-card'
            priv = _get('private').checked if _get('private') else False
            detail = _describe_words(o, priv)
            paid_word = 'Paid' if o['paid'] else 'Not paid'
            packed_word = 'Packed' if o['packed'] else 'Not packed'
            paid_marker = '' if o['paid'] else ' <span class="marker-orange">unpaid</span>'
            card.innerHTML = (
                '<div class="order-number-amount">'
                '<span class="order-number">{id}</span>'
                '<span class="order-amount">{amount} rupees</span>'
                '</div>'
                '<ul class="order-detail">'
                '<li><strong>Customer:</strong> {customer}</li>'
                '<li><strong>Payment:</strong> {paid}{marker}</li>'
                '<li><strong>Packing:</strong> {packed}</li>'
                '</ul>'
            ).format(
                id=o['id'], amount=o['amount'], customer=o['customer'],
                paid=paid_word, marker=paid_marker, packed=packed_word,
            )
            if not o['packed']:
                btn = document.createElement('button')
                btn.type = 'button'
                btn.className = 'mark-packed'
                cmd = 'mark {id} packed'.format(id=o['id'])
                btn.textContent = 'Mark order {id} packed'.format(id=o['id'])
                btn.setAttribute('data-cmd', cmd)
                btn.addEventListener('click', create_proxy(_make_cmd_handler(cmd)))
                card.appendChild(btn)
            ul.appendChild(card)

    # Drafts list
    drafts_el = _get('drafts')
    if drafts_el:
        drafts_el.innerHTML = ''
        if state['drafts']:
            for d in state['drafts']:
                li = document.createElement('li')
                li.textContent = '{qty} × {item}'.format(qty=d['qty'], item=d['item'])
                drafts_el.appendChild(li)
        else:
            li = document.createElement('li')
            li.textContent = 'No restock drafts yet.'
            drafts_el.appendChild(li)

    # Confirm / Cancel buttons reflect whether a change is pending
    pending = bool(state.get('pending'))
    for bid in ['confirm', 'cancel']:
        btn = _get(bid)
        if btn:
            btn.disabled = not pending

    # Confirmation view shown while a change is pending
    cv = _get('view-confirm')
    pt = _get('previewText')
    if state.get('pending'):
        p = state['pending']
        if p['type'] == 'pack':
            o = next((x for x in state['orders'] if x['id'] == p['id']), None)
            oid = p['id']
            current = 'packed' if (o and o.get('packed')) else 'not packed'
            pt.innerHTML = (
                '<strong>Mark order {id} packed.</strong><br>'
                'Current: {current}.<br>'
                'New: packed.'
            ).format(id=oid, current=current)
        else:
            pt.innerHTML = (
                '<strong>Save restock draft.</strong><br>'
                'Current: no draft saved.<br>'
                'New: {qty} {item}.'
            ).format(qty=p['qty'], item=p['item'])
        cv.hidden = False
    else:
        cv.hidden = True


def act(cmd):
    """Run a command, re-render, announce the reply."""
    global state
    result = run(state, cmd, _get('private').checked if _get('private') else False)
    state = result['state']
    render()
    announce(result['say'])


# --- Event handlers ---

def _make_cmd_handler(cmd):
    def handler(event):
        act(cmd)
    return create_proxy(handler)


def _on_form_submit(event):
    event.preventDefault()
    cmd_input = _get('command')
    if cmd_input:
        act(cmd_input.value)
        cmd_input.value = ''
        cmd_input.focus()


def _on_stock_submit(event):
    event.preventDefault()
    act('restock {} {}'.format(_get('qty').value, _get('item').value))


def _on_back_home(event):
    if state.get('pending'):
        act('cancel')
    show_view('home')


def _on_repeat(event):
    t = last
    status = _get('status')
    if status:
        status.textContent = ''
    window.setTimeout(create_proxy(lambda _: announce(t)), 100)


def _on_stop(event):
    hush()
    global rec
    if rec:
        try:
            rec.abort()
        except Exception:
            pass


def _on_speak_change(event):
    if event.target.checked:
        announce('Spoken replies on.')
    else:
        hush()


def _on_reset(event):
    global state
    state = fresh()
    render()
    announce('Demo data reset.')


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
        window.localStorage.setItem('screensaathi-theme', nxt)
    except Exception:
        pass


def _on_mic_click(event):
    global rec
    hush()
    if rec:
        try:
            rec.abort()
        except Exception:
            pass
    if not SR:
        announce('Voice input is not supported in this browser. Type commands or use the buttons.')
        return
    rec = SR.new()
    rec.lang = 'en-IN'
    heard = False
    failed = False

    def on_result(ev):
        nonlocal heard
        heard = True
        act(ev.results[0][0].transcript)

    def on_error(ev):
        nonlocal failed
        if ev.error == 'aborted':
            return
        failed = True
        if ev.error in ('not-allowed', 'service-not-allowed'):
            announce('Microphone permission was denied. Type your command, or allow the microphone in browser settings.')
        else:
            announce('Voice input failed ({}). Type your command instead.'.format(ev.error))

    def on_end(_):
        if not heard and not failed:
            announce('I heard nothing. Try again or type your command.')

    rec.onresult = create_proxy(on_result)
    rec.onerror = create_proxy(on_error)
    rec.onend = create_proxy(on_end)
    try:
        rec.start()
        _get('status').textContent = 'Listening…'
    except Exception:
        announce('Voice input could not start. Type your command.')


def show_view(name):
    """Switch views; move focus to the new view's heading.

    When a change is pending, the confirmation view is shown instead.
    """
    if state.get('pending') and name != 'confirm':
        name = 'confirm'
    for v in ['home', 'orders', 'restock', 'confirm']:
        el = _get('view-' + v)
        if el:
            el.hidden = v != name
    tabs = document.querySelectorAll('nav[aria-label="Views"] button')
    for tab in tabs:
        pressed = tab.getAttribute('data-view') == name and name != 'confirm'
        tab.setAttribute('aria-pressed', 'true' if pressed else 'false')
    heading = _get(name + '-heading')
    if heading:
        heading.focus()
        heading.scrollIntoView({'block': 'nearest'})
    render()


# --- Wiring ---

def _wire():
    # View tabs
    for tab in document.querySelectorAll('nav[aria-label="Views"] button'):
        tab.addEventListener('click', create_proxy(lambda ev, t=tab: show_view(t.getAttribute('data-view'))))

    # Back to Home (confirm view)
    bh = _get('back-home')
    if bh:
        bh.addEventListener('click', create_proxy(_on_back_home))

    # Command form
    form = _get('cmdForm')
    if form:
        form.onsubmit = create_proxy(_on_form_submit)

    # Restock form
    sform = _get('stockForm')
    if sform:
        sform.onsubmit = create_proxy(_on_stock_submit)

    # data-cmd buttons (order cards, header buttons)
    for btn in document.querySelectorAll('[data-cmd]'):
        btn.addEventListener('click', _make_cmd_handler(btn.getAttribute('data-cmd')))

    # Confirm / Cancel in confirm view
    cp = _get('confirmPending')
    if cp:
        cp.addEventListener('click', create_proxy(lambda ev: act('confirm')))
    ccl = _get('cancelPending')
    if ccl:
        ccl.addEventListener('click', create_proxy(lambda ev: act('cancel')))

    # Repeat / Stop (home)
    rb = _get('repeat')
    if rb:
        rb.addEventListener('click', create_proxy(_on_repeat))
    sb = _get('stop')
    if sb:
        sb.addEventListener('click', create_proxy(_on_stop))

    # Speak toggle
    scb = _get('speak')
    if scb:
        scb.onchange = create_proxy(_on_speak_change)

    # Reset
    rst = _get('reset')
    if rst:
        rst.addEventListener('click', create_proxy(_on_reset))

    # Theme toggle
    tt = _get('themeToggle')
    if tt:
        tt.addEventListener('click', create_proxy(_on_theme_toggle))

    # Mic (one-shot)
    mic = _get('mic')
    if mic:
        mic.addEventListener('click', create_proxy(_on_mic_click))

    # Voice assistant toggle
    ab = _get('assistant')
    if ab:
        ab.addEventListener('click', create_proxy(start_voice_assistant))
    asb = _get('assistantStop')
    if asb:
        asb.addEventListener('click', create_proxy(stop_voice_assistant))

    # Help text
    help_el = _get('help')
    if help_el:
        help_el.textContent = HELP


def _apply_theme():
    html = document.documentElement
    try:
        saved = window.localStorage.getItem('screensaathi-theme')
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
    show_view('home')
    announce('Ready. Type help, or use the buttons.')


main()
