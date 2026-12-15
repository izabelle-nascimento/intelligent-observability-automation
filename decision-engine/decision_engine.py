import json
import sys
from pathlib import Path
from datetime import datetime, timezone


def evaluate_diagnostic(report):
    if not isinstance(report, dict):
        return {
            "status": "diagnostic_invalid",
            "risk_level": "unknown",
            "decision": "human_review_required",
            "requires_approval": True,
            "recommended_action": "review_diagnostic_data",
            "reason": "Diagnostic report must be a JSON object."
        }

    required_fields = {
        "service": str,
        "port_80_listening": bool,
        "http_status": int
    }

    for field, expected_type in required_fields.items():
        if field not in report or type(report[field]) is not expected_type:
            return {
                "status": "diagnostic_invalid",
                "risk_level": "unknown",
                "decision": "human_review_required",
                "requires_approval": True,
                "recommended_action": "review_diagnostic_data",
                "reason": f"Missing or invalid diagnostic field: {field}."
            }

    service = report["service"]
    port_listening = report["port_80_listening"]
    http_status = report["http_status"]

    if service not in {"active", "inactive"}:
        return {
            "status": "diagnostic_invalid",
            "risk_level": "unknown",
            "decision": "human_review_required",
            "requires_approval": True,
            "recommended_action": "review_diagnostic_data",
            "reason": "Invalid service state."
        }

    if not 0 <= http_status <= 599:
        return {
            "status": "diagnostic_invalid",
            "risk_level": "unknown",
            "decision": "human_review_required",
            "requires_approval": True,
            "recommended_action": "review_diagnostic_data",
            "reason": "Invalid HTTP status code."
        }

    if service == "active" and port_listening and http_status == 200:
        return {
            "status": "healthy",
            "risk_level": "low",
            "decision": "no_action_required",
            "requires_approval": False,
            "recommended_action": "none",
            "reason": "Nginx is operational and responding to HTTP requests."
        }

    return {
        "status": "incident_detected",
        "risk_level": "high",
        "decision": "human_approval_required",
        "requires_approval": True,
        "recommended_action": "investigate_nginx_health",
        "reason": "One or more Nginx health checks failed."
    }



def write_audit_log(report, decision):
    audit_path = Path(__file__).resolve().parent.parent / "logs" / "decision_audit.jsonl"
    audit_path.parent.mkdir(parents=True, exist_ok=True)

    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "host": report.get("host") if isinstance(report, dict) else None,
        "diagnostic": report,
        "decision": decision
    }

    with audit_path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def main():
    report_path = Path("/tmp/nginx_diagnostic.json")
    report = None

    try:
        with report_path.open(encoding="utf-8") as file:
            report = json.load(file)
        decision = evaluate_diagnostic(report)

    except FileNotFoundError:
        decision = {
            "status": "diagnostic_invalid",
            "risk_level": "unknown",
            "decision": "human_review_required",
            "requires_approval": True,
            "recommended_action": "review_diagnostic_data",
            "reason": "Diagnostic report not found."
        }

    except (json.JSONDecodeError, OSError) as error:
        decision = {
            "status": "diagnostic_invalid",
            "risk_level": "unknown",
            "decision": "human_review_required",
            "requires_approval": True,
            "recommended_action": "review_diagnostic_data",
            "reason": f"Unable to read diagnostic report: {error}"
        }

    try:
        write_audit_log(report, decision)
    except OSError as error:
        print(f"Audit log write failed: {error}", file=sys.stderr)
        sys.exit(1)

    print(json.dumps(decision, indent=4))

    if decision["status"] == "diagnostic_invalid":
        sys.exit(1)


if __name__ == "__main__":
    main()
