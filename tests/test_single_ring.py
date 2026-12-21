import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import app as secret_santa
import assign


def ring_lengths(assignments):
    """Return the length of every cycle in an assignment mapping."""
    remaining = set(assignments)
    lengths = []
    while remaining:
        start = remaining.pop()
        length, current = 1, assignments[start]['giftee_email']
        while current != start:
            remaining.discard(current)
            length += 1
            current = assignments[current]['giftee_email']
        lengths.append(length)
    return sorted(lengths)


class SingleRingTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.original_paths = (
            secret_santa.PARTICIPANTS_FILE,
            secret_santa.ASSIGNMENTS_FILE,
            secret_santa.CONFIG_FILE,
        )
        secret_santa.PARTICIPANTS_FILE = os.path.join(self.temp_dir.name, 'participants.json')
        secret_santa.ASSIGNMENTS_FILE = os.path.join(self.temp_dir.name, 'assignments.json')
        secret_santa.CONFIG_FILE = os.path.join(self.temp_dir.name, 'config.json')
        self.emails = [f'p{index}@example.com' for index in range(6)]
        secret_santa.save_participants([
            {'name': f'P{index}', 'email': email} for index, email in enumerate(self.emails)
        ])
        self.set_exclusions([])
        secret_santa.app.config['TESTING'] = True
        self.client = secret_santa.app.test_client()

    def tearDown(self):
        (
            secret_santa.PARTICIPANTS_FILE,
            secret_santa.ASSIGNMENTS_FILE,
            secret_santa.CONFIG_FILE,
        ) = self.original_paths
        self.temp_dir.cleanup()

    def set_exclusions(self, pairs):
        secret_santa.save_config({'admin_password': 'test-password', 'assignment_exclusions': pairs})

    def login(self):
        with self.client.session_transaction() as session:
            session['admin_authenticated'] = True


class GenerateSingleRingTests(SingleRingTestCase):
    def test_single_ring_links_everyone_in_one_cycle(self):
        for _ in range(20):
            success, assignments = secret_santa.generate_assignments(single_ring=True)
            self.assertTrue(success, assignments)
            self.assertEqual(ring_lengths(assignments), [6])

    def test_default_can_produce_several_rings(self):
        # Without shuffling, the matching pairs neighbours up into short cycles.
        with patch('app.random.shuffle', lambda values: None):
            success, assignments = secret_santa.generate_assignments()
        self.assertTrue(success, assignments)
        self.assertGreater(len(ring_lengths(assignments)), 1)

    def test_single_ring_respects_exclusions(self):
        exclusions = [
            ['p0@example.com', 'p1@example.com'],
            ['p1@example.com', 'p2@example.com'],
            ['p2@example.com', 'p0@example.com'],
            ['p3@example.com', 'p4@example.com'],
        ]
        self.set_exclusions(exclusions)
        for _ in range(20):
            success, assignments = secret_santa.generate_assignments(single_ring=True)
            self.assertTrue(success, assignments)
            self.assertEqual(ring_lengths(assignments), [6])
            for giver, giftee in exclusions:
                self.assertNotEqual(assignments[giver]['giftee_email'], giftee)

    def test_single_ring_impossible_reports_it(self):
        # p0 and p1 may only gift each other, so the only valid draw is a
        # 2-cycle plus the rest: a derangement exists, a single ring does not.
        others = self.emails[2:]
        self.set_exclusions(
            [['p0@example.com', email] for email in others] +
            [['p1@example.com', email] for email in others]
        )
        success, _ = secret_santa.generate_assignments()
        self.assertTrue(success)

        success, message = secret_santa.generate_assignments(single_ring=True)
        self.assertFalse(success)
        self.assertIn('No single ring is possible', message)

    def test_step_limit_reports_timeout(self):
        candidates = {0: [1], 1: [2], 2: [1]}  # no way back to 0
        with patch('app.random.randrange', lambda n: 0):
            self.assertEqual(secret_santa.find_single_ring(candidates, 3), (None, True))
            self.assertEqual(secret_santa.find_single_ring(candidates, 3, step_limit=1), (None, False))

    def test_two_participants_form_a_ring(self):
        secret_santa.save_participants([
            {'name': 'A', 'email': 'a@example.com'},
            {'name': 'B', 'email': 'b@example.com'},
        ])
        success, assignments = secret_santa.generate_assignments(single_ring=True)
        self.assertTrue(success, assignments)
        self.assertEqual(ring_lengths(assignments), [2])


class GenerateSingleRingWebTests(SingleRingTestCase):
    def test_web_single_ring(self):
        self.login()
        response = self.client.post('/generate-assignments', json={'single_ring': True})
        self.assertEqual(response.status_code, 200, response.json)
        self.assertEqual(ring_lengths(secret_santa.load_assignments()), [6])

    def test_web_without_body_still_works(self):
        self.login()
        response = self.client.post('/generate-assignments')
        self.assertEqual(response.status_code, 200, response.json)

    def test_web_rejects_non_object_body(self):
        self.login()
        response = self.client.post('/generate-assignments', json=['single_ring'])
        self.assertEqual(response.status_code, 400)

    def test_web_requires_admin(self):
        response = self.client.post('/generate-assignments', json={'single_ring': True})
        self.assertEqual(response.status_code, 401)


class SingleRingCliTests(SingleRingTestCase):
    def test_cli_single_ring(self):
        output = io.StringIO()
        argv = ['assign.py', '-p', 'test-password', '--skip-email', '--single-ring']
        with patch('sys.argv', argv), redirect_stdout(output), secret_santa.app.app_context():
            assign.main()
        self.assertEqual(ring_lengths(secret_santa.load_assignments()), [6])


if __name__ == '__main__':
    unittest.main()
