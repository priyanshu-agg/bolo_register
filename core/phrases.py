"""Fixed spoken lines (Hindi + Roman) and readback builders for Bolo Register."""

from typing import List
from core.parser import Visit
from core.risk import RiskAssessment

PHRASE_GREETING = "Namaste. Kiski visit darj karni hai?"
PHRASE_UNCLEAR = "Awaaz saaf nahi aayi, dobara boliye."
PHRASE_NAME_NOT_FOUND = "Naam samajh nahi aaya, dobara bolein."
PHRASE_TWO_PATIENTS = "Ek baar mein ek hi mareez. Pehle kiska darj karein?"
PHRASE_OFF_TOPIC = "Yeh visit ki jaankari nahi lagti. Dobara boliye."
PHRASE_MIC_UNSUPPORTED = "Chrome mein kholiye aur mic allow karein."
PHRASE_WHAT_TO_CHANGE = "Kya badalna hai?"
PHRASE_SAVED = "Darj ho gaya."
PHRASE_NETWORK_RETRY = "Internet ya speech service mein dikkat aayi, ek baar phir koshish karein."

MONTH_SPOKEN = {
    1: "pehla mahina",
    2: "doosra mahina",
    3: "teesra mahina",
    4: "chautha mahina",
    5: "paanchva mahina",
    6: "chhatha mahina",
    7: "saatva mahina",
    8: "aathva mahina",
    9: "nauva mahina",
    10: "dasva mahina",
}


def phrase_close_names(candidates: List[str]) -> str:
    if len(candidates) >= 2:
        return f"{candidates[0]} ya {candidates[1]}?"
    return PHRASE_NAME_NOT_FOUND


def phrase_confirm_number(number_val: int) -> str:
    return f"{number_val} mahina, sahi hai?"


def build_readback(visit: Visit, risk: RiskAssessment) -> str:
    """Build the spoken readback line in Hindi/Hinglish ending with 'Sahi hai?'."""
    parts: List[str] = []

    if visit.beneficiary:
        if visit.pregnancy_month:
            m_str = MONTH_SPOKEN.get(visit.pregnancy_month, f"{visit.pregnancy_month} mahina")
            parts.append(f"{visit.beneficiary}, {m_str}.")
        elif visit.visit_type == "newborn":
            parts.append(f"{visit.beneficiary}, navjaat shishu visit.")
        elif visit.visit_type == "tb":
            parts.append(f"{visit.beneficiary}, TB follow-up.")
        elif visit.visit_type == "immunisation":
            parts.append(f"{visit.beneficiary}, teekakaran visit.")
        else:
            parts.append(f"{visit.beneficiary}.")

    details: List[str] = []
    if visit.bp_status == "high":
        details.append("BP zyada")
    elif visit.bp_status == "low":
        details.append("BP kam")

    for sym in visit.symptoms:
        if "pair mein sujan" in sym:
            details.append("pairon mein sujan")
        elif "swelling" in sym:
            details.append("sujan")
        elif "dizziness" in sym:
            details.append("chakkar")
        elif "bleeding" in sym:
            details.append("khoon aana")
        elif "severe headache" in sym:
            details.append("tez sir dard")
        elif "headache" in sym:
            details.append("sir dard")
        elif "fever" in sym:
            details.append("bukhar")
        elif "reduced fetal movement" in sym:
            details.append("bachcha hil nahi raha")
        elif "missed TB dose" in sym:
            details.append("TB dawa chhodi")

    if details:
        parts.append(", ".join(details) + ".")

    if risk.is_high_risk:
        parts.append("High risk.")

    if visit.action_taken == "referred to PHC":
        parts.append("PHC bheja.")
    elif visit.action_taken:
        parts.append(f"{visit.action_taken}.")

    parts.append("Sahi hai?")
    return " ".join(parts)
