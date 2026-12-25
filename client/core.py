"""Saathi Rush — deterministic game logic.

Time (`now`) and randomness (`rng`) are passed in so tests are repeatable.
No browser imports.
"""

import random

# Four original items, mapped to keys 1-4.
ITEMS = ['Bun', 'Patty', 'Cheese', 'Sauce']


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
    """Begin a new 60-second round with a fresh order."""
    if now is not None:
        state['now'] = now
    state['score'] = 0
    state['streak'] = 0
    state['orders_served'] = 0
    state['game_over'] = False
    state['pause_offset'] = 0.0
    state['paused_since'] = None
    state['round_start'] = state['now']() if state['now'] else None
    new_order(state, state['rng'])


def new_order(state, rng=None):
    """Generate a random customer order (1-4 items) and clear the tray."""
    if rng is None:
        rng = state['rng']
    count = rng.randint(1, 4)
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
