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
    difficulty_for_streak, normalize_transcript, classify_voice_command,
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

    def test_timer_expiry_game_over_preserves_best_score(self):
        clock = FakeClock(100.0)
        state = fresh_state(now=clock)
        start_game(state, clock)
        clock.advance(70.0)  # time expires (60s round)
        self.assertEqual(time_remaining(state), 0)
        self.assertTrue(is_game_over(state))
        state['score'] = 100
        state['best_score'] = 40
        end_round(state)
        self.assertTrue(state['game_over'])
        self.assertEqual(state['best_score'], 100)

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


class DifficultyTests(unittest.TestCase):

    def test_difficulty_starts_at_1(self):
        state = fresh_state()
        self.assertEqual(state['difficulty'], 1)

    def test_difficulty_for_streak_values(self):
        self.assertEqual(difficulty_for_streak(0), 1)
        self.assertEqual(difficulty_for_streak(1), 2)
        self.assertEqual(difficulty_for_streak(2), 3)
        self.assertEqual(difficulty_for_streak(3), 4)
        self.assertEqual(difficulty_for_streak(100), 4)  # capped

    def test_order_length_scales_with_difficulty(self):
        # difficulty 1 (streak 0): orders are 1-2 items
        state = fresh_state(seed=42)
        state['streak'] = 0
        counts = []
        for _ in range(60):
            new_order(state)
            counts.append(len(state['order']))
        self.assertTrue(all(1 <= c <= 2 for c in counts), counts)
        self.assertTrue(any(c == 2 for c in counts))

        # difficulty 4 (streak 5): orders are 3-4 items
        state = fresh_state(seed=42)
        state['streak'] = 5
        counts = []
        for _ in range(60):
            new_order(state)
            counts.append(len(state['order']))
        self.assertTrue(all(3 <= c <= 4 for c in counts), counts)
        self.assertTrue(any(c == 4 for c in counts))

    def test_start_game_resets_difficulty(self):
        clock = FakeClock(100.0)
        state = fresh_state(seed=7, now=clock)
        state['streak'] = 5
        state['difficulty'] = 4
        state['score'] = 999
        start_game(state, clock)
        self.assertEqual(state['difficulty'], 1)
        self.assertEqual(state['streak'], 0)
        self.assertEqual(state['score'], 0)

    def test_serve_raises_difficulty_with_streak(self):
        state = fresh_state(seed=1)
        state['order'] = ['Bun']
        state['tray'] = ['Bun']
        self.assertEqual(state['difficulty'], 1)
        serve(state)
        self.assertEqual(state['streak'], 1)
        self.assertEqual(state['difficulty'], 2)  # streak 1 -> level 2

    def test_wrong_serve_resets_difficulty(self):
        state = fresh_state(seed=1)
        state['streak'] = 5
        state['difficulty'] = 4
        state['order'] = ['Bun']
        state['tray'] = ['Patty']  # wrong
        serve(state)
        self.assertEqual(state['streak'], 0)
        self.assertEqual(state['difficulty'], 1)  # reset to level 1

    def test_game_over_when_forced(self):
        state = fresh_state()
        state['game_over'] = True
        self.assertTrue(is_game_over(state))

    def test_end_round_marks_game_over(self):
        state = fresh_state()
        end_round(state)
        self.assertTrue(state['game_over'])

    def test_order_never_exceeds_four_items(self):
        # Across all difficulty levels, orders stay within 1-4 items.
        state = fresh_state(seed=99)
        for streak in range(0, 10):
            state['streak'] = streak
            for _ in range(20):
                new_order(state)
                self.assertGreaterEqual(len(state['order']), 1)
                self.assertLessEqual(len(state['order']), 4)
                self.assertTrue(all(i in ITEMS for i in state['order']))


class VoiceCommandTests(unittest.TestCase):

    def test_normalize_transcript_lowercases_and_strips(self):
        self.assertEqual(normalize_transcript('  One, Two!  '), '1 2')
        self.assertEqual(normalize_transcript('STOP Listening.'), 'stop listening')

    def test_normalize_transcript_spoken_digits(self):
        self.assertEqual(normalize_transcript('one oh four'), '1 0 4')
        self.assertEqual(normalize_transcript('zero one two three four'), '0 1 2 3 4')
        self.assertEqual(normalize_transcript('four oh one'), '4 0 1')

    def test_normalize_transcript_empty(self):
        self.assertEqual(normalize_transcript(''), '')
        self.assertEqual(normalize_transcript('   '), '')

    def test_classify_add_item(self):
        self.assertEqual(classify_voice_command('one'), ('add', 1))
        self.assertEqual(classify_voice_command('2'), ('add', 2))
        self.assertEqual(classify_voice_command('three'), ('add', 3))
        self.assertEqual(classify_voice_command('4'), ('add', 4))
        self.assertEqual(classify_voice_command('add one'), ('add', 1))
        self.assertEqual(classify_voice_command('pack two'), ('add', 2))
        self.assertEqual(classify_voice_command('get three'), ('add', 3))
        self.assertEqual(classify_voice_command('need four'), ('add', 4))
        self.assertEqual(classify_voice_command('item 1'), ('add', 1))

    def test_classify_serve(self):
        self.assertEqual(classify_voice_command('serve'), ('serve',))
        self.assertEqual(classify_voice_command('enter'), ('serve',))
        self.assertEqual(classify_voice_command('done'), ('serve',))
        self.assertEqual(classify_voice_command('okay'), ('serve',))
        self.assertEqual(classify_voice_command('ok'), ('serve',))
        self.assertEqual(classify_voice_command('yes'), ('serve',))

    def test_classify_remove(self):
        self.assertEqual(classify_voice_command('remove'), ('remove',))
        self.assertEqual(classify_voice_command('backspace'), ('remove',))
        self.assertEqual(classify_voice_command('undo'), ('remove',))
        self.assertEqual(classify_voice_command('delete'), ('remove',))
        self.assertEqual(classify_voice_command('remove last'), ('remove',))
        self.assertEqual(classify_voice_command('clear last'), ('remove',))

    def test_classify_stop_listening(self):
        self.assertEqual(classify_voice_command('stop listening'), ('stop_listening',))
        self.assertEqual(classify_voice_command('stop voice'), ('stop_listening',))
        self.assertEqual(classify_voice_command('stop'), ('stop_listening',))
        self.assertEqual(classify_voice_command('quit listening'), ('stop_listening',))

    def test_classify_ambiguous_and_empty(self):
        self.assertIsNone(classify_voice_command(''))
        self.assertIsNone(classify_voice_command('   '))
        self.assertIsNone(classify_voice_command('blah blah xyzzy'))
        self.assertIsNone(classify_voice_command('five'))
        self.assertIsNone(classify_voice_command('order fifteen'))
        self.assertIsNone(classify_voice_command('please'))
        self.assertIsNone(classify_voice_command('add zero'))

    def test_classify_punctuation_and_case_insensitive(self):
        self.assertEqual(classify_voice_command('ONE!'), ('add', 1))
        self.assertEqual(classify_voice_command('Serve,'), ('serve',))
        self.assertEqual(classify_voice_command('Stop Listening.'), ('stop_listening',))
        self.assertEqual(classify_voice_command('Add   three'), ('add', 3))


if __name__ == '__main__':
    unittest.main()
