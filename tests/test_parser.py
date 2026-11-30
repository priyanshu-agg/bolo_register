"""Unit tests for glossary normalization and deterministic parser."""

from core.glossary import normalize_text
from core.parser import apply_correction, parse_transcript


def test_normalize_devanagari_and_mixed():
    raw = "सुनीता देवी, सातवां महीना, बीपी ज़्यादा, पैरों में सूजन, कल पीएचसी भेजा।"
    norm = normalize_text(raw)
    assert "sunita devi" in norm
    assert "7 mahina" in norm
    assert "bp zyada" in norm
    assert "pair sujan" in norm
    assert "kal" in norm
    assert "phc" in norm
    assert "bheja" in norm


def test_parse_clean_pregnancy_visit():
    res = parse_transcript("Sunita Devi, saatva mahina, BP zyada, pair mein sujan, kal PHC bheja.")
    assert res.status == "ok"
    assert res.visit is not None
    assert res.visit.beneficiary == "Sunita Devi"
    assert res.visit.visit_type == "pregnancy"
    assert res.visit.pregnancy_month == 7
    assert res.visit.bp_status == "high"
    assert "swelling (pair mein sujan)" in res.visit.symptoms
    assert res.visit.action_taken == "referred to PHC"
    assert res.visit.follow_up == "tomorrow"


def test_parse_bhojpuri_dialect():
    res = parse_transcript("Geeta Devi hamar gaon baa, aathva mahina, chakkar aawat baa, aaj PHC bhejwa.")
    assert res.status == "ok"
    assert res.visit is not None
    assert res.visit.beneficiary == "Geeta Devi"
    assert res.visit.pregnancy_month == 8
    assert "dizziness (chakkar)" in res.visit.symptoms
    assert res.visit.action_taken == "referred to PHC"
    assert res.visit.follow_up == "today"


def test_parse_ambiguous_sunita():
    res = parse_transcript("Sunita, saatva mahina, BP zyada hai.")
    assert res.status == "ambiguous_name"
    assert set(res.ambiguous_candidates) == {"Sunita Devi", "Sunita Kumari"}


def test_parse_two_patients():
    res = parse_transcript("Sunita Devi aur Geeta Devi ka BP check kiya.")
    assert res.status == "multiple_patients"


def test_parse_off_topic():
    res = parse_transcript("Aaj mausam bahut achha hai chalo chai peete hain.")
    assert res.status == "off_topic"


def test_parse_under_3_words():
    res = parse_transcript("hmmm shor")
    assert res.status == "unclear"


def test_apply_correction_only_updates_month():
    res = parse_transcript("Sunita Devi, saatva mahina, BP zyada, pair mein sujan, kal PHC bheja.")
    assert res.visit is not None
    updated, fields = apply_correction(res.visit, "nahi, aathva mahina")
    assert fields == ["pregnancy_month"]
    assert updated.pregnancy_month == 8
    assert updated.beneficiary == "Sunita Devi"
    assert updated.bp_status == "high"
    assert updated.action_taken == "referred to PHC"
