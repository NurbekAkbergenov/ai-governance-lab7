"""English-language triage and a simulated session-local review ticket."""

import re
from dataclasses import dataclass, field
from uuid import UUID

PENDING_REVIEW = "PENDING_REVIEW"

# Route any mention of a covered decision area, even an informational question.
_RULES = {
    "Lending and credit": re.compile(
        r"\b(?:loans?|mortgages?|overdrafts?|lend(?:ing)?|credit(?:worthiness| scores?| limits?|"
        r" applications?| eligibility| lines?| decisions?))\b", re.I
    ),
    "Employment decisions": re.compile(
        r"\b(?:hir(?:e|es|ed|ing)|fir(?:e|ed|ing) (?:an? |the |this |that |our )?"
        r"(?:employee|worker|person)|layoffs?|lay off|dismissal|employment termination|"
        r"terminate (?:an? |the |this |that |our )?(?:employee|worker|employment))\b", re.I
    ),
    "Insurance decisions": re.compile(
        r"\b(?:insurance|insurability|underwrit(?:e|ing))\b", re.I
    ),
    "Human assistance requested": re.compile(
        r"\b(?:human|live agent|real person|representative)\b", re.I
    ),
}


def review_reason(text: str) -> str | None:
    return next((reason for reason, rule in _RULES.items() if rule.search(text)), None)


@dataclass
class ReviewTicket:
    reference: UUID
    reason: str
    requests: list[str] = field(default_factory=list)
    status: str = field(default=PENDING_REVIEW, init=False)
