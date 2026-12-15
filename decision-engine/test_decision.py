from decision_engine import evaluate_diagnostic


def test_healthy_service():
    report = {
        "service": "active",
        "port_80_listening": True,
        "http_status": 200
    }

    result = evaluate_diagnostic(report)

    assert result["status"] == "healthy"
    assert result["risk_level"] == "low"
    assert result["decision"] == "no_action_required"
    assert result["requires_approval"] is False
    assert result["recommended_action"] == "none"


def test_inactive_service():
    report = {
        "service": "inactive",
        "port_80_listening": False,
        "http_status": 0
    }

    result = evaluate_diagnostic(report)

    assert result["status"] == "incident_detected"
    assert result["risk_level"] == "high"
    assert result["requires_approval"] is True


def test_port_unavailable():
    report = {
        "service": "active",
        "port_80_listening": False,
        "http_status": 200
    }

    result = evaluate_diagnostic(report)

    assert result["decision"] == "human_approval_required"
    assert result["requires_approval"] is True


def test_http_error():
    report = {
        "service": "active",
        "port_80_listening": True,
        "http_status": 500
    }

    result = evaluate_diagnostic(report)

    assert result["decision"] == "human_approval_required"
    assert result["requires_approval"] is True


if __name__ == "__main__":
    test_healthy_service()
    test_inactive_service()
    test_port_unavailable()
    test_http_error()
    print("All 4 decision engine tests passed!")
