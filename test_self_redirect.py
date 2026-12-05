"""Regression tests for obvious identical-string self redirects."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import migration_handoff as m
from test_migration_handoff import ready_example


class SelfRedirectTests(unittest.TestCase):
    def setUp(self):
        self.data = ready_example()

    def test_identical_target_blocks_review(self):
        self.data['sources'][0]['old_url_target'] = '/visit'
        result = m.evaluate(self.data)
        self.assertTrue(result['valid'])
        self.assertFalse(result['ready_for_review'])
        self.assertIn('source[1]: redirect target matches source URL', result['blockers'])

    def test_whitespace_trimmed_before_comparison(self):
        self.data['sources'][0].update(source_url=' /visit ', old_url_target='  /visit\t')
        self.assertIn('source[1]: redirect target matches source URL', m.evaluate(self.data)['blockers'])

    def test_different_target_does_not_block(self):
        self.data['sources'][0]['old_url_target'] = '/visit?view=full'
        self.assertTrue(m.evaluate(self.data)['ready_for_review'])

    def test_nonredirect_with_identical_target_does_not_add_loop_blocker(self):
        self.data['sources'][0].update(old_url_action='retain', old_url_target='/visit')
        self.assertTrue(m.evaluate(self.data)['ready_for_review'])

    def test_missing_or_nonstring_urls_do_not_crash_or_claim_loop(self):
        for source, target in [('/visit', ''), ('/visit', None), (None, '/visit')]:
            with self.subTest(source=source, target=target):
                d = copy.deepcopy(self.data)
                d['sources'][0].update(source_url=source, old_url_target=target)
                result = m.evaluate(d)
                self.assertFalse(result['ready_for_review'])
                self.assertNotIn('source[1]: redirect target matches source URL', result['blockers'])

    def test_different_case_is_not_normalized(self):
        self.data['sources'][0]['old_url_target'] = '/Visit'
        self.assertTrue(m.evaluate(self.data)['ready_for_review'])


if __name__ == '__main__':
    unittest.main()
