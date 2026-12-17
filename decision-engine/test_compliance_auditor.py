import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from compliance_auditor import audit_compliance


class TestComplianceAuditor(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

        self.remediation_path = self.root / "remediation.jsonl"
        self.decision_path = self.root / "decision.jsonl"
        self.breaker_path = self.root / "circuit_breaker.json"
        self.breaker_path.write_text(
            json.dumps({
                "state": "CLOSED",
                "consecutive_failures": 0,
                "opened_at": None,
                "half_open_in_progress": False,
                "half_open_started_at": None
            }),
            encoding="utf-8"
        )

        self.before = {
            "host": "lab-node01",
            "service": "inactive",
            "enabled": "enabled",
            "port_80_listening": False,
            "http_status": 0
        }

        self.after = {
            "host": "lab-node01",
            "service": "active",
            "enabled": "enabled",
            "port_80_listening": True,
            "http_status": 200
        }

        self.decision = {
            "status": "incident_detected",
            "risk_level": "high",
            "requires_approval": True
        }

        self.final_decision = {
            "status": "healthy",
            "risk_level": "low"
        }

        self.request = {
            "timestamp": "2026-12-17T10:01:00+00:00",
            "execution_id": "550e8400-e29b-41d4-a716-446655440000",
            "action": "restart_nginx",
            "approved": True,
            "approved_by": "Test Operator",
            "host": "lab-node01",
            "event": "remediation_requested"
        }

        self.finished = {
            "timestamp": "2026-12-17T10:02:00+00:00",
            "execution_id": "550e8400-e29b-41d4-a716-446655440000",
            "action": "restart_nginx",
            "approved": True,
            "approved_by": "Test Operator",
            "host": "lab-node01",
            "result": "success",
            "before": self.before,
            "after": self.after,
            "decision": self.decision,
            "final_decision": self.final_decision,
            "circuit_breaker": {
                "state": "CLOSED",
                "consecutive_failures": 0,
                "opened_at": None,
                "half_open_in_progress": False,
                "half_open_started_at": None
            },
            "remediation_return_code": 0,
            "event": "remediation_finished"
        }

        decision_record = {
            "timestamp": "2026-12-17T10:00:00+00:00",
            "host": "lab-node01",
            "diagnostic": self.before,
            "decision": self.decision
        }

        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])
        self.write_jsonl(self.decision_path, [decision_record])

        self.patches = [
            patch("compliance_auditor.REMEDIATION_AUDIT", self.remediation_path),
            patch("compliance_auditor.DECISION_AUDIT", self.decision_path),
            patch("compliance_auditor.CIRCUIT_BREAKER", self.breaker_path)
        ]

        for item in self.patches:
            item.start()

    def tearDown(self):
        for item in self.patches:
            item.stop()
        self.temp_dir.cleanup()

    @staticmethod
    def write_jsonl(path, records):
        with path.open("w", encoding="utf-8") as file:
            for record in records:
                file.write(json.dumps(record) + "\n")

    def test_valid_execution_is_compliant(self):
        result = audit_compliance()
        self.assertEqual(result["compliance_status"], "COMPLIANT")
        self.assertEqual(result["violations"], [])
        self.assertEqual(result["findings"], [])

    def test_decision_after_request_is_non_compliant(self):
        self.request["timestamp"] = "2026-12-17T09:59:00+00:00"
        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])

        result = audit_compliance()

        self.assertEqual(result["compliance_status"], "NON_COMPLIANT")
        self.assertTrue(any(
            "temporal" in item.lower()
            for item in result["violations"]
        ))

    def test_finish_before_request_is_non_compliant(self):
        self.finished["timestamp"] = "2026-12-17T10:00:30+00:00"
        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])

        result = audit_compliance()

        self.assertEqual(result["compliance_status"], "NON_COMPLIANT")
        self.assertTrue(any(
            "temporal" in item.lower()
            for item in result["violations"]
        ))

    def test_missing_timestamp_requires_review(self):
        decision_records = [
            json.loads(line)
            for line in self.decision_path.read_text(encoding="utf-8").splitlines()
        ]
        decision_records[0].pop("timestamp")
        self.write_jsonl(self.decision_path, decision_records)

        result = audit_compliance()

        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")
        self.assertTrue(any(
            "timestamp" in item.lower()
            for item in result["findings"]
        ))
        self.assertEqual(result["violations"], [])

    def test_invalid_timestamp_requires_review(self):
        decision_records = [
            json.loads(line)
            for line in self.decision_path.read_text(encoding="utf-8").splitlines()
        ]
        decision_records[0]["timestamp"] = "data-invalida"
        self.write_jsonl(self.decision_path, decision_records)

        result = audit_compliance()

        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")
        self.assertTrue(any(
            "timestamp" in item.lower()
            for item in result["findings"]
        ))
        self.assertEqual(result["violations"], [])

    def test_uses_valid_timestamp_among_matching_decisions(self):
        decision_records = [
            json.loads(line)
            for line in self.decision_path.read_text(encoding="utf-8").splitlines()
        ]

        decision_records[0]["timestamp"] = "2026-12-17T10:01:30+00:00"
        earlier_record = dict(decision_records[0])
        earlier_record["timestamp"] = "2026-12-17T10:00:30+00:00"

        self.write_jsonl(
            self.decision_path,
            [decision_records[0], earlier_record]
        )

        result = audit_compliance()

        self.assertEqual(result["compliance_status"], "COMPLIANT")
        self.assertEqual(result["violations"], [])
        self.assertEqual(result["findings"], [])

    def test_invalid_duplicate_evidence_requires_review(self):
        decision_records = [
            json.loads(line)
            for line in self.decision_path.read_text(encoding="utf-8").splitlines()
        ]

        invalid_record = dict(decision_records[0])
        invalid_record["timestamp"] = "data-invalida"

        self.write_jsonl(
            self.decision_path,
            [invalid_record, decision_records[0]]
        )

        result = audit_compliance()

        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")
        self.assertTrue(any(
            "timestamp" in item.lower()
            for item in result["findings"]
        ))
        self.assertEqual(result["violations"], [])

    def test_unauthorized_action_is_non_compliant(self):
        self.finished["action"] = "delete_database"
        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])

        result = audit_compliance()
        self.assertEqual(result["compliance_status"], "NON_COMPLIANT")
        self.assertTrue(any(
            "Unauthorized action" in item
            for item in result["violations"]
        ))

    def test_missing_approval_is_non_compliant(self):
        self.finished["approved"] = False
        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])

        result = audit_compliance()
        self.assertEqual(result["compliance_status"], "NON_COMPLIANT")

    def test_missing_evidence_requires_review(self):
        self.finished.pop("before")
        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])

        result = audit_compliance()
        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")

    def test_old_approval_cannot_be_reused(self):
        self.finished["execution_id"] = "different-execution-002"
        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])

        result = audit_compliance()
        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")
        self.assertTrue(any(
            "same execution ID" in item
            for item in result["findings"]
        ))

    def test_invalid_execution_id_requires_review(self):
        self.finished["execution_id"] = "not-a-valid-uuid"
        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])

        result = audit_compliance()
        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")
        self.assertTrue(any(
            "same execution ID" in item
            for item in result["findings"]
        ))

    def test_missing_execution_id_requires_review(self):
        self.request.pop("execution_id")
        self.finished.pop("execution_id")
        self.write_jsonl(self.remediation_path, [
            self.request, self.finished
        ])

        result = audit_compliance()
        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")
        self.assertTrue(any(
            "same execution ID" in item
            for item in result["findings"]
        ))

    def test_invalid_json_requires_review(self):
        with self.remediation_path.open("a", encoding="utf-8") as file:
            file.write("{invalid json}\n")

        result = audit_compliance()
        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")
        self.assertTrue(result["findings"])


    def test_blocked_dry_run_requires_review(self):
        blocked_request = {
            "execution_id": "650e8400-e29b-41d4-a716-446655440000",
            "action": "restart_nginx",
            "approved": True,
            "approved_by": "Portfolio Demo",
            "host": "lab-node01",
            "result": "blocked",
            "dry_run": True,
            "event": "remediation_requested"
        }

        blocked_finished = {
            **blocked_request,
            "before": self.after,
            "decision": {
                "status": "healthy",
                "risk_level": "low",
                "requires_approval": False
            },
            "error": "Remediation requires a detected incident.",
            "event": "remediation_finished"
        }

        self.write_jsonl(self.remediation_path, [
            blocked_request, blocked_finished
        ])

        result = audit_compliance()

        self.assertEqual(result["compliance_status"], "REQUIRES_REVIEW")
        self.assertEqual(result["violations"], [])
        self.assertTrue(any(
            "Dry Run" in item or "dry-run" in item.lower()
            for item in result["findings"]
        ))

    def test_unauthorized_dry_run_remains_non_compliant(self):
        blocked_request = {
            "execution_id": "750e8400-e29b-41d4-a716-446655440000",
            "action": "delete_database",
            "approved": True,
            "approved_by": "Portfolio Demo",
            "host": "lab-node01",
            "dry_run": True,
            "event": "remediation_requested"
        }

        blocked_finished = {
            **blocked_request,
            "result": "blocked",
            "before": self.after,
            "decision": {
                "status": "healthy",
                "risk_level": "low",
                "requires_approval": False
            },
            "error": "Remediation requires a detected incident.",
            "event": "remediation_finished"
        }

        self.write_jsonl(self.remediation_path, [
            blocked_request, blocked_finished
        ])

        result = audit_compliance()

        self.assertEqual(result["compliance_status"], "NON_COMPLIANT")
        self.assertTrue(any(
            "Unauthorized action" in item
            for item in result["violations"]
        ))

if __name__ == "__main__":
    unittest.main(verbosity=2)
