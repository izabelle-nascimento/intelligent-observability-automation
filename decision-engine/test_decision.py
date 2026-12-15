
from decision_engine import evaluate_diagnostic


def test_healthy_service():
    report = {
        "service": "active",
        "port_80_listening": True,
        "http_status": 200
    }

    result = evaluate_diagnostic(report)

    assert result["decision"] == "no_action_required"


def test_failed_service():
    report = {
        "service": "inactive",
        "port_80_listening": False,
        "http_status": 0
    }

    result = evaluate_diagnostic(report)

    assert result["status"] == "incident_detected"
    assert result["decision"] == "human_approval_required"


if __name__ == "__main__":
    test_healthy_service()
    test_failed_service()
    print("All decision engine tests passed!")
