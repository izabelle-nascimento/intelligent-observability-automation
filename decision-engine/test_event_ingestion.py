import unittest

from event_ingestion import EventValidationError, normalize_event


class TestEventIngestion(unittest.TestCase):

    def setUp(self):
        self.event = {
            "event_id": "12345",
            "source": "zabbix",
            "host": "lab-node01",
            "severity": 4,
            "status": "PROBLEM",
            "service": "nginx",
            "timestamp": "2026-12-18T09:30:00-03:00",
            "description": "Nginx service is unavailable."
        }

    def test_normalizes_valid_event(self):
        result = normalize_event(self.event)

        self.assertEqual(result["event_id"], "12345")
        self.assertEqual(result["source"], "zabbix")
        self.assertEqual(result["host"], "lab-node01")
        self.assertEqual(result["severity"], 4)
        self.assertEqual(result["status"], "PROBLEM")
        self.assertEqual(result["service"], "nginx")
        self.assertEqual(
            result["timestamp"],
            "2026-12-18T12:30:00+00:00"
        )

    def test_normalizes_status_and_source(self):
        self.event["source"] = "ZABBIX"
        self.event["status"] = " problem "

        result = normalize_event(self.event)

        self.assertEqual(result["source"], "zabbix")
        self.assertEqual(result["status"], "PROBLEM")

    def test_accepts_ok_status(self):
        self.event["status"] = "OK"

        result = normalize_event(self.event)

        self.assertEqual(result["status"], "OK")

    def test_rejects_non_object_payload(self):
        with self.assertRaises(EventValidationError):
            normalize_event([])

    def test_rejects_missing_required_field(self):
        self.event.pop("event_id")

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)

    def test_rejects_empty_event_id(self):
        self.event["event_id"] = " "

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)

    def test_rejects_unsupported_source(self):
        self.event["source"] = "prometheus"

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)

    def test_rejects_unauthorized_host(self):
        self.event["host"] = "production-server"

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)

    def test_rejects_invalid_severity(self):
        for severity in (-1, 6, "4", True):
            with self.subTest(severity=severity):
                self.event["severity"] = severity

                with self.assertRaises(EventValidationError):
                    normalize_event(self.event)

    def test_rejects_unknown_status(self):
        self.event["status"] = "WARNING"

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)

    def test_rejects_unsupported_service(self):
        self.event["service"] = "postgresql"

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)

    def test_rejects_invalid_timestamp(self):
        self.event["timestamp"] = "invalid-date"

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)

    def test_rejects_timestamp_without_timezone(self):
        self.event["timestamp"] = "2026-12-18T09:30:00"

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)

    def test_rejects_non_string_description(self):
        self.event["description"] = 123

        with self.assertRaises(EventValidationError):
            normalize_event(self.event)


if __name__ == "__main__":
    unittest.main(verbosity=2)
