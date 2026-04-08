"""
Content Submission Node — validates input and sanitizes text.
First node in the moderation workflow pipeline.
"""

import uuid
from datetime import datetime
from workflow.state import ModerationState
from utils.sanitizer import sanitize_text, is_valid_content
from utils.logger import get_logger

logger = get_logger("SubmissionNode")


def submission_node(state: ModerationState) -> dict:
    """
    Validate and sanitize submitted content.
    Generates a unique content_id and timestamps the submission.
    """
    raw_text = state.get("content_text", "")
    author = state.get("author", "anonymous")

    logger.info(f"SubmissionNode received content from '{author}' ({len(raw_text)} chars)")

    # Validate
    is_valid, error_msg = is_valid_content(raw_text)
    if not is_valid:
        logger.warning(f"Validation failed: {error_msg}")
        return {
            "error": error_msg,
            "final_status": "error",
            "final_message": f"Submission rejected: {error_msg}",
        }

    # Sanitize
    sanitized = sanitize_text(raw_text)

    # Generate ID if not set
    content_id = state.get("content_id", "") or str(uuid.uuid4())[:8]

    logger.info(f"Content validated and sanitized. ID: {content_id}")

    return {
        "content_id": content_id,
        "sanitized_text": sanitized,
        "submitted_at": datetime.utcnow().isoformat(),
        "error": "",
    }
