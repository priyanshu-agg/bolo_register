# Bolo Register

**Bolo Register** is a voice-first, zero-typing home-visit register built for India's ASHA (Accredited Social Health Activist) workers. An ASHA worker taps one large microphone button, speaks naturally in Hindi, Bhojpuri/Awadhi/Marwari-mixed Hinglish, and English medical terms (like *BP*, *PHC*, *TT injection*), hears the structured entry read back aloud in Hindi, confirms or corrects a single field by voice, and automatically flags high-risk cases for the supervising ANM — all running out of the box with no API keys required.

---

## The Problem

ASHA workers (often aged 25–45 in rural UP, Bihar, MP, Rajasthan, and Odisha) conduct dozens of home visits outdoors under noisy conditions while juggling heavy paper registers or clunky typing-heavy mobile apps. Typing Roman or Devanagari on small screens slows down field visits, causes missed entries, and delays escalation of maternal and newborn danger signs to the ANM (Auxiliary Nurse Midwife).

---

## Features

- **Zero-typing voice workflow:** Tap one 136px mic button, speak naturally, hear Hindi readback, and confirm or correct a single field by voice.
- **Mixed-language & Devanagari support:** Handles Hindi, Bhojpuri/Awadhi/Marwari dialect forms, and English medical terms (`BP`, `PHC`, `TT injection`).
- **Deterministic high-risk engine:** Flags maternal, newborn, and TB danger signs with exact trigger words and rule names, and surfaces them in **ANM alerts**.
- **Built-in failure recovery:** Handles silence, low confidence, missing/ambiguous names, multiple patients in one sentence, and mic/network errors with spoken prompts and tap fallbacks.
- **Month-end report:** Tracks ANC visits, PHC referrals, newborn visits, high-risk cases, and configurable ASHA incentives with a spoken **Sunao** summary.

---

## Technologies Used

- **Python 3.11** & **Streamlit**
- **Browser Web Speech API** (`SpeechRecognition` + `speechSynthesis`) via a buildless custom HTML/JS component
- **Docker** (`python:3.11-slim`) & **Docker Compose**
- **pytest** for unit tests
- **Optional:** Groq or OpenAI Whisper (`GROQ_API_KEY` / `OPENAI_API_KEY`)

---

## Live Demo

- **Deployed App (Streamlit Community Cloud):** `https://boloregister.streamlit.app/` *(Open in Chrome over HTTPS and allow microphone access.)*

---

## Screenshots

> Add screenshots of the **Bolo** home screen, **HIGH RISK** banner with trigger words, **Register** table, **Mahine ka hisaab** report, and **ANM alerts** tab here.

---

## How to Run

### Option 1: Use the Deployed App (No Setup)

1. Open `https://boloregister.streamlit.app/` in **Google Chrome**.
2. Allow microphone access when prompted.

### Option 2: Run Locally with Docker (Recommended for Local Dev)

1. Clone this repository and start the app with Docker Compose (no `.env` file or API keys needed):

   ```bash
   docker compose up --build
   ```

2. Open **http://localhost:8501** in Chrome.

### Option 3: Run Locally without Docker

```bash
pip install -r requirements.txt
streamlit run app.py
```

> **Important:** Use Chrome, allow the microphone, and open via `localhost` or HTTPS.

### Optional AI Upgrade

The app works 100% keylessly using the browser's Web Speech API (`hi-IN` / `en-IN`) and deterministic parsing/risk rules. To unlock optional Whisper audio transcription (`st.audio_input`):
- **Local:** Copy `.env.example` to `.env` and add `GROQ_API_KEY` or `OPENAI_API_KEY`:
  ```bash
  cp .env.example .env
  ```
- **Streamlit Community Cloud:** Add `GROQ_API_KEY` or `OPENAI_API_KEY` in **App Settings → Secrets**.

---

## Testing

Run the unit test suite inside the running Docker container:

```bash
docker compose exec bolo-register pytest -v
```

Or run locally with Python 3.11+:

```bash
pip install -r requirements.txt
pytest -v
```

---

## Architecture

```text
bolo-register/
  app.py                      # Streamlit UI + voice-driven state machine
  voice_component/index.html  # Custom Streamlit component (Web Speech API + speechSynthesis)
  core/glossary.py            # Synonyms, Hindi/Devanagari number words, mixed-language normalizer
  core/parser.py              # Deterministic extraction -> Visit dataclass + partial correction
  core/risk.py                # Deterministic high-risk rules with exact trigger words
  core/intents.py             # confirm / deny / correct / unclear detection
  core/phrases.py             # Fixed Hindi/Roman spoken lines + readback builder
  core/store.py               # Entries in st.session_state + data/entries.json
  core/report.py              # Month-end counts + configurable ASHA incentive total
  core/llm_optional.py        # Optional Groq/OpenAI Whisper & JSON helper (never required)
  data/beneficiaries.py       # 6 seeded beneficiaries
  data/demo_utterances.py     # 5 sample utterances (incl. Bhojpuri, noise recovery, newborn fever)
  tests/test_parser.py        # Unit tests for glossary + parser
  tests/test_risk.py          # Unit tests for deterministic risk engine
  Dockerfile                  # python:3.11-slim (no heavy ML models)
  docker-compose.yml          # Maps 8501:8501
  requirements.txt            # streamlit, requests, pytest
  .env.example                # GROQ_API_KEY=, OPENAI_API_KEY=
```

---

## Limitations

- **Web Speech API dialect accuracy:** Browser `SpeechRecognition` (`hi-IN`) handles standard Hindi and common Hinglish well in Chrome, but heavy regional Bhojpuri/Awadhi/Marwari accents or loud outdoor wind noise can produce misheard words. Bolo Register mitigates this with a mixed-script glossary, confidence thresholds, yellow highlighting of unmatched words, voice-only single-field correction, and a 2-failure fallback panel.
- **Browser support:** `SpeechRecognition` requires Chrome/Edge over `localhost` or HTTPS; unsupported browsers automatically fall back to sample tap cards and text input.
- **Optional Whisper upgrade:** Setting `GROQ_API_KEY` or `OPENAI_API_KEY` enables `st.audio_input` + Whisper transcription, while the deterministic parser and risk engine remain the source of truth.

---

## What's Next

- Offline-first PWA / local Whisper.cpp or Sherpa-ONNX model for areas with zero mobile data.
- Syncing confirmed high-risk alerts via SMS / WhatsApp or ABDM/RCH portal integration for the ANM.
- Expanded village beneficiary directory with voice-based enrollment of new patients.
- Multi-language TTS voice packs for regional dialects (Bhojpuri, Awadhi, Marwari, Odia).
