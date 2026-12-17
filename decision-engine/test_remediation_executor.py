import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))

from remediation_executor import execute_remediation


class TestRemediationExecutor(unittest.TestCase):

    def test_rejects_without_approval(self):
        self.assertEqual(
            execute_remediation("restart_nginx"),
            1
        )

    def test_rejects_without_approver(self):
        self.assertEqual(
            execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by=""
            ),
            1
        )

    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    def test_blocks_healthy_diagnostic(self, run_playbook, write_audit):
        run_playbook.return_value.returncode = 0

        with patch(
            "remediation_executor.load_diagnostic",
            return_value={
                "host": "lab-node01",
                "service": "active",
                "enabled": "enabled",
                "port_80_listening": True,
                "http_status": 200
            }
        ):
            result = execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by="test-user"
            )

        self.assertEqual(result, 1)
        self.assertEqual(run_playbook.call_count, 1)

    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    def test_audit_failure_blocks_execution(self, run_playbook, write_audit):
        write_audit.side_effect = OSError("Audit unavailable")

        result = execute_remediation(
            "restart_nginx",
            approved=True,
            approved_by="test-user"
        )

        self.assertEqual(result, 1)
        run_playbook.assert_not_called()


    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    @patch("remediation_executor.CircuitBreaker")
    def test_blocks_when_circuit_breaker_is_open(
        self, breaker_class, run_playbook, write_audit
    ):
        breaker = breaker_class.return_value
        breaker.allow_request.return_value = False
        breaker.get_state.return_value = {"state": "OPEN"}
        run_playbook.return_value.returncode = 0

        diagnostic = {
            "host": "lab-node01",
            "service": "inactive",
            "enabled": "enabled",
            "port_80_listening": False,
            "http_status": 0
        }

        with patch(
            "remediation_executor.load_diagnostic",
            return_value=diagnostic
        ):
            result = execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by="test-user"
            )

        self.assertEqual(result, 1)
        self.assertEqual(run_playbook.call_count, 1)
        breaker.record_failure.assert_not_called()

    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    @patch("remediation_executor.CircuitBreaker")
    def test_records_failure_when_remediation_fails(
        self, breaker_class, run_playbook, write_audit
    ):
        breaker = breaker_class.return_value
        breaker.allow_request.return_value = True
        breaker.get_state.return_value = {"state": "CLOSED"}

        run_playbook.side_effect = [
            type("Result", (), {"returncode": 0})(),
            type("Result", (), {"returncode": 1})()
        ]

        diagnostic = {
            "host": "lab-node01",
            "service": "inactive",
            "enabled": "enabled",
            "port_80_listening": False,
            "http_status": 0
        }

        with patch(
            "remediation_executor.load_diagnostic",
            return_value=diagnostic
        ):
            result = execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by="test-user"
            )

        self.assertEqual(result, 1)
        breaker.record_failure.assert_called_once()


    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    @patch("remediation_executor.CircuitBreaker")
    def test_records_failure_when_post_remediation_validation_fails(
        self, breaker_class, run_playbook, write_audit
    ):
        breaker = breaker_class.return_value
        breaker.allow_request.return_value = True
        breaker.get_state.return_value = {"state": "CLOSED"}

        run_playbook.side_effect = [
            type("Result", (), {"returncode": 0})(),
            type("Result", (), {"returncode": 0})(),
            type("Result", (), {"returncode": 0})()
        ]

        incident = {
            "host": "lab-node01",
            "service": "inactive",
            "enabled": "enabled",
            "port_80_listening": False,
            "http_status": 0
        }

        with patch(
            "remediation_executor.load_diagnostic",
            side_effect=[incident, incident]
        ):
            result = execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by="test-user"
            )

        self.assertEqual(result, 1)
        self.assertEqual(run_playbook.call_count, 3)
        breaker.record_failure.assert_called_once()
        breaker.record_success.assert_not_called()


    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    @patch("remediation_executor.CircuitBreaker")
    def test_records_success_after_healthy_post_validation(
        self, breaker_class, run_playbook, write_audit
    ):
        breaker = breaker_class.return_value
        breaker.allow_request.return_value = True
        breaker.get_state.return_value = {"state": "CLOSED"}

        run_playbook.return_value.returncode = 0

        incident = {
            "host": "lab-node01",
            "service": "inactive",
            "enabled": "enabled",
            "port_80_listening": False,
            "http_status": 0
        }

        healthy = {
            "host": "lab-node01",
            "service": "active",
            "enabled": "enabled",
            "port_80_listening": True,
            "http_status": 200
        }

        with patch(
            "remediation_executor.load_diagnostic",
            side_effect=[incident, healthy]
        ):
            result = execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by="test-user"
            )

        self.assertEqual(result, 0)
        self.assertEqual(run_playbook.call_count, 3)
        breaker.record_success.assert_called_once()
        breaker.record_failure.assert_not_called()


    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    @patch("remediation_executor.CircuitBreaker")
    def test_audit_events_share_valid_execution_id(
        self, breaker_class, run_playbook, write_audit
    ):
        import uuid

        breaker = breaker_class.return_value
        breaker.allow_request.return_value = True
        breaker.get_state.return_value = {"state": "CLOSED"}
        run_playbook.return_value.returncode = 0

        incident = {
            "host": "lab-node01",
            "service": "inactive",
            "enabled": "enabled",
            "port_80_listening": False,
            "http_status": 0
        }
        healthy = {
            "host": "lab-node01",
            "service": "active",
            "enabled": "enabled",
            "port_80_listening": True,
            "http_status": 200
        }

        with patch(
            "remediation_executor.load_diagnostic",
            side_effect=[incident, healthy]
        ):
            result = execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by="test-user"
            )

        self.assertEqual(result, 0)
        self.assertEqual(write_audit.call_count, 2)

        requested = write_audit.call_args_list[0].args[0]
        finished = write_audit.call_args_list[1].args[0]

        self.assertEqual(requested["event"], "remediation_requested")
        self.assertEqual(finished["event"], "remediation_finished")
        self.assertEqual(requested["execution_id"], finished["execution_id"])
        self.assertEqual(
            str(uuid.UUID(requested["execution_id"])),
            requested["execution_id"]
        )


    @patch("remediation_executor.acquire_execution_lock", return_value=None)
    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    def test_blocks_when_execution_lock_is_unavailable(
        self, run_playbook, write_audit, acquire_lock
    ):
        result = execute_remediation(
            "restart_nginx",
            approved=True,
            approved_by="test-user"
        )

        self.assertEqual(result, 1)
        acquire_lock.assert_called_once()
        write_audit.assert_not_called()
        run_playbook.assert_not_called()

    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    @patch("remediation_executor.CircuitBreaker")
    def test_dry_run_validates_without_executing_remediation(
        self, breaker_class, run_playbook, write_audit
    ):
        breaker = breaker_class.return_value
        breaker.get_state.return_value = {"state": "CLOSED"}
        breaker.check_request.return_value = True
        run_playbook.return_value.returncode = 0

        incident = {
            "host": "lab-node01",
            "service": "inactive",
            "enabled": "enabled",
            "port_80_listening": False,
            "http_status": 0
        }

        with patch(
            "remediation_executor.load_diagnostic",
            return_value=incident
        ):
            result = execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by="portfolio-demo",
                dry_run=True
            )

        self.assertEqual(result, 0)
        self.assertEqual(run_playbook.call_count, 1)
        self.assertIn(
            "diagnose_nginx.yml",
            str(run_playbook.call_args.args[0])
        )
        breaker.check_request.assert_called_once()
        breaker.allow_request.assert_not_called()
        breaker.record_success.assert_not_called()
        breaker.record_failure.assert_not_called()

        self.assertEqual(write_audit.call_count, 2)
        requested = write_audit.call_args_list[0].args[0]
        finished = write_audit.call_args_list[1].args[0]

        self.assertEqual(requested["execution_id"], finished["execution_id"])
        self.assertTrue(finished["dry_run"])
        self.assertEqual(finished["result"], "dry_run")
        self.assertEqual(finished["planned_action"], "restart_nginx")

    @patch("remediation_executor.write_remediation_audit")
    @patch("remediation_executor.run_playbook")
    @patch("remediation_executor.CircuitBreaker")
    def test_dry_run_is_blocked_by_circuit_breaker(
        self, breaker_class, run_playbook, write_audit
    ):
        breaker = breaker_class.return_value
        breaker.get_state.return_value = {"state": "OPEN"}
        breaker.check_request.return_value = False
        run_playbook.return_value.returncode = 0

        incident = {
            "host": "lab-node01",
            "service": "inactive",
            "enabled": "enabled",
            "port_80_listening": False,
            "http_status": 0
        }

        with patch(
            "remediation_executor.load_diagnostic",
            return_value=incident
        ):
            result = execute_remediation(
                "restart_nginx",
                approved=True,
                approved_by="portfolio-demo",
                dry_run=True
            )

        self.assertEqual(result, 1)
        self.assertEqual(run_playbook.call_count, 1)
        breaker.check_request.assert_called_once()
        breaker.allow_request.assert_not_called()
        breaker.record_success.assert_not_called()
        breaker.record_failure.assert_not_called()

        finished = write_audit.call_args_list[-1].args[0]
        self.assertEqual(finished["result"], "blocked")
        self.assertTrue(finished["dry_run"])
        self.assertEqual(finished["circuit_breaker"], {"state": "OPEN"})
        self.assertEqual(finished["circuit_breaker_check"], "blocked")


if __name__ == "__main__":
    unittest.main(verbosity=2)
