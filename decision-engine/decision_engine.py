
import json
import sys
from pathlib import Path


def evaluate_diagnostic(report):
    service = report.get("service", "unknown")
    port_listening = report.get("port_80_listening", False)
    http_status = report.get("http_status", 0)

    if service == "active" and port_listening and http_status == 200:
        return {
            "status": "healthy",
            "decision": "no_action_required",
            "reason": "Nginx is operational and responding to HTTP requests."
        }

    return {
        "status": "incident_detected",
        "decision": "human_approval_required",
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

import json
import sys
from pathlib import Path


def evaluate_diagnostic(report):
    service = report.get("service", "unknown")
    port_listening = report.get("port_80_listening", False)
    http_status = report.get("http_status", 0)

    if service == "active" and port_listening and http_status == 200:
        return {
            "status": "healthy",
            "decision": "no_action_required",
            "reason": "Nginx is operational and responding to HTTP requests."
        }

    return {
        "status": "incident_detected",
        "decision": "human_approval_required",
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
