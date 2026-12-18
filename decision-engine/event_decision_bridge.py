from decision_engine import evaluate_diagnostic
from event_ingestion import EventValidationError, normalize_event


def process_monitoring_event(event, diagnostic=None):
    """
    Connects a normalized monitoring event to the Decision Engine.

    Read-only operation:
    - Does not execute remediation.
    - Does not modify the Circuit Breaker.
    - Does not write audit logs.
    """

    try:
        normalized_event = normalize_event(event)
    except EventValidationError as error:
        return {
            "status": "event_invalid",
            "decision": "human_review_required",
            "requires_approval": True,
            "reason": str(error)
        }

    if normalized_event["status"] == "OK":
        return {
            "status": "monitoring_resolution_reported",
            "event": normalized_event,
            "decision": "diagnostic_required",
            "requires_approval": False,
            "reason": (
                "Monitoring reported event resolution. "
                "Service health has not been independently verified."
            )
        }

    if diagnostic is None:
        return {
            "status": "diagnostic_required",
            "event": normalized_event,
            "decision": "human_review_required",
            "requires_approval": True,
            "reason": "A technical diagnostic is required before evaluation."
        }

    decision = evaluate_diagnostic(diagnostic)

    if decision["status"] == "diagnostic_invalid":
        return {
            "status": "diagnostic_invalid",
            "event": normalized_event,
            "diagnostic": diagnostic,
            "decision": decision["decision"],
            "requires_approval": decision["requires_approval"],
            "recommended_action": decision["recommended_action"],
            "decision_result": decision,
            "reason": decision["reason"],
            "execution_authorized": False
        }

    return {
        "status": "event_evaluated",
        "event": normalized_event,
        "diagnostic": diagnostic,
        "decision_result": decision,
        "execution_authorized": False,
        "reason": (
            "Diagnostic evaluated successfully. "
            "No remediation was executed."
        )
    }
