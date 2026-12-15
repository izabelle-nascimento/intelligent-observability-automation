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


def test_missing_field():
    result = evaluate_diagnostic({
        "port_80_listening": True,
        "http_status": 200
    })

    assert result["status"] == "diagnostic_invalid"
    assert result["requires_approval"] is True


def test_invalid_port_type():
    result = evaluate_diagnostic({
        "service": "active",
        "port_80_listening": "true",
        "http_status": 200
    })

    assert result["status"] == "diagnostic_invalid"


def test_invalid_http_status():
    result = evaluate_diagnostic({
        "service": "active",
        "port_80_listening": True,
        "http_status": "200"
    })

    assert result["status"] == "diagnostic_invalid"


def test_invalid_report_type():
    result = evaluate_diagnostic(None)

    assert result["status"] == "diagnostic_invalid"
    assert result["decision"] == "human_review_required"



def test_invalid_service_state():
    report = {
        "service": "unknown",
        "port_80_listening": True,
        "http_status": 200
    }
    result = evaluate_diagnostic(report)
    assert result["status"] == "diagnostic_invalid"
    assert result["requires_approval"] is True


def test_invalid_http_range():
    report = {
        "service": "active",
        "port_80_listening": True,
        "http_status": 700
    }
    result = evaluate_diagnostic(report)
    assert result["status"] == "diagnostic_invalid"
    assert result["requires_approval"] is True


def test_json_array_report():
    result = evaluate_diagnostic([])
    assert result["status"] == "diagnostic_invalid"
    assert result["requires_approval"] is True

if __name__ == "__main__":
    tests = [
        test_healthy_service,
        test_inactive_service,
        test_port_unavailable,
        test_http_error,
        test_missing_field,
        test_invalid_port_type,
        test_invalid_http_status,
        test_invalid_report_type,
        test_invalid_service_state,
        test_invalid_http_range,
        test_json_array_report,
    ]

    for test in tests:
        test()

    print(f"All {len(tests)} decision engine tests passed!")
