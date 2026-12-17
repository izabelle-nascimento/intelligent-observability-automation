import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from circuit_breaker import CircuitBreaker


class TestCircuitBreaker(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.state_file = Path(self.temp_dir.name) / "circuit.json"
        self.breaker = CircuitBreaker(
            state_file=self.state_file,
            failure_threshold=3,
            recovery_timeout=60,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_initial_state_is_closed(self):
        self.assertEqual(self.breaker.get_state()["state"], "CLOSED")
        self.assertTrue(self.breaker.allow_request())

    def test_check_request_allows_closed_state_without_mutation(self):
        before = self.breaker.get_state()

        self.assertTrue(self.breaker.check_request())
        self.assertEqual(self.breaker.get_state(), before)

    def test_check_request_blocks_open_state_before_timeout(self):
        for _ in range(3):
            self.breaker.record_failure()

        before = self.breaker.get_state()

        with patch("circuit_breaker.time.time", return_value=before["opened_at"] + 30):
            self.assertFalse(self.breaker.check_request())

        self.assertEqual(self.breaker.get_state(), before)

    def test_check_request_allows_expired_open_state_without_mutation(self):
        for _ in range(3):
            self.breaker.record_failure()

        before = self.breaker.get_state()

        with patch("circuit_breaker.time.time", return_value=before["opened_at"] + 61):
            self.assertTrue(self.breaker.check_request())

        self.assertEqual(self.breaker.get_state(), before)

    def test_check_request_blocks_half_open_without_mutation(self):
        for _ in range(3):
            self.breaker.record_failure()

        opened_at = self.breaker.get_state()["opened_at"]

        with patch("circuit_breaker.time.time", return_value=opened_at + 61):
            self.assertTrue(self.breaker.allow_request())

        before = self.breaker.get_state()
        self.assertFalse(self.breaker.check_request())
        self.assertEqual(self.breaker.get_state(), before)

    def test_opens_after_three_failures(self):
        for _ in range(3):
            self.breaker.record_failure()

        self.assertEqual(self.breaker.get_state()["state"], "OPEN")
        self.assertFalse(self.breaker.allow_request())

    def test_success_resets_failure_counter(self):
        self.breaker.record_failure()
        self.breaker.record_failure()
        self.breaker.record_success()

        state = self.breaker.get_state()
        self.assertEqual(state["state"], "CLOSED")
        self.assertEqual(state["consecutive_failures"], 0)

    def test_recovery_attempt_after_timeout(self):
        for _ in range(3):
            self.breaker.record_failure()

        with patch("circuit_breaker.time.time", return_value=self.breaker.get_state()["opened_at"] + 61):
            self.assertTrue(self.breaker.allow_request())

        self.assertEqual(self.breaker.get_state()["state"], "HALF_OPEN")

    def test_only_one_recovery_attempt(self):
        for _ in range(3):
            self.breaker.record_failure()

        opened_at = self.breaker.get_state()["opened_at"]

        with patch("circuit_breaker.time.time", return_value=opened_at + 61):
            self.assertTrue(self.breaker.allow_request())
            self.assertFalse(self.breaker.allow_request())

    def test_successful_recovery_closes_circuit(self):
        for _ in range(3):
            self.breaker.record_failure()

        opened_at = self.breaker.get_state()["opened_at"]

        with patch("circuit_breaker.time.time", return_value=opened_at + 61):
            self.assertTrue(self.breaker.allow_request())

        self.breaker.record_success()
        self.assertEqual(self.breaker.get_state()["state"], "CLOSED")

    def test_failed_recovery_reopens_circuit(self):
        for _ in range(3):
            self.breaker.record_failure()

        opened_at = self.breaker.get_state()["opened_at"]

        with patch("circuit_breaker.time.time", return_value=opened_at + 61):
            self.assertTrue(self.breaker.allow_request())

        self.breaker.record_failure()
        self.assertEqual(self.breaker.get_state()["state"], "OPEN")

    def test_state_persists_between_instances(self):
        for _ in range(3):
            self.breaker.record_failure()

        another_instance = CircuitBreaker(
            state_file=self.state_file,
            failure_threshold=3,
            recovery_timeout=60,
        )

        self.assertEqual(another_instance.get_state()["state"], "OPEN")


    def test_rejects_invalid_persisted_state(self):
        self.state_file.write_text('{"state": "BROKEN"}', encoding="utf-8")
        with self.assertRaises(ValueError):
            self.breaker.get_state()

    def test_rejects_invalid_failure_threshold(self):
        with self.assertRaises(ValueError):
            CircuitBreaker(state_file=self.state_file, failure_threshold=0)

    def test_rejects_invalid_recovery_timeout(self):
        with self.assertRaises(ValueError):
            CircuitBreaker(state_file=self.state_file, recovery_timeout=0)

    def test_abandoned_half_open_attempt_reopens_circuit(self):
        for _ in range(3):
            self.breaker.record_failure()

        opened_at = self.breaker.get_state()["opened_at"]

        with patch("circuit_breaker.time.time", return_value=opened_at + 61):
            self.assertTrue(self.breaker.allow_request())

        started_at = self.breaker.get_state()["half_open_started_at"]

        with patch("circuit_breaker.time.time", return_value=started_at + 61):
            self.assertFalse(self.breaker.allow_request())

        self.assertEqual(self.breaker.get_state()["state"], "OPEN")


if __name__ == "__main__":
    unittest.main()
