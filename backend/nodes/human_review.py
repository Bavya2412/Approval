"""
Human Review Node — pauses workflow for human moderator input.
This node sets the content status to 'awaiting_review' so the API
can hold the state and resume the workflow when a decision arrives.
"""

from workflow.state import ModerationState
from utils.logger import get_logger

logger = get_logger("HumanReviewNode")


def human_review_node(state: ModerationState) -> dict:
    """
    Mark content as awaiting human review.
    The API layer will store this intermediate state and resume
    the workflow when the moderator submits a decision.
    """
    content_id = state.get("content_id", "N/A")
    reasons = state.get("flagged_reasons", [])

    logger.info(
        f"HumanReviewNode: Content '{content_id}' queued for human review. "
        f"Reasons: {'; '.join(reasons)}"
    )

    return {
        "final_status": "awaiting_review",
        "final_message": "Content has been flagged and is awaiting moderator review.",
    }


def apply_review_decision(state: ModerationState) -> dict:
    """
    Apply the moderator's decision to the workflow state.
    This is called when resuming a paused workflow after human input.
    """
    decision = state.get("review_decision", "")
    notes = state.get("reviewer_notes", "")
    content_id = state.get("content_id", "N/A")

    logger.info(f"Applying review decision '{decision}' for content '{content_id}'")

    if decision == "approve":
        return {
            "final_status": "published",
            "final_message": "Content approved by moderator and published successfully.",
            "reviewed_at": __import__("datetime").datetime.utcnow().isoformat(),
        }
    elif decision == "reject":
        return {
            "final_status": "rejected",
            "final_message": f"Content rejected by moderator. Reason: {notes or 'No reason provided.'}",
            "reviewed_at": __import__("datetime").datetime.utcnow().isoformat(),
        }
    elif decision == "revise":
        return {
            "final_status": "revision_requested",
            "final_message": f"Revision requested by moderator. Feedback: {notes or 'Please revise and resubmit.'}",
            "reviewed_at": __import__("datetime").datetime.utcnow().isoformat(),
        }
    else:
        logger.error(f"Unknown review decision: '{decision}'")
        return {
            "error": f"Unknown review decision: '{decision}'",
            "final_status": "error",
        }
