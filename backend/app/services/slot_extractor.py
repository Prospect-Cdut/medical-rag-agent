import re


def extract_medical_slots(text: str) -> dict:
    # Lightweight placeholder extractor for initial scaffold.
    normalized = re.sub(r"\s+", " ", text).strip()
    return {
        "chief_complaint": normalized[:120],
        "current_history": normalized,
        "demographics": "unknown",
    }
