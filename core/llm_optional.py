"""Optional Groq / OpenAI upgrade (never required; deterministic core is source of truth)."""

import json
import os
from typing import Any, Dict, Optional

import requests


def get_ai_provider() -> Optional[str]:
    if (os.getenv("GROQ_API_KEY") or "").strip():
        return "groq"
    if (os.getenv("OPENAI_API_KEY") or "").strip():
        return "openai"
    return None


def has_ai_key() -> bool:
    return get_ai_provider() is not None


def transcribe_audio_optional(audio_bytes: bytes, filename: str = "visit.wav") -> Optional[str]:
    """Transcribe audio with Groq or OpenAI Whisper if an API key is configured."""
    provider = get_ai_provider()
    if not provider or not audio_bytes:
        return None

    try:
        if provider == "groq":
            api_key = os.getenv("GROQ_API_KEY", "").strip()
            url = "https://api.groq.com/openai/v1/audio/transcriptions"
            model = "whisper-large-v3"
        else:
            api_key = os.getenv("OPENAI_API_KEY", "").strip()
            url = "https://api.openai.com/v1/audio/transcriptions"
            model = "whisper-1"

        resp = requests.post(
            url,
            headers={"Authorization": f"Bearer {api_key}"},
            files={"file": (filename, audio_bytes, "audio/wav")},
            data={"model": model, "language": "hi"},
            timeout=15,
        )
        if resp.status_code == 200:
            data = resp.json()
            return (data.get("text") or "").strip() or None
    except Exception:
        return None
    return None


def extract_visit_json_optional(transcript: str) -> Optional[Dict[str, Any]]:
    """Optional LLM structured extraction for ambiguous transcripts. Wrapped in try/except."""
    provider = get_ai_provider()
    if not provider or not transcript.strip():
        return None

    system_prompt = (
        "Extract ASHA home visit fields as JSON with keys: "
        "beneficiary, visit_type (pregnancy|immunisation|newborn|tb), "
        "pregnancy_month (int or null), symptoms (list of strings), "
        "bp_status (normal|high|low), action_taken, follow_up."
    )

    try:
        if provider == "groq":
            api_key = os.getenv("GROQ_API_KEY", "").strip()
            url = "https://api.groq.com/openai/v1/chat/completions"
            model = "llama-3.1-8b-instant"
        else:
            api_key = os.getenv("OPENAI_API_KEY", "").strip()
            url = "https://api.openai.com/v1/chat/completions"
            model = "gpt-4o-mini"

        resp = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "temperature": 0,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": transcript},
                ],
            },
            timeout=10,
        )
        if resp.status_code == 200:
            content = resp.json()["choices"][0]["message"]["content"]
            return json.loads(content)
    except Exception:
        return None
    return None
