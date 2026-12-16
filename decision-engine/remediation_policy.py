ALLOWED_ACTIONS = {
    "restart_nginx": {
        "service": "nginx",
        "description": "Restart the Nginx service on the managed host."
    }
}


def validate_remediation(decision, action, approved=False):
    if not isinstance(decision, dict):
        return False, "Invalid decision format."

    if not isinstance(action, str) or action not in ALLOWED_ACTIONS:
        return False, "Action is not allowed."

    if decision.get("status") != "incident_detected":
        return False, "Remediation requires a detected incident."

    if decision.get("requires_approval") is not True:
        return False, "Decision does not require an approved remediation."

    if approved is not True:
        return False, "Explicit human approval is required."

    return True, "Remediation authorized."
