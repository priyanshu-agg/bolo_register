"""Bolo Register — Voice-first record-keeping assistant for ASHA workers."""

import html
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid

import streamlit as st
import streamlit.components.v1 as components

from core.glossary import normalize_text
from core.intents import detect_intent
from core.llm_optional import (
    get_ai_provider,
    has_ai_key,
    transcribe_audio_optional,
)
from core.parser import ParseResult, Visit, apply_correction, parse_transcript
from core.phrases import (
    PHRASE_GREETING,
    PHRASE_MIC_UNSUPPORTED,
    PHRASE_NAME_NOT_FOUND,
    PHRASE_NETWORK_RETRY,
    PHRASE_OFF_TOPIC,
    PHRASE_SAVED,
    PHRASE_TWO_PATIENTS,
    PHRASE_UNCLEAR,
    PHRASE_WHAT_TO_CHANGE,
    build_readback,
    phrase_close_names,
)
from core.report import INCENTIVE_RATES, build_report_speech, compute_monthly_report
from core.risk import RiskAssessment, evaluate_risk
from core.store import get_anm_alerts, get_entries, init_store, save_visit
from data.beneficiaries import BENEFICIARIES
from data.demo_utterances import DEMO_UTTERANCES

st.set_page_config(
    page_title="Bolo Register — ASHA Voice Assistant",
    page_icon="🩺",
    layout="centered",
)

COMPONENT_DIR = Path(__file__).parent / "voice_component"
bolo_voice = components.declare_component("bolo_voice", path=str(COMPONENT_DIR))


def inject_styles() -> None:
    st.markdown(
        """
        <style>
        .stApp {
            background-color: #FFFFFF;
            color: #1B1F1D;
        }
        .header-bar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 10px;
            padding: 12px 16px;
            background: #F4F8F4;
            border: 1.5px solid #C8E6C9;
            border-radius: 16px;
            margin-bottom: 12px;
        }
        .brand-title {
            font-size: 26px;
            font-weight: 800;
            color: #2E7D32;
            margin: 0;
        }
        .brand-sub {
            font-size: 15px;
            color: #3E5342;
            margin: 2px 0 0 0;
        }
        .badge-muted {
            font-size: 13px;
            font-weight: 600;
            color: #4E5D52;
            background: #E8ECE9;
            padding: 5px 11px;
            border-radius: 999px;
            border: 1px solid #CFD8D1;
        }
        .badge-ai {
            font-size: 13px;
            font-weight: 600;
            color: #1B5E20;
            background: #E8F5E9;
            padding: 5px 11px;
            border-radius: 999px;
            border: 1px solid #A5D6A7;
        }
        .privacy-pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            font-size: 14px;
            font-weight: 600;
            color: #2E7D32;
            background: #E8F5E9;
            padding: 6px 12px;
            border-radius: 999px;
            margin-bottom: 10px;
        }
        .spoken-banner {
            background: #E8F5E9;
            border-left: 6px solid #2E7D32;
            border-radius: 14px;
            padding: 14px 18px;
            font-size: 22px;
            font-weight: 700;
            color: #1B3B1E;
            margin: 10px 0 14px 0;
            line-height: 1.4;
        }
        .risk-banner {
            background: #FFEBEE;
            border: 2px solid #C62828;
            border-left: 8px solid #C62828;
            border-radius: 14px;
            padding: 14px 18px;
            color: #8E0000;
            margin: 12px 0;
        }
        .risk-title {
            font-size: 22px;
            font-weight: 800;
            margin-bottom: 6px;
        }
        .risk-detail {
            font-size: 18px;
            line-height: 1.4;
        }
        .entry-card {
            background: #FFFFFF;
            border: 2px solid #A5D6A7;
            border-radius: 16px;
            padding: 16px 18px;
            margin: 12px 0;
            box-shadow: 0 2px 10px rgba(46, 125, 50, 0.08);
        }
        .entry-card-title {
            font-size: 21px;
            font-weight: 800;
            color: #2E7D32;
            margin-bottom: 10px;
        }
        .entry-row {
            font-size: 20px;
            margin: 6px 0;
            line-height: 1.4;
        }
        .transcript-box {
            background: #FAFAFA;
            border: 1.5px solid #D5DED7;
            border-radius: 12px;
            padding: 12px 14px;
            font-size: 20px;
            line-height: 1.5;
            margin: 8px 0;
        }
        .hl-warn {
            background: #FFF176;
            padding: 1px 5px;
            border-radius: 5px;
            font-weight: 600;
        }
        .small-entry {
            background: #F4F8F4;
            border: 1px solid #C8E6C9;
            border-radius: 12px;
            padding: 10px 14px;
            margin: 6px 0;
            font-size: 16px;
        }
        .alert-card {
            background: #FFF5F5;
            border: 2px solid #E53935;
            border-left: 8px solid #B71C1C;
            border-radius: 14px;
            padding: 14px 16px;
            margin-bottom: 12px;
            font-size: 19px;
        }
        .stTabs [data-baseweb="tab"] {
            font-size: 18px;
            font-weight: 700;
            padding: 10px 16px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_state() -> None:
    init_store()
    defaults = {
        "conv_state": "IDLE",  # IDLE | LISTENING | REVIEW | CORRECTING | SAVED
        "spoken_text": PHRASE_GREETING,
        "speak_id": str(uuid.uuid4()),
        "last_voice_id": None,
        "current_visit": None,
        "current_risk": None,
        "unmatched_tokens": [],
        "fail_count": 0,
        "network_retries": 0,
        "show_fallback": False,
        "show_name_cards": False,
        "ambiguous_names": [],
        "pending_raw_for_name": "",
        "last_transcript": "",
        "last_confidence": 1.0,
        "noise_test": False,
        "anm_help_note": "",
        "demo_log": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def set_spoken(text: str) -> None:
    st.session_state["spoken_text"] = text
    st.session_state["speak_id"] = str(uuid.uuid4())


def reset_to_idle(spoken_line: str = PHRASE_GREETING) -> None:
    st.session_state["conv_state"] = "IDLE"
    st.session_state["current_visit"] = None
    st.session_state["current_risk"] = None
    st.session_state["unmatched_tokens"] = []
    st.session_state["show_name_cards"] = False
    st.session_state["ambiguous_names"] = []
    st.session_state["pending_raw_for_name"] = ""
    st.session_state["fail_count"] = 0
    set_spoken(spoken_line)


def highlight_transcript(raw_text: str, unmatched: List[str], low_conf: bool) -> str:
    if not raw_text:
        return ""
    unmatched_set = {u.lower() for u in unmatched}
    rendered: List[str] = []
    for word in raw_text.split():
        clean_w = normalize_text(word)
        safe_w = html.escape(word)
        if low_conf or (clean_w and clean_w in unmatched_set):
            rendered.append(f'<span class="hl-warn">{safe_w}</span>')
        else:
            rendered.append(safe_w)
    return " ".join(rendered)


def _enter_review(visit: Visit, unmatched: List[str]) -> None:
    risk = evaluate_risk(visit)
    st.session_state["current_visit"] = visit
    st.session_state["current_risk"] = risk
    st.session_state["unmatched_tokens"] = unmatched
    st.session_state["conv_state"] = "REVIEW"
    st.session_state["show_name_cards"] = False
    st.session_state["ambiguous_names"] = []
    st.session_state["pending_raw_for_name"] = ""
    st.session_state["fail_count"] = 0
    set_spoken(build_readback(visit, risk))


def _resolve_picked_name(picked_name: str) -> None:
    pending_raw = st.session_state.get("pending_raw_for_name") or ""
    if pending_raw:
        combined = f"{picked_name}, {pending_raw}"
        res = parse_transcript(combined)
        if res.status == "ok" and res.visit is not None:
            _enter_review(res.visit, res.unmatched_tokens)
            return
    visit = Visit(beneficiary=picked_name, raw_transcript=pending_raw or picked_name)
    _enter_review(visit, [])


def process_utterance(transcript: str, confidence: float = 0.9, error: Optional[str] = None) -> None:
    """Central conversation state machine driven by voice (or fallback/demo)."""
    st.session_state["anm_help_note"] = ""

    # Inject garbled input when Noise test toggle is enabled
    if st.session_state.get("noise_test") and not error:
        transcript = "hmmm... shor... kuch..."
        confidence = 0.35

    # 1. Hardware / browser / network errors
    if error in ("not-allowed", "service-not-allowed", "unsupported"):
        st.session_state["show_fallback"] = True
        set_spoken(PHRASE_MIC_UNSUPPORTED)
        return

    if error == "network":
        st.session_state["network_retries"] += 1
        if st.session_state["network_retries"] <= 1:
            set_spoken(PHRASE_NETWORK_RETRY)
        else:
            st.session_state["show_fallback"] = True
            set_spoken(PHRASE_MIC_UNSUPPORTED)
        return

    st.session_state["network_retries"] = 0

    clean_txt = (transcript or "").strip()
    st.session_state["last_transcript"] = clean_txt
    st.session_state["last_confidence"] = confidence

    # 2. Silence / low confidence
    if error == "no-speech" or not clean_txt or confidence < 0.6:
        st.session_state["fail_count"] += 1
        set_spoken(PHRASE_UNCLEAR)
        if st.session_state["fail_count"] >= 2:
            st.session_state["show_fallback"] = True
        return

    state = st.session_state["conv_state"]

    # 3. If waiting for disambiguation between close names (e.g., Sunita Devi vs Sunita Kumari)
    if st.session_state.get("ambiguous_names"):
        low = clean_txt.lower()
        for cand in st.session_state["ambiguous_names"]:
            if cand.lower() in low or cand.split()[-1].lower() in low:
                _resolve_picked_name(cand)
                return
        set_spoken(phrase_close_names(st.session_state["ambiguous_names"]))
        return

    # 4. REVIEW or CORRECTING state -> intent detection
    if state in ("REVIEW", "CORRECTING") and st.session_state["current_visit"] is not None:
        current_visit: Visit = st.session_state["current_visit"]
        intent = detect_intent(clean_txt, current_visit)

        if intent == "confirm":
            current_risk: RiskAssessment = st.session_state["current_risk"] or evaluate_risk(current_visit)
            save_visit(current_visit, current_risk)
            st.session_state["conv_state"] = "SAVED"
            st.session_state["current_visit"] = None
            st.session_state["current_risk"] = None
            set_spoken(PHRASE_SAVED)
            return

        if intent == "deny":
            st.session_state["conv_state"] = "CORRECTING"
            set_spoken(PHRASE_WHAT_TO_CHANGE)
            return

        if intent == "correct":
            updated_visit, updated_fields = apply_correction(current_visit, clean_txt)
            if updated_fields:
                _enter_review(updated_visit, [])
                return

        st.session_state["fail_count"] += 1
        set_spoken(PHRASE_UNCLEAR)
        if st.session_state["fail_count"] >= 2:
            st.session_state["show_fallback"] = True
        return

    # 5. IDLE / LISTENING / SAVED -> parse new visit
    st.session_state["conv_state"] = "LISTENING"
    res: ParseResult = parse_transcript(clean_txt)

    if res.status == "unclear":
        st.session_state["fail_count"] += 1
        set_spoken(PHRASE_UNCLEAR)
        if st.session_state["fail_count"] >= 2:
            st.session_state["show_fallback"] = True
        return

    if res.status == "off_topic":
        st.session_state["fail_count"] += 1
        set_spoken(PHRASE_OFF_TOPIC)
        return

    if res.status == "multiple_patients":
        st.session_state["ambiguous_names"] = res.ambiguous_candidates
        st.session_state["pending_raw_for_name"] = clean_txt
        st.session_state["show_name_cards"] = True
        set_spoken(PHRASE_TWO_PATIENTS)
        return

    if res.status == "ambiguous_name":
        st.session_state["ambiguous_names"] = res.ambiguous_candidates
        st.session_state["pending_raw_for_name"] = clean_txt
        st.session_state["show_name_cards"] = True
        set_spoken(phrase_close_names(res.ambiguous_candidates))
        return

    if res.status == "no_name":
        st.session_state["pending_raw_for_name"] = clean_txt
        st.session_state["show_name_cards"] = True
        set_spoken(PHRASE_NAME_NOT_FOUND)
        return

    if res.status == "ok" and res.visit is not None:
        _enter_review(res.visit, res.unmatched_tokens)


def render_entry_card(visit: Visit, risk: RiskAssessment) -> None:
    month_str = f"{visit.pregnancy_month} mahina" if visit.pregnancy_month else "—"
    sym_str = ", ".join(visit.symptoms) if visit.symptoms else "Koi vishesh lakshan nahi"
    action_str = visit.action_taken or "—"
    follow_str = visit.follow_up or "—"

    st.markdown(
        f"""
        <div class="entry-card">
          <div class="entry-card-title">Visit Summary / विज़िट सारांश</div>
          <div class="entry-row"><b>Naam:</b> {html.escape(visit.beneficiary)}</div>
          <div class="entry-row"><b>Prakar (Type):</b> {html.escape(visit.visit_type)}</div>
          <div class="entry-row"><b>Mahina (Month):</b> {html.escape(month_str)}</div>
          <div class="entry-row"><b>BP:</b> {html.escape(visit.bp_status)}</div>
          <div class="entry-row"><b>Lakshan (Symptoms):</b> {html.escape(sym_str)}</div>
          <div class="entry-row"><b>Kadam (Action):</b> {html.escape(action_str)}</div>
          <div class="entry-row"><b>Follow-up:</b> {html.escape(follow_str)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if risk.is_high_risk:
        triggers_str = ", ".join(risk.trigger_words)
        st.markdown(
            f"""
            <div class="risk-banner">
              <div class="risk-title">⚠️ HIGH RISK / उच्च जोखिम</div>
              <div class="risk-detail">
                <b>Rule:</b> {html.escape(risk.rule_name)}<br/>
                <b>Trigger words:</b> {html.escape(triggers_str)}<br/>
                <b>Karan:</b> {html.escape(risk.reason_hi)}
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def render_bolo_tab() -> None:
    st.markdown(
        '<div class="privacy-pill">🔒 Sirf aapke health system ko jaata hai. (Data stays on device)</div>',
        unsafe_allow_html=True,
    )

    # Spoken line shown in large 20px+ text
    st.markdown(
        f'<div class="spoken-banner">🗣️ {html.escape(st.session_state["spoken_text"])}</div>',
        unsafe_allow_html=True,
    )

    # Voice component (mic + TTS)
    voice_val = bolo_voice(
        speak_text=st.session_state["spoken_text"],
        speak_id=st.session_state["speak_id"],
        key="bolo_voice_widget",
    )

    if isinstance(voice_val, dict) and voice_val.get("id"):
        if voice_val["id"] != st.session_state["last_voice_id"]:
            st.session_state["last_voice_id"] = voice_val["id"]
            process_utterance(
                transcript=voice_val.get("transcript", ""),
                confidence=float(voice_val.get("confidence", 0.0)),
                error=voice_val.get("error"),
            )
            st.rerun()

    # Optional Whisper audio_input ONLY if GROQ_API_KEY or OPENAI_API_KEY is present
    if has_ai_key():
        provider = get_ai_provider()
        with st.expander(f"✨ AI Upgrade Active ({provider}): Whisper Audio Input", expanded=False):
            audio_file = st.audio_input("Record voice (optional Whisper upgrade)")
            if audio_file is not None and st.button("Transcribe with Whisper"):
                txt = transcribe_audio_optional(audio_file.getvalue(), audio_file.name)
                if txt:
                    process_utterance(txt, confidence=0.95)
                    st.rerun()
                else:
                    st.warning("Whisper transcription failed; Web Speech mic still works.")

    # Noise test toggle
    st.session_state["noise_test"] = st.toggle(
        "🔊 Noise test (garbled audio recovery demo)",
        value=st.session_state["noise_test"],
    )

    # Highlighted transcript display
    if st.session_state["last_transcript"]:
        low_conf = st.session_state["last_confidence"] < 0.6
        hl_html = highlight_transcript(
            st.session_state["last_transcript"],
            st.session_state["unmatched_tokens"],
            low_conf,
        )
        st.markdown(
            f'<div class="transcript-box"><b>Aapne kaha:</b> {hl_html}</div>',
            unsafe_allow_html=True,
        )

    # Big tap cards when name is missing or ambiguous
    if st.session_state["show_name_cards"] or st.session_state["ambiguous_names"]:
        st.markdown("### Kiska naam darj karein? (Tap karein)")
        candidates = st.session_state["ambiguous_names"] or [b.name for b in BENEFICIARIES]
        cols = st.columns(2)
        for idx, name in enumerate(candidates):
            with cols[idx % 2]:
                if st.button(f"👩 {name}", key=f"pick_{name}", use_container_width=True):
                    _resolve_picked_name(name)
                    st.rerun()

    # Current entry card + optional tap confirm/correct (voice is primary, tap is backup)
    if st.session_state["current_visit"] is not None:
        visit: Visit = st.session_state["current_visit"]
        risk: RiskAssessment = st.session_state["current_risk"] or evaluate_risk(visit)
        render_entry_card(visit, risk)

        c1, c2, c3 = st.columns(3)
        with c1:
            if st.button("✅ Sahi hai (Save)", use_container_width=True, type="primary"):
                process_utterance("sahi hai", confidence=1.0)
                st.rerun()
        with c2:
            if st.button("✏️ Badalna hai", use_container_width=True):
                process_utterance("galat hai", confidence=1.0)
                st.rerun()
        with c3:
            if st.button("🔄 Naya shuru karein", use_container_width=True):
                reset_to_idle()
                st.rerun()

    if st.session_state["conv_state"] == "SAVED":
        st.success("✅ Visit register mein darj ho gayi hai!")
        if st.button("➕ Agli visit darj karein", use_container_width=True):
            reset_to_idle()
            st.rerun()

    # Fallback panel after 2 failures or mic error
    if st.session_state["show_fallback"] or st.session_state["fail_count"] >= 2:
        st.warning("Mic mein dikkat ho rahi hai? Neeche se sample chunein ya likh kar darj karein:")
        for item in DEMO_UTTERANCES[:3]:
            if st.button(f"🗣️ {item['transcript']}", key=f"fb_{item['id']}", use_container_width=True):
                process_utterance(item["transcript"], confidence=0.95)
                st.rerun()

        if st.button("📞 ANM se poochho (Simulated)", use_container_width=True):
            st.session_state["anm_help_note"] = (
                "ANM Didi ko sandesh bheja gaya: 'Sunita Devi ya gaon ki visit mein madad chahiye.'"
            )
        if st.session_state["anm_help_note"]:
            st.info(st.session_state["anm_help_note"])

        with st.form("fallback_text_form", clear_on_submit=True):
            typed = st.text_input("Ya yahan likhein (fallback):")
            submitted = st.form_submit_button("Bhejein")
            if submitted and typed.strip():
                process_utterance(typed.strip(), confidence=0.95)
                st.rerun()

    # Demo mode expander (collapsed by default)
    with st.expander("🎬 Mic nahi chal raha? Demo", expanded=False):
        st.write("Yeh demo wahi voice pipeline chalata hai — 5 sample utterances ke saath:")
        if st.button("▶️ Play demo (Run all 5 utterances)", use_container_width=True, type="primary"):
            reset_to_idle()
            logs: List[str] = []
            for item in DEMO_UTTERANCES:
                txt = item["transcript"]
                conf = 0.35 if item["id"] == "demo-3" else 0.95
                #Temporarily bypass noise_test toggle inside scripted demo
                prev_noise = st.session_state["noise_test"]
                st.session_state["noise_test"] = False
                process_utterance(txt, confidence=conf)
                st.session_state["noise_test"] = prev_noise

                logs.append(f"**{item['label']}**: `{txt}` -> _{st.session_state['spoken_text']}_")
                # Confirm after final newborn visit or clean visit if in REVIEW
                if item["id"] in ("demo-4", "demo-5") and st.session_state["conv_state"] == "REVIEW":
                    process_utterance("sahi hai", confidence=1.0)
                    logs.append("↳ **Confirmed (`sahi hai`)**: _Darj ho gaya._")
                    reset_to_idle()
            st.session_state["demo_log"] = logs
            st.rerun()

        if st.session_state["demo_log"]:
            for line in st.session_state["demo_log"]:
                st.markdown(line)

        st.divider()
        st.caption("Ya ek-ek karke chalayein:")
        for item in DEMO_UTTERANCES:
            if st.button(item["label"], key=f"demo_step_{item['id']}", use_container_width=True):
                conf = 0.35 if item["id"] == "demo-3" else 0.95
                process_utterance(item["transcript"], confidence=conf)
                st.rerun()

    # Last 3 saved entries shown small
    entries = get_entries()
    if entries:
        st.markdown("#### Haal ki 3 entries (Last 3 saved)")
        for e in entries[:3]:
            risk_tag = "🔴 HIGH RISK" if e.get("is_high_risk") else "🟢 Normal"
            month_part = f" | {e['pregnancy_month']}m" if e.get("pregnancy_month") else ""
            st.markdown(
                f'<div class="small-entry"><b>{html.escape(e["beneficiary"])}</b> '
                f'({html.escape(e["visit_type"])}{month_part}) — {risk_tag} '
                f'<br/><small>{html.escape(e["timestamp"])} | {html.escape(e.get("action_taken") or "—")}</small></div>',
                unsafe_allow_html=True,
            )


def render_register_tab() -> None:
    st.subheader("📋 Register (Darj Visits)")
    entries = get_entries()
    if not entries:
        st.info("Abhi koi visit darj nahi hui hai. 'Bolo' tab mein bolkar darj karein.")
        return

    filter_type = st.selectbox(
        "Visit type chunein (Filter)",
        options=["all", "pregnancy", "newborn", "immunisation", "tb"],
    )
    filtered = entries if filter_type == "all" else [e for e in entries if e.get("visit_type") == filter_type]

    if not filtered:
        st.info("Is category mein koi entry nahi hai.")
        return

    rows: List[Dict[str, Any]] = []
    for e in filtered:
        rows.append(
            {
                "Samay": e.get("timestamp", ""),
                "Naam": e.get("beneficiary", ""),
                "Prakar": e.get("visit_type", ""),
                "Mahina": e.get("pregnancy_month") or "—",
                "BP": e.get("bp_status", ""),
                "Lakshan": ", ".join(e.get("symptoms") or []) or "—",
                "Kadam": e.get("action_taken") or "—",
                "Risk": "HIGH RISK" if e.get("is_high_risk") else "Normal",
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)


def render_report_tab() -> None:
    st.subheader("📊 Mahine ka hisaab (Month-end Report)")
    entries = get_entries()
    report = compute_monthly_report(entries)

    c1, c2 = st.columns(2)
    c1.metric("ANC Visits (Garbhavati)", report.anc_visits)
    c2.metric("PHC Referrals", report.referrals)
    c3, c4 = st.columns(2)
    c3.metric("Newborn Visits (Navjaat)", report.newborn_visits)
    c4.metric("High-Risk Cases", report.high_risk_cases)

    st.markdown(
        f"""
        <div class="entry-card">
          <div class="entry-card-title">💰 Kul Incentive (Bhatta): ₹{report.incentive_total}</div>
          <div class="entry-row">Kul darj visits: {report.total_visits}</div>
          <div style="font-size:15px; color:#4E5D52; margin-top:8px;">
            Rates: Pregnancy ₹{INCENTIVE_RATES['pregnancy']}, Newborn ₹{INCENTIVE_RATES['newborn']},
            Immunisation ₹{INCENTIVE_RATES['immunisation']}, TB ₹{INCENTIVE_RATES['tb']},
            PHC Referral bonus ₹{INCENTIVE_RATES['referral_bonus']}
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("🔊 Sunao (Read report aloud)", use_container_width=True, type="primary"):
        speech = build_report_speech(report)
        set_spoken(speech)
        st.info(f"🗣️ {speech}")


def render_alerts_tab() -> None:
    st.subheader("🚨 ANM Alerts (High-Risk Cases)")
    alerts = get_anm_alerts()
    if not alerts:
        st.success("Abhi koi high-risk alert nahi hai.")
        return

    for a in alerts:
        triggers = ", ".join(a.get("trigger_words") or [])
        rules = ", ".join(a.get("risk_rules") or [])
        st.markdown(
            f"""
            <div class="alert-card">
              <b>⚠️ {html.escape(a.get('beneficiary', ''))}</b>
              — <small>{html.escape(a.get('timestamp', ''))}</small><br/>
              <b>Rule:</b> {html.escape(rules)}<br/>
              <b>Trigger words:</b> {html.escape(triggers)}<br/>
              <b>Karan:</b> {html.escape(a.get('risk_reason_hi', ''))}<br/>
              <b>Kadam:</b> {html.escape(a.get('action_taken') or 'PHC referral pending')}
            </div>
            """,
            unsafe_allow_html=True,
        )


def main() -> None:
    inject_styles()
    init_state()

    ai_badge = (
        f'<span class="badge-ai">AI upgrade: {get_ai_provider()} active</span>'
        if has_ai_key()
        else '<span class="badge-muted">AI upgrade: key not set</span>'
    )

    st.markdown(
        f"""
        <div class="header-bar">
          <div>
            <div class="brand-title">🩺 Bolo Register</div>
            <div class="brand-sub">ASHA Didi ka Voice Register — Bolkar darj karein</div>
          </div>
          {ai_badge}
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_bolo, tab_reg, tab_rep, tab_alerts = st.tabs(
        ["🎙️ Bolo", "📋 Register", "📊 Mahine ka hisaab", "🚨 ANM alerts"]
    )

    with tab_bolo:
        render_bolo_tab()
    with tab_reg:
        render_register_tab()
    with tab_rep:
        render_report_tab()
    with tab_alerts:
        render_alerts_tab()


if __name__ == "__main__":
    main()
