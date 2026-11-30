"""Deterministic high-risk rules engine for Bolo Register."""

from dataclasses import dataclass, field
from typing import List

from core.parser import Visit


@dataclass
class RiskAssessment:
    is_high_risk: bool = False
    rule_name: str = ""
    rule_names: List[str] = field(default_factory=list)
    trigger_words: List[str] = field(default_factory=list)
    reason_hi: str = ""


def evaluate_risk(visit: Visit) -> RiskAssessment:
    """
    Evaluate deterministic maternal, newborn, and TB high-risk rules.
    Never relies on an LLM. Returns matched rule names and trigger words.
    """
    rules: List[str] = []
    triggers: List[str] = []
    reasons: List[str] = []

    sym_text = " ".join(visit.symptoms).lower()
    norm = (visit.normalized_transcript or "").lower()

    has_swelling = "swelling" in sym_text or "sujan" in norm
    has_headache = "headache" in sym_text or "sir dard" in norm
    has_severe_headache = "severe headache" in sym_text or "tez sir dard" in norm
    has_bleeding = "bleeding" in sym_text or "khoon" in norm
    has_dizziness = "dizziness" in sym_text or "chakkar" in norm
    has_fever = "fever" in sym_text or "bukhar" in norm
    has_reduced_fm = "reduced fetal movement" in sym_text or "hil nahi raha" in norm
    has_missed_tb = "missed tb dose" in sym_text or "dawa chhodi" in norm

    def add_trigger(word: str) -> None:
        if word not in triggers:
            triggers.append(word)

    # 1. High BP together with swelling or headache
    if visit.bp_status == "high" and (has_swelling or has_headache):
        rules.append("HIGH_BP_WITH_SWELLING_OR_HEADACHE")
        add_trigger("BP zyada")
        if has_swelling:
            add_trigger("sujan")
        if has_headache:
            add_trigger("sir dard")
        reasons.append("BP zyada ke saath sujan ya sir dard (preeclampsia khatra)")

    # 2. Bleeding (khoon / रक्तस्राव)
    if has_bleeding:
        rules.append("BLEEDING_DANGER_SIGN")
        add_trigger("khoon")
        reasons.append("Raktasrav / khoon aana")

    # 3. Severe headache
    if has_severe_headache:
        rules.append("SEVERE_HEADACHE")
        add_trigger("tez sir dard")
        reasons.append("Tez sir dard")

    # 4. Reduced fetal movement
    if has_reduced_fm:
        rules.append("REDUCED_FETAL_MOVEMENT")
        add_trigger("bachcha hil nahi raha")
        reasons.append("Bachche ki movement kam")

    # 5. Newborn fever
    if visit.visit_type == "newborn" and has_fever:
        rules.append("NEWBORN_FEVER")
        add_trigger("navjaat")
        add_trigger("bukhar")
        reasons.append("Navjaat shishu ko bukhar")

    # 6. TB patient missing doses
    if has_missed_tb:
        rules.append("TB_MISSED_DOSES")
        add_trigger("TB")
        add_trigger("dawa chhodi")
        reasons.append("TB mareez ne dawa chhodi")

    # 7. Month >= 8 with any danger sign
    any_danger_sign = (
        visit.bp_status == "high"
        or has_swelling
        or has_headache
        or has_dizziness
        or has_bleeding
        or has_fever
        or has_reduced_fm
    )
    if visit.pregnancy_month is not None and visit.pregnancy_month >= 8 and any_danger_sign:
        rules.append("LATE_PREGNANCY_DANGER_SIGN")
        add_trigger(f"{visit.pregnancy_month} mahina")
        if has_dizziness:
            add_trigger("chakkar")
        if has_fever:
            add_trigger("bukhar")
        if visit.bp_status == "high":
            add_trigger("BP zyada")
        if has_swelling:
            add_trigger("sujan")
        if has_headache:
            add_trigger("sir dard")
        reasons.append(f"{visit.pregnancy_month}vein mahine mein khatre ka lakshan")

    if not rules:
        return RiskAssessment(is_high_risk=False)

    return RiskAssessment(
        is_high_risk=True,
        rule_name=", ".join(rules),
        rule_names=rules,
        trigger_words=triggers,
        reason_hi="; ".join(reasons),
    )
