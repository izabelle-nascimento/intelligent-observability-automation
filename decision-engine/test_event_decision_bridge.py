import unittest

from event_decision_bridge import process_monitoring_event


class TestEventDecisionBridge(unittest.TestCase):

    def setUp(self):
        self.event = {
            "event_id": "zbx-bridge-001",
            "source": "zabbix",
            "host": "lab-node01",
            "severity": 4,
            "status": "PROBLEM",
            "service": "nginx",
            "timestamp": "2026-12-18T10:00:00-03:00",
            "description": "Nginx service is unavailable."
        }

        self.healthy_diagnostic = {
            "service": "active",
            "port_80_listening": True,
            "http_status": 200
        }

        self.failed_diagnostic = {
            "service": "inactive",
            "port_80_listening": False,
            "http_status": 0
        }

    def test_problem_event_without_diagnostic_requires_review(self):
        result = process_monitoring_event(self.event)

        self.assertEqual(result["status"], "diagnostic_required")
        self.assertEqual(result["decision"], "human_review_required")
        self.assertTrue(result["requires_approval"])

    def test_problem_event_with_healthy_diagnostic(self):
        result = process_monitoring_event(
            self.event,
            self.healthy_diagnostic
        )

        self.assertEqual(result["status"], "event_evaluated")
        self.assertEqual(
            result["decision_result"]["status"],
            "healthy"
        )
        self.assertFalse(result["execution_authorized"])

    def test_problem_event_with_failed_diagnostic(self):
        result = process_monitoring_event(
            self.event,
            self.failed_diagnostic
        )

        self.assertEqual(result["status"], "event_evaluated")
        self.assertEqual(
            result["decision_result"]["status"],
            "incident_detected"
        )
        self.assertTrue(
            result["decision_result"]["requires_approval"]
        )
        self.assertFalse(result["execution_authorized"])

    def test_ok_event_does_not_assume_service_is_healthy(self):
        self.event["status"] = "OK"

        result = process_monitoring_event(self.event)

        self.assertEqual(
            result["status"],
            "monitoring_resolution_reported"
        )
        self.assertEqual(
            result["decision"],
            "diagnostic_required"
        )
        self.assertNotEqual(result["status"], "healthy")

    def test_ok_event_does_not_evaluate_supplied_diagnostic(self):
        self.event["status"] = "OK"

        result = process_monitoring_event(
            self.event,
            self.failed_diagnostic
        )

        self.assertEqual(
            result["status"],
            "monitoring_resolution_reported"
        )
        self.assertEqual(
            result["decision"],
            "diagnostic_required"
        )
        self.assertNotIn("decision_result", result)
        self.assertIn(
            "Service health has not been independently verified.",
            result["reason"]
        )

    def test_invalid_event_is_rejected(self):
        self.event["host"] = "unauthorized-host"

        result = process_monitoring_event(self.event)

        self.assertEqual(result["status"], "event_invalid")
        self.assertEqual(
            result["decision"],
            "human_review_required"
        )
        self.assertTrue(result["requires_approval"])

    def test_invalid_diagnostic_requires_human_review(self):
        result = process_monitoring_event(
            self.event,
            {"service": "unknown"}
        )

        self.assertEqual(result["status"], "diagnostic_invalid")
        self.assertEqual(
            result["decision"],
            "human_review_required"
        )
        self.assertTrue(result["requires_approval"])
        self.assertEqual(
            result["recommended_action"],
            "review_diagnostic_data"
        )
        self.assertEqual(
            result["decision_result"]["status"],
            "diagnostic_invalid"
        )
        self.assertFalse(result["execution_authorized"])

    def test_no_remediation_is_authorized(self):
        result = process_monitoring_event(
            self.event,
            self.failed_diagnostic
        )

        self.assertIs(result["execution_authorized"], False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
