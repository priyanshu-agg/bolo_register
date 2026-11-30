"""Intent detection for REVIEW and CORRECTING states."""

import re
from core.glossary import normalize_text
from core.parser import apply_correction, Visit

CONFIRM_PHRASES = {
    "sahi hai",
    "sahi",
    "haan",
    "han",
    "ha",
    "haan ji",
    "ji haan",
    "theek hai",
    "thik hai",
    "theek",
    "thik",
    "bilkul",
    "ok",
    "okay",
    "yes",
    "save",
    "darj karo",
    "darj karein",
}

DENY_PHRASES = {
    "galat hai",
    "galat",
    "nahi",
    "na",
    "no",
    "mat karo",
    "badalna hai",
    "badlo",
}


def detect_intent(transcript: str, current_visit: Visit | None = None) -> str:
    """
    Detect user intent during REVIEW / CORRECTING:
    Returns one of: 'confirm' | 'deny' | 'correct' | 'unclear'
    """
    raw = (transcript or "").strip()
    if not raw:
        return "unclear"

    # Check Devanagari confirm/deny before normalization too
    if any(p in raw for p in ("सही है", "हाँ", "हां", "ठीक है")):
        return "confirm"

    norm = normalize_text(raw)
    if not norm:
        return "unclear"

    # Check if there is a concrete field correction in the utterance
    if current_visit is not None:
        _, updated_fields = apply_correction(current_visit, raw)
        if updated_fields:
            return "correct"

    # Exact or contained confirm phrases
    for phrase in CONFIRM_PHRASES:
        if re.search(rf"(?:^|\s){re.escape(phrase)}(?:\s|$)", norm):
            # Make sure it's not "sahi nahi hai"
            if "nahi" not in norm and "galat" not in norm:
                return "confirm"

    # Exact or contained deny phrases
    for phrase in DENY_PHRASES:
        if re.search(rf"(?:^|\s){re.escape(phrase)}(?:\s|$)", norm):
            return "deny"

    return "unclear"
