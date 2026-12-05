"""Regression: reject non-JSON numeric constants even in ignored fields."""
import contextlib
import io
import json
import os
import sys
import unittest
from unittest.mock import mock_open, patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import migration_handoff


def sample():
    return {
        'snapshot_ref': 'fictional-v1',
        'sources': [{'id': '1', 'source_url': '/old', 'decision': 'keep',
                     'decision_approval_ref': 'decision-1', 'destination': '/new',
                     'old_url_action': 'redirect', 'old_url_approval_ref': 'action-1',
                     'old_url_target': '/new'}],
        'checks': {name: {'status': 'pass', 'evidence_ref': 'ref'}
                   for name in migration_handoff.CHECKS},
    }


def invoke(text):
    stdout, stderr = io.StringIO(), io.StringIO()
    with patch('sys.argv', ['migration_handoff.py', 'input.json']), \
         patch('builtins.open', mock_open(read_data=text)), \
         contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = migration_handoff.main()
    return code, stdout.getvalue(), stderr.getvalue()


class StrictJsonTests(unittest.TestCase):
    def test_valid_document_is_ready(self):
        code, out, _ = invoke(json.dumps(sample()))
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)['ready_for_review'])

    def test_nonstandard_constants_rejected(self):
        original = json.dumps(sample())
        for token in ('NaN', 'Infinity', '-Infinity'):
            with self.subTest(token=token):
                text = original[:-1] + ', "ignored": ' + token + '}'
                code, out, err = invoke(text)
                self.assertEqual(code, 2, f'{token}: output={out!r}, stderr={err!r}')
                self.assertIn('Input error:', err)

if __name__ == '__main__':
    unittest.main(verbosity=2)
