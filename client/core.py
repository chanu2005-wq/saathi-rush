"""Saathi Rush — deterministic game logic.

Time (`now`) and randomness (`rng`) are passed in so tests are repeatable.
No browser imports.
"""

import random
import re

# Four original items, mapped to keys 1-4.
ITEMS = ['Bun', 'Patty', 'Cheese', 'Sauce']

# Spoken digit words expanded to digits for deterministic command parsing.
_DIGIT_WORDS = {
    'zero': '0', 'oh': '0',
    'one': '1', 'two': '2', 'three': '3', 'four': '4',
}


def difficulty_for_streak(streak):
    """Map a serving streak to a difficulty level, capped at 4.

    Rising streak raises order complexity (more items to pack in the same
    60 seconds), which is the serve-window pressure. Never breaks the
    1-4 item tray / keys 1-4 mechanics.
    """
    return min(4, 1 + int(streak))


def normalize_transcript(text):
    """Normalize a voice transcript for deterministic command parsing.

    Lowercases, strips punctuation, expands spoken digit words (one→1,
    oh→0, etc.), and collapses whitespace. Pure and side-effect free so it
    can be tested without a browser or microphone.
    """
    t = str(text).lower().strip()
    t = re.sub(r'[.,!?]', '', t)
    words = []
    for w in t.split():
        words.append(_DIGIT_WORDS.get(w, w))
    return ' '.join(words)


def classify_voice_command(text):
    """Classify a normalized voice transcript into a deterministic game action.

    Returns a tuple, or None when the transcript is unclear:
      ('add', n)        add item n (1-4) to the tray
      ('serve',)        serve the current tray
      ('remove',)       remove the last item from the tray
      ('stop_listening',) stop voice recognition
      None              unclear / not understood
    """
    t = normalize_transcript(text)
    if not t:
        return None

    if t in ('stop listening', 'stop voice', 'quit listening',
             'stop assistant', 'stop'):
        return ('stop_listening',)

    if t in ('serve', 'enter', 'done', 'submit', 'okay', 'ok', 'yes'):
        return ('serve',)

    if t in ('backspace', 'remove', 'undo', 'delete', 'remove last',
             'clear last', 'clear'):
        return ('remove',)

    # Single digit item: "one", "1", "add one", "pack one", etc.
    m = re.match(r'^(?:add|pack|get|take|need|item)\s+([1-4])$', t)
    if m:
        return ('add', int(m.group(1)))
    m = re.match(r'^([1-4])$', t)
    if m:
        return ('add', int(m.group(1)))

    return None


def fresh_state(seed=None, now=None):
    """Create a new game state.

    `seed` seeds the RNG for repeatable order generation.
    `now` is a callable returning the current time in seconds (float).
    """
    return {
        'rng': random.Random(seed),
        'now': now,
        'score': 0,
        'streak': 0,
        'difficulty': 1,
        'round_seconds': 60,
        'round_start': None,
        'pause_offset': 0.0,
        'paused_since': None,
        'order': [],
        'tray': [],
        'game_over': False,
        'listen_only': False,
        'best_score': 0,
        'orders_served': 0,
    }


def start_game(state, now=None):
    """Begin a new 60-second round with a fresh order. Replay resets
    score, streak and difficulty back to the start."""
    if now is not None:
        state['now'] = now
    state['score'] = 0
    state['streak'] = 0
    state['difficulty'] = 1
    state['orders_served'] = 0
    state['game_over'] = False
    state['pause_offset'] = 0.0
    state['paused_since'] = None
    state['round_start'] = state['now']() if state['now'] else None
    new_order(state, state['rng'])


def new_order(state, rng=None):
    """Generate a random customer order and clear the tray.

    Order length scales with difficulty: higher streaks produce longer
    orders, so players must pack more items within the same round time.
    The item count always stays within 1-4.
    """
    if rng is None:
        rng = state['rng']
    level = difficulty_for_streak(state['streak'])
    state['difficulty'] = level
    if level == 1:
        count = rng.randint(1, 2)
    elif level == 2:
        count = rng.randint(1, 3)
    elif level == 3:
        count = rng.randint(2, 4)
    else:  # level 4
        count = rng.randint(3, 4)
    state['order'] = [ITEMS[rng.randint(0, 3)] for _ in range(count)]
    state['tray'] = []


def add_item(state, key):
    """Add the item for key 1-4 to the tray."""
    idx = int(key) - 1
    if 0 <= idx < len(ITEMS):
        state['tray'].append(ITEMS[idx])


def remove_last(state):
    """Remove the last item from the tray."""
    if state['tray']:
        state['tray'].pop()


def serve(state, rng=None):
    """Serve the tray. Returns True if it matches the order exactly."""
    if rng is None:
        rng = state['rng']
    correct = list(state['tray']) == list(state['order'])
    if correct:
        state['score'] += 10 + state['streak'] * 2
        state['streak'] += 1
    else:
        state['streak'] = 0
    state['orders_served'] += 1
    new_order(state, rng)
    return correct


def pause_timer(state, now=None):
    """Pause the round timer (e.g. while an order is spoken)."""
    if state.get('paused_since') is None and now is not None:
        state['paused_since'] = now()


def resume_timer(state, now=None):
    """Resume the round timer and bank the paused time."""
    if state.get('paused_since') is not None and now is not None:
        state['pause_offset'] = state.get('pause_offset', 0.0) + (now() - state['paused_since'])
        state['paused_since'] = None


def time_remaining(state):
    """Seconds left in the round. Freezes while paused."""
    if state['game_over']:
        return 0
    if state['round_start'] is None or state['now'] is None:
        return state['round_seconds']
    if state.get('paused_since') is not None:
        elapsed = state['paused_since'] - state['round_start'] - state.get('pause_offset', 0.0)
    else:
        elapsed = state['now']() - state['round_start'] - state.get('pause_offset', 0.0)
    return max(0, state['round_seconds'] - elapsed)


def is_game_over(state):
    return state['game_over'] or time_remaining(state) <= 0


def end_round(state):
    state['game_over'] = True
    if state['score'] > state['best_score']:
        state['best_score'] = state['score']
