"""Unit tests for Saathi Rush game logic (client/core.py).

Time and randomness are injected so every test is repeatable.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), os.pardir, "client"))

import unittest
from core import (
    fresh_state, start_game, new_order, add_item, remove_last, serve,
    pause_timer, resume_timer, time_remaining, is_game_over, end_round,
    ITEMS,
)


class FakeClock:
    """A controllable clock returning seconds as a float."""

    def __init__(self, t=0.0):
        self.t = t

    def __call__(self):
        return self.t

    def advance(self, dt):
        self.t += dt


class CoreTests(unittest.TestCase):

    def test_items_are_four_original(self):
        self.assertEqual(len(ITEMS), 4)
        self.assertEqual(ITEMS, ['Bun', 'Patty', 'Cheese', 'Sauce'])

    def test_fresh_state_defaults(self):
        state = fresh_state()
        self.assertEqual(state['score'], 0)
        self.assertEqual(state['streak'], 0)
        self.assertEqual(state['order'], [])
        self.assertEqual(state['tray'], [])
        self.assertFalse(state['game_over'])

    def test_start_game_generates_order(self):
        clock = FakeClock(100.0)
        state = fresh_state(seed=7, now=clock)
        start_game(state, clock)
        self.assertGreaterEqual(len(state['order']), 1)
        self.assertLessEqual(len(state['order']), 4)
        self.assertTrue(all(i in ITEMS for i in state['order']))
        self.assertEqual(state['tray'], [])
        self.assertEqual(state['score'], 0)

    def test_add_item_keys_1_to_4(self):
        state = fresh_state()
        for key, item in [(1, 'Bun'), (2, 'Patty'), (3, 'Cheese'), (4, 'Sauce')]:
            add_item(state, key)
        self.assertEqual(state['tray'], ['Bun', 'Patty', 'Cheese', 'Sauce'])

    def test_add_item_ignores_invalid_key(self):
        state = fresh_state()
        add_item(state, 0)
        add_item(state, 5)
        add_item(state, 99)
        self.assertEqual(state['tray'], [])

    def test_remove_last(self):
        state = fresh_state()
        add_item(state, 1)
        add_item(state, 2)
        remove_last(state)
        self.assertEqual(state['tray'], ['Bun'])
        remove_last(state)
        self.assertEqual(state['tray'], [])
        remove_last(state)  # empty tray, no error
        self.assertEqual(state['tray'], [])

    def test_serve_correct_matches_order(self):
        state = fresh_state()
        state['order'] = ['Bun', 'Patty']
        state['tray'] = ['Bun', 'Patty']
        self.assertTrue(serve(state))
        self.assertEqual(state['score'], 10)
        self.assertEqual(state['streak'], 1)
        # tray cleared, new order generated
        self.assertEqual(state['tray'], [])

    def test_serve_wrong_resets_streak(self):
        state = fresh_state()
        state['order'] = ['Bun', 'Patty']
        state['tray'] = ['Bun', 'Cheese']
        self.assertFalse(serve(state))
        self.assertEqual(state['score'], 0)
        self.assertEqual(state['streak'], 0)

    def test_streak_bonus(self):
        state = fresh_state()
        # first correct serve: +10, streak 1
        state['order'] = ['Bun']
        state['tray'] = ['Bun']
        serve(state)
        self.assertEqual(state['score'], 10)
        self.assertEqual(state['streak'], 1)
        # second correct serve: +10 + 1*2 = 12, streak 2
        state['order'] = ['Patty']
        state['tray'] = ['Patty']
        serve(state)
        self.assertEqual(state['score'], 22)
        self.assertEqual(state['streak'], 2)

    def test_serve_increments_orders_served(self):
        state = fresh_state()
        state['order'] = ['Bun']
        state['tray'] = ['Bun']
        serve(state)
        self.assertEqual(state['orders_served'], 1)

    def test_time_remaining_starts_at_60(self):
        clock = FakeClock(100.0)
        state = fresh_state(now=clock)
        start_game(state, clock)
        self.assertEqual(time_remaining(state), 60)

    def test_time_remaining_counts_down(self):
        clock = FakeClock(100.0)
        state = fresh_state(now=clock)
        start_game(state, clock)
        clock.advance(10.0)
        self.assertEqual(time_remaining(state), 50)

    def test_time_remaining_clamps_at_zero(self):
        clock = FakeClock(100.0)
        state = fresh_state(now=clock)
        start_game(state, clock)
        clock.advance(70.0)
        self.assertEqual(time_remaining(state), 0)

    def test_is_game_over_when_time_expired(self):
        clock = FakeClock(100.0)
        state = fresh_state(now=clock)
        start_game(state, clock)
        clock.advance(70.0)
        self.assertTrue(is_game_over(state))

    def test_pause_freezes_timer(self):
        clock = FakeClock(100.0)
        state = fresh_state(now=clock)
        start_game(state, clock)
        clock.advance(10.0)  # 50 left
        pause_timer(state, clock)
        clock.advance(30.0)  # time should NOT advance while paused
        self.assertEqual(time_remaining(state), 50)
        resume_timer(state, clock)
        clock.advance(5.0)  # resume, 45 left
        self.assertEqual(time_remaining(state), 45)

    def test_resume_banks_paused_time(self):
        clock = FakeClock(100.0)
        state = fresh_state(now=clock)
        start_game(state, clock)
        clock.advance(10.0)
        pause_timer(state, clock)  # pause at t=110
        clock.advance(100.0)  # lots of real time passes while paused
        resume_timer(state, clock)  # bank 100s of pause
        self.assertEqual(time_remaining(state), 50)

    def test_end_round_updates_best_score(self):
        state = fresh_state()
        state['score'] = 50
        state['best_score'] = 30
        end_round(state)
        self.assertTrue(state['game_over'])
        self.assertEqual(state['best_score'], 50)

    def test_end_round_keeps_higher_best(self):
        state = fresh_state()
        state['score'] = 20
        state['best_score'] = 30
        end_round(state)
        self.assertEqual(state['best_score'], 30)


if __name__ == '__main__':
    unittest.main()
