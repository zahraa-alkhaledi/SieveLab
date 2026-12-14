"""Input validation helpers that return friendly error messages instead of raising."""

from __future__ import annotations

import re

# Practical limits (pure-Python implementations, typical laptop memory).
MAX_N_OPTIMIZED = 5_000_000
MAX_N_TRADITIONAL = 1_000_000
TRADITIONAL_WARNING_N = 200_000
MAX_EXPLORER_N = 10**12
MAX_VISUAL_N = 200
MIN_VISUAL_N = 10


def parse_positive_int(text: str | int, minimum: int = 1, maximum: int | None = None) -> tuple[int | None, str | None]:
    """Parse a user-supplied integer.

    Accepts thousands separators (``1,000``), underscores (``1_000``) and
    scientific notation for exact integers (``1e6``).

    Returns:
        ``(value, None)`` on success or ``(None, error_message)`` on failure.
    """
    if isinstance(text, int):
        raw = str(text)
    else:
        raw = (text or "").strip().replace(",", "").replace("_", "").replace(" ", "")
    if not raw:
        return None, "Please enter a value."
    value: int | None = None
    if re.fullmatch(r"[+-]?\d+", raw):
        value = int(raw)
    elif re.fullmatch(r"\d+(\.\d+)?[eE]\+?\d+", raw):
        mantissa, exponent = re.split(r"[eE]", raw)
        exponent_value = int(exponent)
        if exponent_value > 18:
            return None, f"'{text}' is too large."
        if "." in mantissa:
            whole, frac = mantissa.split(".")
            if len(frac) > exponent_value:
                return None, f"'{text}' is not a whole number."
            value = int(whole + frac) * 10 ** (exponent_value - len(frac))
        else:
            value = int(mantissa) * 10**exponent_value
    else:
        return None, f"'{text}' is not a valid whole number."
    if value < minimum:
        return None, f"The value must be at least {minimum:,}."
    if maximum is not None and value > maximum:
        return None, f"The value must not exceed {maximum:,}."
    return value, None


def parse_size_list(text: str, minimum: int = 1, maximum: int = MAX_N_OPTIMIZED) -> tuple[list[int], list[str]]:
    """Parse a list of input sizes separated by commas, semicolons or spaces.

    Note that thousands separators are therefore *not* allowed here; use
    ``1000`` or ``1e3``.  Returns the sorted unique valid sizes and the errors.
    """
    sizes: set[int] = set()
    errors: list[str] = []
    for token in re.split(r"[,;\s]+", text or ""):
        if not token:
            continue
        value, error = parse_positive_int(token, minimum, maximum)
        if error:
            errors.append(f"{token}: {error}")
        else:
            sizes.add(value)
    return sorted(sizes), errors
