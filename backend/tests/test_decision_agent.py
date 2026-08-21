from app.agents.decision_agent import ACTION_APPROVE, ACTION_HOLD, ACTION_VERIFY, run_decision_agent


def test_low_risk_auto_approves():
    result = run_decision_agent(10, "low signals")
    assert result.action == ACTION_APPROVE
    assert result.requires_human_review is False


def test_medium_risk_recommends_verify():
    result = run_decision_agent(55, "some signals")
    assert result.action == ACTION_VERIFY
    assert result.requires_human_review is True


def test_high_risk_holds_for_human():
    result = run_decision_agent(91, "many signals")
    assert result.action == ACTION_HOLD
    assert result.requires_human_review is True


def test_thresholds_are_inclusive_at_boundary():
    assert run_decision_agent(40, "").action == ACTION_VERIFY
    assert run_decision_agent(75, "").action == ACTION_HOLD
    assert run_decision_agent(39, "").action == ACTION_APPROVE
