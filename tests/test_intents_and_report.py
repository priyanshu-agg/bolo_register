"""Unit tests for intent detection and monthly reporting."""

from core.intents import detect_intent
from core.parser import Visit
from core.report import build_report_speech, compute_monthly_report


def test_detect_intent_confirm_roman_and_devanagari():
    assert detect_intent("sahi hai") == "confirm"
    assert detect_intent("हाँ, ठीक है") == "confirm"


def test_detect_intent_deny():
    assert detect_intent("galat hai") == "deny"
    assert detect_intent("nahi") == "deny"


def test_detect_intent_correction():
    visit = Visit(beneficiary="Sunita Devi", pregnancy_month=7, bp_status="high")
    assert detect_intent("nahi, aathva mahina", visit) == "correct"


def test_detect_intent_unclear():
    assert detect_intent("") == "unclear"
    assert detect_intent("mausam achha hai") == "unclear"


def test_compute_monthly_report_and_speech():
    entries = [
        {"visit_type": "pregnancy", "action_taken": "referred to PHC", "is_high_risk": True},
        {"visit_type": "newborn", "action_taken": "", "is_high_risk": False},
        {"visit_type": "immunisation", "action_taken": "TT / immunisation given", "is_high_risk": False},
    ]
    rep = compute_monthly_report(entries)
    assert rep.total_visits == 3
    assert rep.anc_visits == 1
    assert rep.referrals == 1
    assert rep.newborn_visits == 1
    assert rep.immunisation_visits == 1
    assert rep.high_risk_cases == 1
    assert rep.incentive_total == 300 + 100 + 250 + 100
    speech = build_report_speech(rep)
    assert "3 visit" in speech
    assert "750 rupaye" in speech
