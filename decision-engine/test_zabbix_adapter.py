import unittest

from zabbix_adapter import (
    ZabbixAdapterError,
    adapt_zabbix_event,
)


class TestZabbixAdapter(unittest.TestCase):

    def setUp(self):
        self.payload = {
            "event_id": "zbx-12345",
            "host": "lab-node01",
            "severity": "High",
            "event_status": "PROBLEM",
            "service": "nginx",
            "timestamp": "2026-12-18T09:30:00-03:00",
            "description": "Nginx service is unavailable."
        }

    def test_adapts_valid_problem_event(self):
        result = adapt_zabbix_event(self.payload)

        self.assertEqual(result["event_id"], "zbx-12345")
        self.assertEqual(result["source"], "zabbix")
        self.assertEqual(result["host"], "lab-node01")
        self.assertEqual(result["severity"], 4)
        self.assertEqual(result["status"], "PROBLEM")
        self.assertEqual(result["service"], "nginx")
        self.assertEqual(
            result["timestamp"],
            "2026-12-18T12:30:00+00:00"
        )

    def test_adapts_resolved_event(self):
        self.payload["event_status"] = "RESOLVED"

        result = adapt_zabbix_event(self.payload)

        self.assertEqual(result["status"], "OK")

    def test_maps_all_zabbix_severities(self):
        expected = {
            "Not classified": 0,
            "Information": 1,
            "Warning": 2,
            "Average": 3,
            "High": 4,
            "Disaster": 5,
        }

        for severity, value in expected.items():
            with self.subTest(severity=severity):
                self.payload["severity"] = severity
                result = adapt_zabbix_event(self.payload)
                self.assertEqual(result["severity"], value)

    def test_normalizes_event_status_case(self):
        self.payload["event_status"] = "problem"

        result = adapt_zabbix_event(self.payload)

        self.assertEqual(result["status"], "PROBLEM")

    def test_preserves_description(self):
        result = adapt_zabbix_event(self.payload)

        self.assertEqual(
            result["description"],
            "Nginx service is unavailable."
        )

    def test_defaults_missing_description(self):
        self.payload.pop("description")

        result = adapt_zabbix_event(self.payload)

        self.assertEqual(result["description"], "")

    def test_rejects_non_object_payload(self):
        with self.assertRaises(ZabbixAdapterError):
            adapt_zabbix_event([])

    def test_rejects_missing_required_field(self):
        self.payload.pop("event_id")

        with self.assertRaises(ZabbixAdapterError):
            adapt_zabbix_event(self.payload)

    def test_rejects_unknown_severity(self):
        self.payload["severity"] = "Emergency"

        with self.assertRaises(ZabbixAdapterError):
            adapt_zabbix_event(self.payload)

    def test_rejects_non_string_severity(self):
        self.payload["severity"] = 4

        with self.assertRaises(ZabbixAdapterError):
            adapt_zabbix_event(self.payload)

    def test_rejects_unknown_event_status(self):
        self.payload["event_status"] = "WARNING"

        with self.assertRaises(ZabbixAdapterError):
            adapt_zabbix_event(self.payload)

    def test_rejects_invalid_host(self):
        self.payload["host"] = "production-server"

        with self.assertRaises(ValueError):
            adapt_zabbix_event(self.payload)

    def test_rejects_invalid_timestamp(self):
        self.payload["timestamp"] = "invalid-date"

        with self.assertRaises(ValueError):
            adapt_zabbix_event(self.payload)

    def test_rejects_non_string_description(self):
        self.payload["description"] = 123

        with self.assertRaises(ValueError):
            adapt_zabbix_event(self.payload)


if __name__ == "__main__":
    unittest.main(verbosity=2)
