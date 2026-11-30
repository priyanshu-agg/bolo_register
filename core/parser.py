"""Deterministic transcript parser for Bolo Register."""

from dataclasses import dataclass, field, replace
from difflib import SequenceMatcher
import re
from typing import Dict, List, Optional, Tuple

from core.glossary import KNOWN_DOMAIN_TOKENS, normalize_text
from data.beneficiaries import BENEFICIARIES


@dataclass
class Visit:
    beneficiary: str = ""
    visit_type: str = "pregnancy"  # pregnancy | immunisation | newborn | tb
    pregnancy_month: Optional[int] = None
    symptoms: List[str] = field(default_factory=list)
    bp_status: str = "normal"  # normal | high | low
    action_taken: str = ""
    follow_up: str = ""
    raw_transcript: str = ""
    normalized_transcript: str = ""


@dataclass
class ParseResult:
    status: str  # ok | no_name | ambiguous_name | multiple_patients | off_topic | unclear
    visit: Optional[Visit] = None
    ambiguous_candidates: List[str] = field(default_factory=list)
    unmatched_tokens: List[str] = field(default_factory=list)
    confidence_note: str = ""


MEDICAL_KEYWORDS = {
    "bp", "phc", "bheja", "refer", "sujan", "chakkar", "khoon", "mahina",
    "sir", "dard", "bukhar", "navjaat", "bachcha", "hil", "tb", "dawa",
    "chhodi", "tt", "injection", "teeka", "zyada", "kam",
}


def _ngrams(tokens: List[str], max_n: int = 3) -> List[str]:
    grams: List[str] = []
    n_tok = len(tokens)
    for n in range(1, min(max_n, n_tok) + 1):
        for i in range(n_tok - n + 1):
            grams.append(" ".join(tokens[i : i + n]))
    return grams


def match_beneficiaries(normalized: str, threshold: float = 0.70) -> Tuple[List[str], List[str]]:
    """
    Return (matched_names, ambiguous_candidates).
    Uses difflib SequenceMatcher with 0.70 threshold against seeded beneficiaries.
    """
    if not normalized:
        return [], []

    tokens = normalized.split()
    grams = _ngrams(tokens, max_n=3)

    # Special check for bare "sunita" without "devi" or "kumari"
    has_sunita = "sunita" in tokens
    has_devi = "devi" in tokens
    has_kumari = "kumari" in tokens
    if has_sunita and not has_devi and not has_kumari:
        return [], ["Sunita Devi", "Sunita Kumari"]

    # Check exact/substring matches first for all beneficiaries
    exact_hits: List[str] = []
    for ben in BENEFICIARIES:
        for alias in ben.aliases:
            alias_norm = alias.lower()
            if re.search(rf"(?:^|\s){re.escape(alias_norm)}(?:\s|$)", normalized):
                if ben.name not in exact_hits:
                    exact_hits.append(ben.name)
                break

    if len(exact_hits) > 1:
        return exact_hits, []
    if len(exact_hits) == 1:
        return exact_hits, []

    # Fuzzy match using difflib SequenceMatcher (>= 0.70)
    scored: Dict[str, float] = {}
    for ben in BENEFICIARIES:
        best = 0.0
        targets = [ben.name.lower()] + [a.lower() for a in ben.aliases]
        for gram in grams:
            if len(gram) < 4:
                continue
            # Never fuzzy-match pure domain/medical keywords (e.g. "mahina" vs "mina")
            gram_tokens = gram.split()
            if all(gt in KNOWN_DOMAIN_TOKENS or gt in MEDICAL_KEYWORDS or gt.isdigit() for gt in gram_tokens):
                continue
            for target in targets:
                ratio = SequenceMatcher(None, gram, target).ratio()
                if ratio > best:
                    best = ratio
        if best >= threshold:
            scored[ben.name] = best

    if not scored:
        return [], []

    sorted_hits = sorted(scored.items(), key=lambda x: x[1], reverse=True)
    # If top two are very close (within 0.05) and both are Sunita, treat as ambiguous
    if len(sorted_hits) >= 2 and abs(sorted_hits[0][1] - sorted_hits[1][1]) <= 0.05:
        top_names = [sorted_hits[0][0], sorted_hits[1][0]]
        if set(top_names) == {"Sunita Devi", "Sunita Kumari"}:
            return [], top_names
        # If two distinct non-Sunita names both scored >= 0.82, likely two patients
        if sorted_hits[0][1] >= 0.82 and sorted_hits[1][1] >= 0.82:
            return top_names, []

    return [sorted_hits[0][0]], []


def _extract_pregnancy_month(normalized: str) -> Optional[int]:
    # Match "<digit> mahina" or "mahina <digit>"
    m1 = re.search(r"\b(\d{1,2})\s+mahina\b", normalized)
    if m1:
        val = int(m1.group(1))
        if 1 <= val <= 10:
            return val
    m2 = re.search(r"\bmahina\s+(\d{1,2})\b", normalized)
    if m2:
        val = int(m2.group(1))
        if 1 <= val <= 10:
            return val
    return None


def _extract_bp_status(normalized: str) -> str:
    if "bp" not in normalized:
        return "normal"
    if re.search(r"\b(bp\s+\w*\s*zyada|zyada\s+bp)\b", normalized):
        return "high"
    if re.search(r"\b(bp\s+\w*\s*kam|kam\s+bp)\b", normalized):
        return "low"
    # Numeric BP like 150/90 or 140/90
    bp_num = re.search(r"\b(\d{2,3})\s*/\s*(\d{2,3})\b", normalized)
    if bp_num:
        sys_v, dia_v = int(bp_num.group(1)), int(bp_num.group(2))
        if sys_v >= 140 or dia_v >= 90:
            return "high"
        if sys_v < 90 or dia_v < 60:
            return "low"
    return "normal"


def _extract_symptoms(normalized: str) -> List[str]:
    found: List[str] = []
    if "pair sujan" in normalized:
        found.append("swelling (pair mein sujan)")
    elif "sujan" in normalized:
        found.append("swelling")

    if "chakkar" in normalized:
        found.append("dizziness (chakkar)")
    if "khoon" in normalized:
        found.append("bleeding (khoon)")
    if "tez sir dard" in normalized:
        found.append("severe headache")
    elif "sir dard" in normalized:
        found.append("headache")
    if "bukhar" in normalized:
        found.append("fever (bukhar)")
    if "bachcha hil nahi raha" in normalized or "hil nahi raha" in normalized:
        found.append("reduced fetal movement")
    if "dawa chhodi" in normalized:
        found.append("missed TB dose")
    return found


def _extract_visit_type(normalized: str, month: Optional[int]) -> str:
    if "navjaat" in normalized:
        return "newborn"
    if "tb" in normalized or "dawa chhodi" in normalized:
        return "tb"
    if "tt" in normalized or "teeka" in normalized or "injection" in normalized:
        return "immunisation"
    if month is not None or "mahina" in normalized or "bachcha" in normalized:
        return "pregnancy"
    return "pregnancy"


def _extract_action_taken(normalized: str) -> str:
    if "phc" in normalized and ("bheja" in normalized or "refer" in normalized):
        return "referred to PHC"
    if "phc" in normalized:
        return "referred to PHC"
    if "refer" in normalized:
        return "referred to PHC"
    if "tt" in normalized or "injection" in normalized or "teeka" in normalized:
        return "TT / immunisation given"
    return ""


def _extract_follow_up(normalized: str) -> str:
    if "aaj" in normalized:
        return "today"
    if "kal" in normalized:
        return "tomorrow"
    if "parso" in normalized:
        return "day after tomorrow"
    date_match = re.search(r"\b(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)\b", normalized)
    if date_match:
        return date_match.group(1)
    return ""


def _find_unmatched_tokens(normalized: str, matched_beneficiary: str) -> List[str]:
    name_tokens = set(matched_beneficiary.lower().split()) if matched_beneficiary else set()
    unmatched: List[str] = []
    for tok in normalized.split():
        if tok in KNOWN_DOMAIN_TOKENS or tok in name_tokens or tok.isdigit():
            continue
        if len(tok) > 1 and tok not in unmatched:
            unmatched.append(tok)
    return unmatched


def parse_transcript(transcript: str) -> ParseResult:
    """Parse a raw Hindi/Hinglish/dialect transcript into a Visit or structured failure."""
    normalized = normalize_text(transcript)
    tokens = normalized.split()

    if len(tokens) < 3:
        return ParseResult(status="unclear", confidence_note="under_3_words")

    matched_names, ambiguous = match_beneficiaries(normalized, threshold=0.70)

    if len(matched_names) > 1:
        return ParseResult(
            status="multiple_patients",
            ambiguous_candidates=matched_names,
        )

    if ambiguous:
        return ParseResult(
            status="ambiguous_name",
            ambiguous_candidates=ambiguous,
        )

    has_medical = any(tok in MEDICAL_KEYWORDS for tok in tokens)

    if not matched_names and not has_medical:
        return ParseResult(status="off_topic")

    if not matched_names:
        return ParseResult(status="no_name")

    beneficiary = matched_names[0]
    month = _extract_pregnancy_month(normalized)
    visit_type = _extract_visit_type(normalized, month)
    bp_status = _extract_bp_status(normalized)
    symptoms = _extract_symptoms(normalized)
    action_taken = _extract_action_taken(normalized)
    follow_up = _extract_follow_up(normalized)
    unmatched = _find_unmatched_tokens(normalized, beneficiary)

    visit = Visit(
        beneficiary=beneficiary,
        visit_type=visit_type,
        pregnancy_month=month,
        symptoms=symptoms,
        bp_status=bp_status,
        action_taken=action_taken,
        follow_up=follow_up,
        raw_transcript=transcript,
        normalized_transcript=normalized,
    )

    return ParseResult(
        status="ok",
        visit=visit,
        unmatched_tokens=unmatched,
    )


def apply_correction(visit: Visit, correction_text: str) -> Tuple[Visit, List[str]]:
    """
    Apply a partial voice correction (e.g. 'mahina aathva hai' or 'BP normal hai')
    to an existing Visit without overwriting unrelated fields.
    """
    normalized = normalize_text(correction_text)
    updated_fields: List[str] = []
    new_visit = replace(visit, symptoms=list(visit.symptoms))

    # 1. Beneficiary name change
    matched_names, _ = match_beneficiaries(normalized, threshold=0.75)
    if len(matched_names) == 1 and matched_names[0] != visit.beneficiary:
        new_visit.beneficiary = matched_names[0]
        updated_fields.append("beneficiary")

    # 2. Pregnancy month change
    new_month = _extract_pregnancy_month(normalized)
    if new_month is not None:
        new_visit.pregnancy_month = new_month
        updated_fields.append("pregnancy_month")

    # 3. BP status change
    if "bp" in normalized:
        if "normal" in normalized or "theek" in normalized or "sahi" in normalized:
            new_visit.bp_status = "normal"
            updated_fields.append("bp_status")
        else:
            bp_st = _extract_bp_status(normalized)
            if bp_st != "normal" or "kam" in normalized or "zyada" in normalized:
                new_visit.bp_status = bp_st
                updated_fields.append("bp_status")

    # 4. Symptoms addition/replacement if symptom words appear
    new_symptoms = _extract_symptoms(normalized)
    if new_symptoms:
        for sym in new_symptoms:
            if sym not in new_visit.symptoms:
                new_visit.symptoms.append(sym)
        updated_fields.append("symptoms")

    # 5. Action taken
    new_action = _extract_action_taken(normalized)
    if new_action:
        new_visit.action_taken = new_action
        updated_fields.append("action_taken")

    # 6. Follow up
    new_follow = _extract_follow_up(normalized)
    if new_follow:
        new_visit.follow_up = new_follow
        updated_fields.append("follow_up")

    # 7. Visit type
    if any(k in normalized for k in ("navjaat", "tb", "tt", "teeka")):
        new_visit.visit_type = _extract_visit_type(normalized, new_visit.pregnancy_month)
        updated_fields.append("visit_type")

    return new_visit, updated_fields
