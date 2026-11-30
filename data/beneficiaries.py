"""Seeded beneficiaries for Bolo Register."""

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class Beneficiary:
    id: str
    name: str
    hindi_name: str
    aliases: List[str]
    village: str
    category: str


BENEFICIARIES: List[Beneficiary] = [
    Beneficiary(
        id="ben-01",
        name="Sunita Devi",
        hindi_name="सुनीता देवी",
        aliases=["sunita devi", "सुनीता देवी", "sunita d", "सुनीता जी"],
        village="Rampur",
        category="ANC (Pregnancy)",
    ),
    Beneficiary(
        id="ben-02",
        name="Sunita Kumari",
        hindi_name="सुनीता कुमारी",
        aliases=["sunita kumari", "सुनीता कुमारी", "sunita k"],
        village="Rampur",
        category="ANC (Pregnancy)",
    ),
    Beneficiary(
        id="ben-03",
        name="Geeta Devi",
        hindi_name="गीता देवी",
        aliases=["geeta devi", "gita devi", "गीता देवी", "geeta", "गीता"],
        village="Kishanpur",
        category="ANC / PNC",
    ),
    Beneficiary(
        id="ben-04",
        name="Rekha",
        hindi_name="रेखा",
        aliases=["rekha", "rekha devi", "रेखा", "रेखा देवी"],
        village="Kishanpur",
        category="Immunisation / ANC",
    ),
    Beneficiary(
        id="ben-05",
        name="Meena",
        hindi_name="मीना",
        aliases=["meena", "mina", "meena devi", "मीना", "मीना देवी"],
        village="Bela",
        category="Newborn / PNC",
    ),
    Beneficiary(
        id="ben-06",
        name="Anita",
        hindi_name="अनीता",
        aliases=["anita", "anita devi", "अनीता", "अनीता देवी"],
        village="Bela",
        category="TB / General",
    ),
]

BENEFICIARY_NAMES: List[str] = [b.name for b in BENEFICIARIES]
