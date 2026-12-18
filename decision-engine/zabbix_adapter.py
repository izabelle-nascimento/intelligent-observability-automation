from event_ingestion import normalize_event


SEVERITY_MAP = {
    "Not classified": 0,
    "Information": 1,
    "Warning": 2,
    "Average": 3,
    "High": 4,
    "Disaster": 5,
}


class ZabbixAdapterError(ValueError):
    """Raised when a simulated Zabbix payload cannot be adapted."""


def adapt_zabbix_event(payload):
    if not isinstance(payload, dict):
        raise ZabbixAdapterError("Zabbix payload must be a JSON object.")

    required_fields = {
        "event_id",
        "host",
        "severity",
        "event_status",
        "service",
        "timestamp",
    }

    missing_fields = required_fields - payload.keys()
    if missing_fields:
        raise ZabbixAdapterError(
            f"Missing Zabbix fields: {', '.join(sorted(missing_fields))}."
        )

    severity_name = payload["severity"]
    if not isinstance(severity_name, str) or severity_name not in SEVERITY_MAP:
        raise ZabbixAdapterError("Unsupported Zabbix severity.")

    event_status = payload["event_status"]
    if not isinstance(event_status, str):
        raise ZabbixAdapterError("Event status must be a string.")

    status_map = {
        "PROBLEM": "PROBLEM",
        "RESOLVED": "OK",
    }

    normalized_status = status_map.get(event_status.strip().upper())
    if normalized_status is None:
        raise ZabbixAdapterError("Unsupported Zabbix event status.")

    internal_event = {
        "event_id": payload["event_id"],
        "source": "zabbix",
        "host": payload["host"],
        "severity": SEVERITY_MAP[severity_name],
        "status": normalized_status,
        "service": payload["service"],
        "timestamp": payload["timestamp"],
        "description": payload.get("description", ""),
    }

    return normalize_event(internal_event)
