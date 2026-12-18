from datetime import datetime, timezone


ALLOWED_HOST = "lab-node01"
ALLOWED_SERVICE = "nginx"
ALLOWED_SEVERITIES = range(6)
ALLOWED_STATUSES = {"PROBLEM", "OK"}


class EventValidationError(ValueError):
    """Raised when an incoming monitoring event is invalid."""


def normalize_event(payload):
    if not isinstance(payload, dict):
        raise EventValidationError("Event payload must be a JSON object.")

    required_fields = {
        "event_id",
        "source",
        "host",
        "severity",
        "status",
        "service",
        "timestamp",
    }

    missing_fields = required_fields - payload.keys()
    if missing_fields:
        raise EventValidationError(
            f"Missing required fields: {', '.join(sorted(missing_fields))}."
        )

    event_id = payload["event_id"]
    if isinstance(event_id, bool) or not isinstance(event_id, (str, int)):
        raise EventValidationError("Event ID must be a non-empty string or integer.")

    event_id = str(event_id).strip()
    if not event_id:
        raise EventValidationError("Event ID cannot be empty.")

    source = payload["source"]
    if not isinstance(source, str) or source.strip().lower() != "zabbix":
        raise EventValidationError("Unsupported event source.")

    host = payload["host"]
    if not isinstance(host, str) or host.strip() != ALLOWED_HOST:
        raise EventValidationError("Unauthorized monitoring host.")

    severity = payload["severity"]
    if (
        isinstance(severity, bool)
        or not isinstance(severity, int)
        or severity not in ALLOWED_SEVERITIES
    ):
        raise EventValidationError("Severity must be an integer between 0 and 5.")

    status = payload["status"]
    if not isinstance(status, str) or status.strip().upper() not in ALLOWED_STATUSES:
        raise EventValidationError("Status must be PROBLEM or OK.")

    service = payload["service"]
    if not isinstance(service, str) or service.strip().lower() != ALLOWED_SERVICE:
        raise EventValidationError("Unsupported monitored service.")

    timestamp = payload["timestamp"]
    if not isinstance(timestamp, str):
        raise EventValidationError("Timestamp must be an ISO 8601 string.")

    try:
        parsed_timestamp = datetime.fromisoformat(
            timestamp.strip().replace("Z", "+00:00")
        )
    except ValueError as error:
        raise EventValidationError("Invalid ISO 8601 timestamp.") from error

    if parsed_timestamp.tzinfo is None:
        raise EventValidationError("Timestamp must include a timezone.")

    description = payload.get("description", "")
    if not isinstance(description, str):
        raise EventValidationError("Description must be a string.")

    return {
        "event_id": event_id,
        "source": "zabbix",
        "host": ALLOWED_HOST,
        "severity": severity,
        "status": status.strip().upper(),
        "service": ALLOWED_SERVICE,
        "timestamp": parsed_timestamp.astimezone(timezone.utc).isoformat(),
        "description": description.strip(),
    }
