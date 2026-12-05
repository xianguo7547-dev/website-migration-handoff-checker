import copy
import io
import json
import sys
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch, mock_open
import migration_handoff as m


def ready_example():
    return {
        'snapshot_ref': 'fictional snapshot A',
        'sources': [
            {'id': 'M-01', 'source_url': '/visit', 'decision': 'combine', 'destination': '/appointments', 'decision_approval_ref': 'D-01', 'old_url_action': 'redirect', 'old_url_target': '/appointments', 'old_url_approval_ref': 'D-03'},
            {'id': 'M-02', 'source_url': '/hours', 'decision': 'combine', 'destination': '/appointments', 'decision_approval_ref': 'D-01', 'old_url_action': 'redirect', 'old_url_target': '/appointments', 'old_url_approval_ref': 'D-03'},
            {'id': 'M-03', 'source_url': '/old-faq', 'decision': 'retire', 'decision_approval_ref': 'D-02', 'old_url_action': 'gone', 'old_url_approval_ref': 'D-04'},
        ],
        'checks': {name: {'status': 'pass', 'evidence_ref': 'fictional reference ' + name} for name in m.CHECKS},
    }


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.data = ready_example()

    def test_ready_is_only_review_and_counts_sources_not_destinations(self):
        out = m.evaluate(self.data)
        self.assertTrue(out['valid'])
        self.assertTrue(out['ready_for_review'])
        self.assertEqual(out['source_count'], 3)
        self.assertIn('not independently verified', out['scope_note'])

    def test_existing_fictional_sample_remains_blocked(self):
        self.data['sources'][2].update(decision='pending', old_url_action='pending')
        self.data['checks']['destination_staging']['status'] = 'fail'
        self.data['checks']['destination_live']['status'] = 'not_checked'
        out = m.evaluate(self.data)
        self.assertTrue(out['valid'])
        self.assertFalse(out['ready_for_review'])
        self.assertTrue(any('disposition pending' in x for x in out['blockers']))
        self.assertTrue(any('old URL handling pending' in x for x in out['blockers']))
        self.assertIn('destination_staging: fail', out['blockers'])
        self.assertIn('destination_live: not_checked', out['blockers'])

    def test_missing_or_duplicate_inventory_fields_invalid(self):
        for field, value in [('id', 'M-01'), ('source_url', '/visit'), ('id', '  ')]:
            with self.subTest(field=field, value=value):
                d = copy.deepcopy(self.data)
                d['sources'][1][field] = value
                self.assertFalse(m.evaluate(d)['valid'])

    def test_missing_source_list_and_bad_root_invalid(self):
        self.assertFalse(m.evaluate([])['valid'])
        self.data['sources'] = []
        self.assertFalse(m.evaluate(self.data)['valid'])

    def test_approval_and_redirect_target_required(self):
        self.data['sources'][0]['decision_approval_ref'] = ' '
        self.data['sources'][0]['old_url_approval_ref'] = ''
        self.data['sources'][0]['old_url_target'] = ''
        out = m.evaluate(self.data)
        self.assertTrue(out['valid'])
        self.assertEqual(len(out['blockers']), 3)
        self.assertFalse(out['ready_for_review'])

    def test_pass_needs_evidence_for_each_environment(self):
        for name in m.CHECKS:
            d = copy.deepcopy(self.data)
            d['checks'][name]['evidence_ref'] = ''
            self.assertIn(name + ': pass requires evidence reference', m.evaluate(d)['blockers'])

    def test_exclusion_needs_reason_and_approval(self):
        self.data['checks']['old_url_live'] = {'status': 'excluded', 'reason': 'not in scope'}
        self.assertFalse(m.evaluate(self.data)['ready_for_review'])
        self.data['checks']['old_url_live']['approval_ref'] = 'fictional approval'
        self.assertTrue(m.evaluate(self.data)['ready_for_review'])

    def test_staging_pass_does_not_imply_live_pass(self):
        self.data['checks']['destination_live'] = {'status': 'not_checked'}
        self.assertFalse(m.evaluate(self.data)['ready_for_review'])
        self.assertIn('destination_live: not_checked', m.evaluate(self.data)['blockers'])

    def test_unknown_status_decision_and_action_are_invalid(self):
        self.data['sources'][0]['decision'] = 'merge'
        self.data['sources'][1]['old_url_action'] = 'delete'
        self.data['checks']['inventory']['status'] = 'maybe'
        out = m.evaluate(self.data)
        self.assertFalse(out['valid'])
        self.assertEqual(len(out['errors']), 3)

    def test_missing_destination_and_check(self):
        self.data['sources'][0]['destination'] = None
        del self.data['checks']['internal_links']
        out = m.evaluate(self.data)
        self.assertFalse(out['valid'])
        self.assertTrue(any('destination missing' in x for x in out['blockers']))

    def test_main_usage_and_bad_input(self):
        with patch.object(sys, 'argv', ['migration_handoff.py']), redirect_stderr(io.StringIO()):
            self.assertEqual(m.main(), 2)
        with patch.object(sys, 'argv', ['migration_handoff.py', 'bad.json']), patch('builtins.open', mock_open(read_data='{')), redirect_stderr(io.StringIO()):
            self.assertEqual(m.main(), 2)

    def test_main_exit_codes_and_json(self):
        for ready, expected in [(True, 0), (False, 1)]:
            d = copy.deepcopy(self.data)
            if not ready:
                d['checks']['destination_live']['status'] = 'not_checked'
            output = io.StringIO()
            with patch.object(sys, 'argv', ['migration_handoff.py', 'fiction.json']), patch('builtins.open', mock_open(read_data=json.dumps(d))), redirect_stdout(output):
                self.assertEqual(m.main(), expected)
            self.assertEqual(json.loads(output.getvalue())['ready_for_review'], ready)


if __name__ == '__main__':
    unittest.main()
