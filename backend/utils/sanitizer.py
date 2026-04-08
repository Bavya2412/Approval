"""
Text sanitization utilities for cleaning and normalizing user-submitted content.
Strips HTML, normalizes whitespace, and trims to safe lengths.
"""

import re
from utils.logger import get_logger

logger = get_logger("Sanitizer")


def sanitize_text(text: str, max_length: int = 5000) -> str:
    """
    Clean and normalize user-submitted text.
    
    Steps:
    1. Strip HTML tags
    2. Normalize whitespace (collapse multiple spaces/newlines)
    3. Strip leading/trailing whitespace
    4. Enforce maximum length
    """
    if not text:
        return ""

    # 1. Remove HTML tags
    cleaned = re.sub(r'<[^>]+>', '', text)

    # 2. Normalize whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned)

    # 3. Strip leading/trailing
    cleaned = cleaned.strip()

    # 4. Enforce max length
    if len(cleaned) > max_length:
        cleaned = cleaned[:max_length]
        logger.warning(f"Content truncated to {max_length} characters")

    return cleaned


def is_valid_content(text: str) -> tuple[bool, str]:
    """
    Validate that content meets minimum requirements.
    Returns (is_valid, error_message).
    """
    if not text or not text.strip():
        return False, "Content text cannot be empty."

    stripped = text.strip()

    if len(stripped) < 2:
        return False, "Content must be at least 2 characters long."

    if len(stripped) > 5000:
        return False, "Content exceeds maximum length of 5000 characters."

    return True, ""
