"""Month-end counts and incentive calculation for Bolo Register."""

from dataclasses import dataclass
from typing import Any, Dict, List

# Configurable ASHA incentive rates (INR)
INCENTIVE_RATES: Dict[str, int] = {
    "pregnancy": 300,
    "newborn": 250,
    "immunisation": 100,
    "tb": 150,
    "referral_bonus": 100,
}


@dataclass
class MonthlyReport:
    total_visits: int
    anc_visits: int
    referrals: int
    newborn_visits: int
    immunisation_visits: int
    tb_visits: int
    high_risk_cases: int
    incentive_total: int


def compute_monthly_report(entries: List[Dict[str, Any]]) -> MonthlyReport:
    anc = 0
    referrals = 0
    newborn = 0
    immunisation = 0
    tb = 0
    high_risk = 0
    incentive = 0

    for e in entries:
        vtype = e.get("visit_type", "pregnancy")
        if vtype == "pregnancy":
            anc += 1
        elif vtype == "newborn":
            newborn += 1
        elif vtype == "immunisation":
            immunisation += 1
        elif vtype == "tb":
            tb += 1

        incentive += INCENTIVE_RATES.get(vtype, 0)

        action = (e.get("action_taken") or "").lower()
        if "phc" in action or "refer" in action:
            referrals += 1
            incentive += INCENTIVE_RATES["referral_bonus"]

        if e.get("is_high_risk"):
            high_risk += 1

    return MonthlyReport(
        total_visits=len(entries),
        anc_visits=anc,
        referrals=referrals,
        newborn_visits=newborn,
        immunisation_visits=immunisation,
        tb_visits=tb,
        high_risk_cases=high_risk,
        incentive_total=incentive,
    )


def build_report_speech(report: MonthlyReport) -> str:
    return (
        f"Is mahine kul {report.total_visits} visit darj hui hain. "
        f"ANC visit {report.anc_visits}, PHC referral {report.referrals}, "
        f"navjaat visit {report.newborn_visits}, aur high risk {report.high_risk_cases} hain. "
        f"Kul bhatta {report.incentive_total} rupaye banta hai."
    )
