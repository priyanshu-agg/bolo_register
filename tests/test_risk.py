"""Unit tests for deterministic risk engine."""

from core.parser import Visit, parse_transcript
from core.risk import evaluate_risk


def test_high_bp_with_swelling():
    res = parse_transcript("Sunita Devi, saatva mahina, BP zyada, pair mein sujan, kal PHC bheja.")
    assert res.visit is not None
    risk = evaluate_risk(res.visit)
    assert risk.is_high_risk is True
    assert "HIGH_BP_WITH_SWELLING_OR_HEADACHE" in risk.rule_names
    assert "BP zyada" in risk.trigger_words
    assert "sujan" in risk.trigger_words


def test_bleeding_danger_sign():
    res = parse_transcript("Rekha, chhatha mahina, khoon aa raha hai, PHC bheja.")
    assert res.visit is not None
    risk = evaluate_risk(res.visit)
    assert risk.is_high_risk is True
    assert "BLEEDING_DANGER_SIGN" in risk.rule_names
    assert "khoon" in risk.trigger_words


def test_severe_headache():
    res = parse_transcript("Geeta Devi, paanchva mahina, tez sir dard hai.")
    assert res.visit is not None
    risk = evaluate_risk(res.visit)
    assert risk.is_high_risk is True
    assert "SEVERE_HEADACHE" in risk.rule_names
    assert "tez sir dard" in risk.trigger_words


def test_reduced_fetal_movement():
    res = parse_transcript("Sunita Kumari, saatva mahina, bachcha hil nahi raha hai.")
    assert res.visit is not None
    risk = evaluate_risk(res.visit)
    assert risk.is_high_risk is True
    assert "REDUCED_FETAL_MOVEMENT" in risk.rule_names


def test_newborn_fever():
    res = parse_transcript("Meena ka navjaat shishu, bukhar hai, aaj PHC bheja.")
    assert res.visit is not None
    risk = evaluate_risk(res.visit)
    assert risk.is_high_risk is True
    assert "NEWBORN_FEVER" in risk.rule_names
    assert "navjaat" in risk.trigger_words
    assert "bukhar" in risk.trigger_words


def test_tb_missed_doses():
    res = parse_transcript("Anita, TB ki dawa chhodi hai, aaj samjhaya.")
    assert res.visit is not None
    risk = evaluate_risk(res.visit)
    assert risk.is_high_risk is True
    assert "TB_MISSED_DOSES" in risk.rule_names


def test_month_8_with_danger_sign():
    res = parse_transcript("Geeta Devi, aathva mahina, chakkar aa raha hai.")
    assert res.visit is not None
    risk = evaluate_risk(res.visit)
    assert risk.is_high_risk is True
    assert "LATE_PREGNANCY_DANGER_SIGN" in risk.rule_names
    assert "8 mahina" in risk.trigger_words
    assert "chakkar" in risk.trigger_words


def test_normal_visit_not_high_risk():
    visit = Visit(
        beneficiary="Rekha",
        visit_type="immunisation",
        pregnancy_month=5,
        symptoms=[],
        bp_status="normal",
        action_taken="TT / immunisation given",
        follow_up="tomorrow",
    )
    risk = evaluate_risk(visit)
    assert risk.is_high_risk is False
    assert risk.trigger_words == []
