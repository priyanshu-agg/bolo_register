"""Persistence layer for Bolo Register (st.session_state + data/entries.json)."""

from datetime import datetime
import json
from pathlib import Path
from typing import Any, Dict, List
import uuid

import streamlit as st

from core.parser import Visit
from core.risk import RiskAssessment

ENTRIES_FILE = Path("data/entries.json")


def _load_from_disk() -> List[Dict[str, Any]]:
    if not ENTRIES_FILE.exists():
        return []
    try:
        raw = ENTRIES_FILE.read_text(encoding="utf-8").strip()
        if not raw:
            return []
        data = json.loads(raw)
        if isinstance(data, list):
            return data
    except (OSError, json.JSONDecodeError):
        return []
    return []


def _save_to_disk(entries: List[Dict[str, Any]]) -> None:
    try:
        ENTRIES_FILE.parent.mkdir(parents=True, exist_ok=True)
        ENTRIES_FILE.write_text(
            json.dumps(entries, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    except OSError:
        # Keep working in session_state even if disk is read-only
        pass


def init_store() -> None:
    """Initialize entries and ANM alerts in session_state from disk."""
    if "entries" not in st.session_state:
        entries = _load_from_disk()
        st.session_state["entries"] = entries
        st.session_state["anm_alerts"] = [e for e in entries if e.get("is_high_risk")]
    elif "anm_alerts" not in st.session_state:
        st.session_state["anm_alerts"] = [
            e for e in st.session_state["entries"] if e.get("is_high_risk")
        ]


def get_entries() -> List[Dict[str, Any]]:
    init_store()
    return st.session_state["entries"]


def get_anm_alerts() -> List[Dict[str, Any]]:
    init_store()
    return st.session_state["anm_alerts"]


def save_visit(visit: Visit, risk: RiskAssessment) -> Dict[str, Any]:
    """Save a confirmed Visit + RiskAssessment to session_state and data/entries.json."""
    init_store()
    entry: Dict[str, Any] = {
        "id": str(uuid.uuid4())[:8],
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "beneficiary": visit.beneficiary,
        "visit_type": visit.visit_type,
        "pregnancy_month": visit.pregnancy_month,
        "symptoms": list(visit.symptoms),
        "bp_status": visit.bp_status,
        "action_taken": visit.action_taken,
        "follow_up": visit.follow_up,
        "is_high_risk": risk.is_high_risk,
        "risk_rules": list(risk.rule_names),
        "trigger_words": list(risk.trigger_words),
        "risk_reason_hi": risk.reason_hi,
        "raw_transcript": visit.raw_transcript,
    }

    st.session_state["entries"].insert(0, entry)
    if risk.is_high_risk:
        st.session_state["anm_alerts"].insert(0, entry)

    _save_to_disk(st.session_state["entries"])
    return entry
