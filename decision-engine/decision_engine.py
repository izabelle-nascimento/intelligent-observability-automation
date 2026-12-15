import json
import sys
from pathlib import Path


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


def main():
    report_path = Path("/tmp/nginx_diagnostic.json")

    if not report_path.exists():
        print("Diagnostic report not found.", file=sys.stderr)
        sys.exit(1)

    with report_path.open(encoding="utf-8") as file:
        report = json.load(file)

    decision = evaluate_diagnostic(report)

    print(json.dumps(decision, indent=4))


if __name__ == "__main__":
    main()
