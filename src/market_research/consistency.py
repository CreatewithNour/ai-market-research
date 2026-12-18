"""Conservative citation checks. Semantic review is still required."""

import re
import unicodedata
from collections import Counter
from decimal import Decimal

# Canonical units and exact scale factors. No exchange rate assumptions.
UNITS = {
    "mm": ("mm", "1"),
    "cm": ("mm", "10"),
    "m": ("mm", "1000"),
    "inches": ("mm", "25.4"),
    "inch": ("mm", "25.4"),
    "kg": ("g", "1000"),
    "g": ("g", "1"),
    "l": ("ml", "1000"),
    "ml": ("ml", "1"),
    "%": ("%", "1"),
    "usd": ("usd", "1"),
    "eur": ("eur", "1"),
    "gbp": ("gbp", "1"),
    "$": ("$", "1"),
    "€": ("eur", "1"),
    "£": ("gbp", "1"),
}
QUANTITY = re.compile(
    r"(?:(usd|eur|gbp|[$€£])\s*)?([+-]?\d+(?:[.,]\d+)?)"
    r"(?:\s*(mm|cm|m|inches|inch|kg|g|ml|l|usd|eur|gbp)\b|\s*(%))?"
)
NEGATIVE = re.compile(
    r"\b(?:no|never|not|cannot|without|neither|sin|nunca|pas|sans)\b|n['’]t\b"
)
ATTRIBUTE = re.compile(r"\b(width|height|depth|length|weight|capacity)\b")


def normalize(value):
    return unicodedata.normalize("NFKC", value).casefold().replace("−", "-")


def quantities(text):
    result = Counter()
    for prefix, value, suffix, percent in QUANTITY.findall(text):
        unit = prefix or suffix or percent
        if prefix and (suffix or percent):
            raise ValueError("Ambiguous units")
        if "," in value and len(value.split(",")[1]) == 3:
            # Do not silently interpret an ambiguous thousands separator.
            result[(unit, value)] += 1
            continue
        base, scale = UNITS.get(unit, ("", "1"))
        result[base, Decimal(value.replace(",", ".")) * Decimal(scale)] += 1
    return result


def check_support(span, assessment, field, classification):
    source, claim = normalize(span), normalize(assessment)
    if quantities(claim) - quantities(source):
        raise ValueError("Unsupported numeric value or unit")
    if classification in {"claim", "observation", "experience", "contradiction"}:
        if bool(NEGATIVE.search(source)) != bool(NEGATIVE.search(claim)):
            raise ValueError("Review possible polarity reversal")
        if ATTRIBUTE.search(source) and set(ATTRIBUTE.findall(claim)) - set(
            ATTRIBUTE.findall(source)
        ):
            raise ValueError("Review attribute mismatch")
        if (
            field.casefold()
            in {"width", "height", "depth", "length", "weight", "capacity"}
            and ATTRIBUTE.search(source)
            and field.casefold() not in ATTRIBUTE.findall(source)
        ):
            raise ValueError("Review field mismatch")
