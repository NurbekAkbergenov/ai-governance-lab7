"""Replace common email addresses and written phone numbers with fixed labels."""

import re

_LOCAL_PART = r"[\w!#$%&'*+/=?^_\x60{|}~-]+"
_EMAIL = re.compile(
    rf"{_LOCAL_PART}(?:\.{_LOCAL_PART})*@(?:[\w-]+\.)+[^\W\d_]{{2,63}}(?![\w-])",
    re.IGNORECASE,
)
_PHONE = re.compile(
    r"(?<![\w+])(?:\+[ \t]*)?(?:\(\d{1,5}\)|\d)"
    r"[\d(). \t\u00a0\u202f-]*\d"
    r"(?:[ \t]*(?:ext(?:ension)?\.?|x|#)[ \t]*\d{1,6})?(?!\w)",
    re.IGNORECASE,
)
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _mask_number(match: re.Match[str]) -> str:
    candidate = match.group()
    if _ISO_DATE.fullmatch(candidate) or sum(c.isdecimal() for c in candidate) < 7:
        return candidate
    return "[PHONE]"


def mask_pii(text: str) -> str:
    """Mask emails first so digits inside an email cannot become a separate phone."""
    return _PHONE.sub(_mask_number, _EMAIL.sub("[EMAIL]", text))
