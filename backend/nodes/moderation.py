"""
Automated Moderation Node — analyzes content for toxicity, banned keywords,
and suspicious patterns. Classifies content as 'approved' or 'flagged'.
"""

import re
from workflow.state import ModerationState
from utils.logger import get_logger

logger = get_logger("ModerationNode")

# ── Configurable banned/flagged keyword lists ──
BANNED_KEYWORDS = [
    "hate", "kill", "violence", "abuse", "threat", "attack",
    "racist", "sexist", "slur", "terror", "bomb", "weapon",
    "drug", "scam", "fraud", "spam", "phishing",
    "damn", "hell", "idiot", "stupid", "dumb", "fool",
]

SUSPICIOUS_PATTERNS = [
    r'(.)\1{4,}',            # Repeated characters (5+)
    r'[A-Z\s]{20,}',         # Excessive ALL CAPS (20+ chars)
    r'[!?]{3,}',             # Excessive punctuation
    r'https?://\S+',         # URLs (potential spam)
    r'\b\d{10,}\b',          # Long number sequences
]


def moderation_node(state: ModerationState) -> dict:
    """
    Analyze content for flagged keywords, toxicity, and suspicious patterns.
    Returns moderation_result as 'approved' or 'flagged' with reasons.
    """
    # Skip if previous node errored
    if state.get("error"):
        return state

    text = state.get("sanitized_text", "")
    if not text:
        text = state.get("content_text", "")

    logger.info(f"ModerationNode analyzing content ID: {state.get('content_id', 'N/A')}")

    flagged_reasons = []

    # 1. Keyword check
    text_lower = text.lower()
    found_keywords = [kw for kw in BANNED_KEYWORDS if kw in text_lower]
    if found_keywords:
        flagged_reasons.append(f"Banned keywords detected: {', '.join(found_keywords)}")

    # 2. Pattern check
    for pattern in SUSPICIOUS_PATTERNS:
        if re.search(pattern, text):
            flagged_reasons.append(f"Suspicious pattern detected: {pattern}")

    # 3. Determine result
    if flagged_reasons:
        moderation_result = "flagged"
        logger.warning(
            f"Content FLAGGED ({len(flagged_reasons)} reasons): "
            f"{'; '.join(flagged_reasons)}"
        )
    else:
        moderation_result = "approved"
        logger.info("Content APPROVED — no issues detected")

    return {
        "moderation_result": moderation_result,
        "flagged_reasons": flagged_reasons,
    }
