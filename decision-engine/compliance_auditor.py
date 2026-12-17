import json
import uuid
from datetime import datetime
from pathlib import Path

from remediation_policy import ALLOWED_ACTIONS


PROJECT_DIR = Path(__file__).resolve().parent.parent
REMEDIATION_AUDIT = PROJECT_DIR / "logs" / "remediation_audit.jsonl"
DECISION_AUDIT = PROJECT_DIR / "logs" / "decision_audit.jsonl"
CIRCUIT_BREAKER = PROJECT_DIR / "logs" / "circuit_breaker.json"

ALLOWED_HOST = "lab-node01"


def load_jsonl(path):
    records = []
    errors = []

    if not path.exists():
        return records, [f"Missing audit file: {path.name}"]

    with path.open(encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if not line.strip():
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError:
                errors.append(f"Invalid JSON at {path.name}:{line_number}")

    return records, errors



def load_json(path):
    if not path.exists():
        return None, f"Missing file: {path.name}"

    try:
        with path.open(encoding="utf-8") as file:
            data = json.load(file)
    except (json.JSONDecodeError, OSError) as error:
        return None, f"Unable to read {path.name}: {error}"

    if not isinstance(data, dict):
        return None, f"Invalid structure in {path.name}: expected a JSON object."

    return data, None


def parse_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None

    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def audit_compliance():
    findings = []
    violations = []

    remediation_records, remediation_errors = load_jsonl(REMEDIATION_AUDIT)
    decision_records, decision_errors = load_jsonl(DECISION_AUDIT)
    persisted_breaker, breaker_error = load_json(CIRCUIT_BREAKER)

    findings.extend(remediation_errors)
    findings.extend(decision_errors)

    if breaker_error:
        findings.append(breaker_error)

    finished_events = [
        item for item in remediation_records
        if isinstance(item, dict) and item.get("event") == "remediation_finished"
    ]

    requested_events = [
        item for item in remediation_records
        if isinstance(item, dict) and item.get("event") == "remediation_requested"
    ]

    if not finished_events:
        findings.append("No completed remediation event was found.")

    actual_finished_events = [
        event for event in finished_events
        if event.get("dry_run") is not True
    ]

    if actual_finished_events and persisted_breaker is not None:
        latest_breaker = actual_finished_events[-1].get("circuit_breaker")
        if not isinstance(latest_breaker, dict):
            findings.append("Latest remediation has no valid Circuit Breaker evidence.")
        elif latest_breaker != persisted_breaker:
            findings.append(
                "Persisted Circuit Breaker state differs from the latest remediation audit."
            )

    for event in finished_events:
        action = event.get("action")
        host = event.get("host")
        before = event.get("before")
        after = event.get("after")
        decision = event.get("decision")
        final_decision = event.get("final_decision")
        breaker = event.get("circuit_breaker")

        execution_id = event.get("execution_id")

        try:
            uuid.UUID(execution_id)
            valid_execution_id = True
        except (ValueError, TypeError, AttributeError):
            valid_execution_id = False

        matching_request = next(
            (
                request for request in requested_events
                if valid_execution_id
                and request.get("execution_id") == execution_id
                and request.get("action") == action
                and request.get("host") == host
                and request.get("approved_by") == event.get("approved_by")
                and request.get("approved") is True
            ),
            None
        )

        if action not in ALLOWED_ACTIONS:
            violations.append(f"Unauthorized action: {action}")

        if host != ALLOWED_HOST:
            violations.append(f"Unauthorized host: {host}")

        if event.get("approved") is not True:
            violations.append("Explicit approval is missing or invalid.")

        if not isinstance(event.get("approved_by"), str) or not event["approved_by"].strip():
            violations.append("Approver identifier is missing.")

        if not matching_request:
            findings.append("Matching approval request with the same execution ID was not found.")
        else:
            request_time = parse_timestamp(matching_request.get("timestamp"))
            finished_time = parse_timestamp(event.get("timestamp"))

            if request_time is None or finished_time is None:
                findings.append(
                    "Temporal evidence is missing or contains an invalid timestamp."
                )
            else:
                try:
                    if request_time > finished_time:
                        violations.append(
                            "Temporal violation: remediation finished before its request."
                        )
                except TypeError:
                    findings.append(
                        "Temporal evidence uses incompatible timestamp time zones."
                    )

            matching_decisions = [
                item for item in decision_records
                if isinstance(item, dict)
                and item.get("host") == host
                and item.get("diagnostic") == before
                and item.get("decision") == decision
            ]

            if matching_decisions:
                diagnostic_times = [
                    parse_timestamp(item.get("timestamp"))
                    for item in matching_decisions
                ]

                if any(timestamp is None for timestamp in diagnostic_times):
                    findings.append(
                        "One or more matching diagnostic timestamps are missing or invalid."
                    )

                valid_times = [
                    timestamp for timestamp in diagnostic_times
                    if timestamp is not None
                ]

                if request_time is not None and valid_times:
                    try:
                        if not any(
                            timestamp <= request_time
                            for timestamp in valid_times
                        ):
                            violations.append(
                                "Temporal violation: all matching diagnostic evidence occurred after the remediation request."
                            )
                    except TypeError:
                        findings.append(
                            "Temporal evidence uses incompatible timestamp time zones."
                        )
                elif not valid_times:
                    findings.append(
                        "No valid timestamp was found in matching diagnostic evidence."
                    )

        if event.get("dry_run") is True and event.get("result") == "blocked":
            findings.append(
                "Dry Run was blocked; no remediation was executed. Manual review is required."
            )
            continue

        if event.get("result") != "success":
            violations.append("Remediation result is not success.")

        if event.get("remediation_return_code") != 0:
            violations.append("Remediation return code is not zero.")

        if not isinstance(before, dict) or not isinstance(after, dict):
            findings.append("Before/after diagnostic evidence is missing or invalid.")
        else:
            if before.get("host") != host or after.get("host") != host:
                violations.append("Diagnostic host does not match remediation host.")

            if before.get("service") != "inactive":
                findings.append("Pre-remediation evidence does not confirm an inactive service.")

            if after.get("service") != "active" or after.get("http_status") != 200:
                violations.append("Post-remediation health validation failed.")

            if after.get("port_80_listening") is not True:
                violations.append("HTTP port validation failed.")

        if not isinstance(decision, dict):
            findings.append("Pre-remediation decision evidence is missing.")
        elif (
            decision.get("status") != "incident_detected"
            or decision.get("requires_approval") is not True
        ):
            violations.append("Pre-remediation decision did not authorize this incident workflow.")

        if not isinstance(final_decision, dict):
            findings.append("Final decision evidence is missing.")
        elif final_decision.get("status") != "healthy":
            violations.append("Final decision does not confirm a healthy state.")

        if not isinstance(breaker, dict):
            findings.append("Circuit Breaker evidence is missing.")
        elif breaker.get("state") != "CLOSED":
            findings.append("Circuit Breaker final state is not CLOSED.")

        if isinstance(before, dict) and isinstance(decision, dict):
            corroborated = any(
                item.get("host") == host
                and item.get("diagnostic") == before
                and item.get("decision") == decision
                for item in decision_records
                if isinstance(item, dict)
            )
            if not corroborated:
                findings.append("Pre-remediation evidence was not corroborated by decision audit.")

    if violations:
        status = "NON_COMPLIANT"
    elif findings:
        status = "REQUIRES_REVIEW"
    else:
        status = "COMPLIANT"

    return {
        "compliance_status": status,
        "completed_remediations_reviewed": len(finished_events),
        "violations": violations,
        "findings": findings,
        "read_only": True
    }


if __name__ == "__main__":
    print(json.dumps(audit_compliance(), indent=4, ensure_ascii=False))
