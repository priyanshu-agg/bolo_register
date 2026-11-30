"""Sample utterances for demo mode and fallback tap cards."""

from typing import Dict, List

DEMO_UTTERANCES: List[Dict[str, str]] = [
    {
        "id": "demo-1",
        "label": "1. Clean Pregnancy Visit (High Risk)",
        "transcript": "Sunita Devi, saatva mahina, BP zyada, pair mein sujan, kal PHC bheja.",
        "description": "Standard Hindi/Hinglish ANC visit with high BP + swelling -> triggers HIGH RISK.",
    },
    {
        "id": "demo-2",
        "label": "2. Bhojpuri-flavored Visit",
        "transcript": "Geeta Devi hamar gaon baa, aathva mahina, chakkar aawat baa, aaj PHC bhejwa.",
        "description": "Bhojpuri dialect forms (hamar, baa, bhejwa) + month 8 with dizziness.",
    },
    {
        "id": "demo-3",
        "label": "3. Garbled / Noisy Audio",
        "transcript": "hmmm... shor... kuch...",
        "description": "Simulates noisy outdoor audio / low confidence -> triggers recovery prompt.",
    },
    {
        "id": "demo-4",
        "label": "4. Voice Correction",
        "transcript": "nahi, aathva mahina",
        "description": "Corrects only the pregnancy month field during REVIEW -> updates and reads back.",
    },
    {
        "id": "demo-5",
        "label": "5. Newborn Visit with Fever (High Risk)",
        "transcript": "Meena ka navjaat shishu, bukhar hai, aaj PHC bheja.",
        "description": "Newborn visit with fever -> triggers HIGH RISK newborn fever rule.",
    },
]
