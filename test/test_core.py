"""Unit tests for the ScreenSaathi command logic (client/core.py)."""

import sys
import os

# Make client/ importable so `from core import ...` works under unittest.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), os.pardir, "client"))

import unittest
from core import fresh, run, HELP, describe, normalize_command, STOP_LISTENING


class CoreTests(unittest.TestCase):

    def test_change_needs_confirmation(self):
        state = fresh()
        result = run(state, 'Mark 104 packed.')
        self.assertFalse(result['state']['orders'][0]['packed'])
        confirmed = run(result['state'], 'confirm')
        self.assertTrue(confirmed['state']['orders'][0]['packed'])

    def test_cancel_and_stale_previews_never_apply(self):
        state = run(fresh(), 'restock 5 rice')['state']
        self.assertEqual(run(state, 'cancel')['state']['drafts'], [])
        # A different command drops the pending draft; confirm then adds nothing.
        cleaned = run(state, 'read orders')['state']
        self.assertEqual(run(cleaned, 'confirm')['state']['drafts'], [])

    def test_names_and_amounts_private_by_default(self):
        self.assertNotRegex(run(fresh(), 'read orders')['say'], r'Customer|rupees')
        self.assertRegex(run(fresh(), 'check payment 105', True)['say'], r'780 rupees')

    def test_bad_input_gives_errors(self):
        self.assertRegex(run(fresh(), 'check payment 999')['say'], r'not found')
        self.assertRegex(run(fresh(), 'restock 0 rice')['say'], r'1 to 999')
        self.assertRegex(run(fresh(), 'buy everything')['say'], r'did not understand')

    def test_orders_are_104_to_107(self):
        self.assertEqual([o['id'] for o in fresh()['orders']], [104, 105, 106, 107])

    def test_check_order_works_as_well_as_check_payment(self):
        self.assertRegex(run(fresh(), 'check order 104')['say'], r'Order 104: paid, not packed')
        self.assertRegex(run(fresh(), 'check order 104', True)['say'], r'Demo Customer A')
        self.assertRegex(run(fresh(), 'check payment 105')['say'], r'Order 105: not paid')

    def test_mark_sets_preview_for_correct_order(self):
        result = run(fresh(), 'mark 104 packed')
        self.assertFalse(result['state']['orders'][0]['packed'])
        self.assertIsNotNone(result['state']['pending'])
        self.assertEqual(result['state']['pending']['id'], 104)
        self.assertRegex(result['say'], r'Preview')

        result_b = run(fresh(), 'mark 105 packed')
        self.assertEqual(result_b['state']['pending']['id'], 105)

    def test_mark_does_not_apply_until_confirm(self):
        result = run(fresh(), 'mark 104 packed')
        self.assertFalse(result['state']['orders'][0]['packed'])
        confirmed = run(result['state'], 'confirm')
        self.assertTrue(confirmed['state']['orders'][0]['packed'])

    def test_confirm_adds_restock_draft_not_hard_coded(self):
        result = run(fresh(), 'restock 5 rice')
        self.assertIsNotNone(result['state']['pending'])
        self.assertEqual(result['state']['pending']['item'], 'rice')
        confirmed = run(result['state'], 'confirm')
        self.assertEqual(len(confirmed['state']['drafts']), 1)
        self.assertEqual(confirmed['state']['drafts'][0]['item'], 'rice')
        self.assertEqual(confirmed['state']['drafts'][0]['qty'], 5)

    def test_new_command_cancels_pending_change(self):
        pending_state = run(fresh(), 'mark 104 packed')['state']
        self.assertIsNotNone(pending_state['pending'])
        cleaned = run(pending_state, 'read orders')['state']
        self.assertIsNone(cleaned['pending'])

    def test_unpaid_orders_lists_only_unpaid(self):
        say = run(fresh(), 'unpaid orders')['say']
        self.assertIn('105', say)
        self.assertIn('107', say)
        self.assertNotIn('104', say)
        self.assertNotIn('106', say)

    def test_help_is_non_empty(self):
        self.assertIsInstance(HELP, str)
        self.assertGreater(len(HELP), 0)


class NormalizeTests(unittest.TestCase):

    def test_natural_phrases_map_to_canonical_commands(self):
        self.assertEqual(normalize_command('show unpaid orders'), 'unpaid orders')
        self.assertEqual(normalize_command('is order 105 paid'), 'check order 105')
        self.assertEqual(normalize_command('pack order 104'), 'mark 104 packed')
        self.assertEqual(normalize_command('one oh four'), '104')
        self.assertEqual(normalize_command('one zero five'), '105')
        self.assertEqual(normalize_command('help'), 'help')
        self.assertEqual(normalize_command('repeat'), 'repeat')
        self.assertEqual(normalize_command('stop listening'), STOP_LISTENING)
        self.assertEqual(normalize_command('confirm'), 'confirm')
        self.assertEqual(normalize_command('cancel'), 'cancel')

    def test_unclear_input_returns_none(self):
        self.assertIsNone(normalize_command('blah blah xyzzy'))
        self.assertIsNone(normalize_command(''))

    def test_run_rejects_unclear_input(self):
        self.assertRegex(run(fresh(), 'blah blah xyzzy')['say'], r'did not understand')

    def test_normalized_commands_execute(self):
        state = run(fresh(), 'pack order 104')['state']
        self.assertIsNotNone(state['pending'])
        self.assertEqual(state['pending']['id'], 104)
        confirmed = run(state, 'confirm')['state']
        self.assertTrue(confirmed['orders'][0]['packed'])

    def test_stop_listening_sentinel(self):
        st = fresh()
        result = run(st, 'stop listening')
        self.assertEqual(result['say'], STOP_LISTENING)
        self.assertIs(result['state'], st)


if __name__ == '__main__':
    unittest.main()
