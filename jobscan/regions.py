import re

_UNKNOWN_WORDS = ("remote", "multiple locations", "multiple", "various", "hybrid")
_UK_WORDS = ("uk", "united kingdom", "england", "great britain")
_UK_OTHER_CITIES = ("manchester", "edinburgh", "glasgow", "birmingham", "leeds", "bristol", "cardiff",
                    "belfast", "cambridge", "oxford", "reading", "newcastle", "liverpool", "nottingham",
                    "sheffield", "brighton", "aberdeen", "milton keynes", "southampton", "york")
_INDIA_PLACES = ("india", "mumbai", "bengaluru", "bangalore", "delhi", "gurgaon", "gurugram",
                 "noida", "hyderabad", "pune", "chennai", "kolkata", "ahmedabad")
_UAE_PLACES = ("dubai", "abu dhabi", "uae", "united arab emirates", "sharjah")


def _first(text: str, words) -> int | None:
    positions = [m.start() for w in words for m in [re.search(rf"\b{re.escape(w)}\b", text)] if m]
    return min(positions) if positions else None


def classify_region(location: str) -> str | None:
    """Return "London", "India", "UAE", "Unknown" (no usable place), or None (outside scope)."""
    text = (location or "").lower().strip()
    if not re.search(r"[a-z]", text):
        return "Unknown"
    candidates = {}
    london = _first(text, ("london",))
    if london is None and re.search(r"\bremote\b", text):
        london = _first(text, ("uk", "united kingdom"))
    if london is not None:
        candidates["London"] = london
    for region, words in (("India", _INDIA_PLACES), ("UAE", _UAE_PLACES)):
        pos = _first(text, words)
        if pos is not None:
            candidates[region] = pos
    if candidates:
        return min(candidates, key=candidates.get)
    if _first(text, _UK_WORDS) is not None and _first(text, _UK_OTHER_CITIES) is None:
        return "Unknown"  # UK with no city named: often a London role, so let the judge decide
    if _first(text, _UNKNOWN_WORDS) is not None or re.search(r"\b\d+\s+locations?\b", text):
        return "Unknown"
    return None
