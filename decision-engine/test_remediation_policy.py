import unittest

from remediation_policy import validate_remediation


class TestRemediationPolicy(unittest.TestCase):

    def setUp(self):
        self.incident = {
            "status": "incident_detected",
            "requires_approval": True
        }

    def test_authorized_remediation(self):
        allowed, message = validate_remediation(
            self.incident, "restart_nginx", approved=True
        )
        self.assertTrue(allowed)
        self.assertEqual(message, "Remediation authorized.")

    def test_healthy_environment_is_blocked(self):
        decision = {
            "status": "healthy",
            "requires_approval": False
        }
        allowed, _ = validate_remediation(
            decision, "restart_nginx", approved=True
        )
        self.assertFalse(allowed)

    def test_invalid_diagnostic_is_blocked(self):
        decision = {
            "status": "diagnostic_invalid",
            "requires_approval": True
        }
        allowed, _ = validate_remediation(
            decision, "restart_nginx", approved=True
        )
        self.assertFalse(allowed)

    def test_missing_approval_is_blocked(self):
        allowed, _ = validate_remediation(
            self.incident, "restart_nginx"
        )
        self.assertFalse(allowed)

    def test_unauthorized_action_is_blocked(self):
        allowed, _ = validate_remediation(
            self.incident, "delete_logs", approved=True
        )
        self.assertFalse(allowed)

    def test_invalid_action_type_is_blocked(self):
        allowed, _ = validate_remediation(
            self.incident, ["restart_nginx"], approved=True
        )
        self.assertFalse(allowed)

    def test_approval_must_be_boolean_true(self):
        allowed, _ = validate_remediation(
            self.incident, "restart_nginx", approved="yes"
        )
        self.assertFalse(allowed)

    def test_invalid_decision_format_is_blocked(self):
        allowed, _ = validate_remediation(
            None, "restart_nginx", approved=True
        )
        self.assertFalse(allowed)


if __name__ == "__main__":
    unittest.main()
