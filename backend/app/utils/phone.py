"""Phone normalization. Everything is stored in E.164 form (+<country><number>) so that
'0550 12 34 56', '+213550123456' and '00213 550 123 456' are recognised as the same number."""
import re

_STRIP = re.compile(r"[\s\-.()]")


def _valid_algerian(national: str) -> bool:
    """`national` = digits after +213. Mobiles (5/6/7) have 9 digits, landlines (2/3/4) have 8."""
    if not national.isdigit():
        return False
    return (national[0] in "567" and len(national) == 9) or (national[0] in "234" and len(national) == 8)


def normalize_phone(raw: str) -> str:
    """Return the E.164 form of `raw` or raise ValueError. Algerian national formats (0XXXXXXXXX,
    0XXXXXXXX) are supported; other countries must be given with a leading + or 00."""
    s = _STRIP.sub("", raw or "")
    if s.startswith("00"):
        s = "+" + s[2:]

    if s.startswith("+"):
        digits = s[1:]
    elif s.startswith("0"):  # Algerian national format
        digits = "213" + s[1:]
    elif s.startswith("213"):
        digits = s
    else:
        raise ValueError("Invalid phone number.")

    if not digits.isdigit() or not (8 <= len(digits) <= 15) or digits[0] == "0":
        raise ValueError("Invalid phone number.")
    if digits.startswith("213") and not _valid_algerian(digits[3:]):
        raise ValueError("Invalid Algerian phone number.")
    return "+" + digits
