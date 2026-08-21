from app.agents.risk_agent import _mock_risk_score
from app.agents.signals import RiskSignals

BASELINE = RiskSignals(
    amount=1000,
    customer_avg_amount=1000,
    amount_ratio=1.0,
    is_new_device=False,
    is_new_merchant_for_customer=False,
    recent_failed_attempts=0,
    velocity_last_hour=1,
    merchant_dispute_rate=0.0,
    merchant_risk_tier="standard",
    location_changed=False,
)


def test_typical_transaction_scores_low():
    output = _mock_risk_score(BASELINE)
    assert output.risk_score < 20
    assert output.flags == []


def test_large_amount_deviation_raises_score():
    signals = BASELINE.__class__(**{**BASELINE.__dict__, "amount": 8500, "amount_ratio": 8.5})
    output = _mock_risk_score(signals)
    assert output.risk_score > 30
    assert any("normal average" in flag for flag in output.flags)


def test_combined_signals_hit_high_risk_tier():
    signals = BASELINE.__class__(
        **{
            **BASELINE.__dict__,
            "amount": 8500,
            "amount_ratio": 8.5,
            "is_new_device": True,
            "is_new_merchant_for_customer": True,
            "recent_failed_attempts": 3,
            "merchant_dispute_rate": 0.2,
            "location_changed": True,
        }
    )
    output = _mock_risk_score(signals)
    assert output.risk_score >= 75
    assert len(output.flags) >= 4


def test_score_is_bounded_0_to_100():
    signals = BASELINE.__class__(
        **{
            **BASELINE.__dict__,
            "amount": 100000,
            "amount_ratio": 100.0,
            "is_new_device": True,
            "is_new_merchant_for_customer": True,
            "recent_failed_attempts": 10,
            "velocity_last_hour": 20,
            "merchant_dispute_rate": 1.0,
            "location_changed": True,
        }
    )
    output = _mock_risk_score(signals)
    assert output.risk_score == 100
