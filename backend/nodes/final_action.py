"""
Final Action Nodes — terminal nodes that handle the three possible outcomes:
publish, reject, or request revision.
"""

from workflow.state import ModerationState
from utils.logger import get_logger

logger = get_logger("FinalActionNode")


def publish_node(state: ModerationState) -> dict:
    """Publish content that passed moderation (auto-approved or human-approved)."""
    content_id = state.get("content_id", "N/A")
    logger.info(f"PublishNode: Content '{content_id}' published successfully ✓")

    return {
        "final_status": "published",
        "final_message": "Content has been approved and published successfully.",
    }


def reject_node(state: ModerationState) -> dict:
    """Reject content and notify the user."""
    content_id = state.get("content_id", "N/A")
    notes = state.get("reviewer_notes", "")
    logger.info(f"RejectNode: Content '{content_id}' rejected ✗")

    return {
        "final_status": "rejected",
        "final_message": f"Content has been rejected. {('Reason: ' + notes) if notes else 'Please review our content guidelines.'}",
    }


def revision_node(state: ModerationState) -> dict:
    """Request content revision and return feedback to user."""
    content_id = state.get("content_id", "N/A")
    notes = state.get("reviewer_notes", "")
    logger.info(f"RevisionNode: Content '{content_id}' — revision requested")

    return {
        "final_status": "revision_requested",
        "final_message": f"Revision requested. Feedback: {notes or 'Please revise your content and resubmit.'}",
    }
