"""
Shared state schema for the Human-in-the-Loop content moderation workflow.
All nodes read from and write to this TypedDict as it flows through the graph.
"""

from typing import TypedDict, List, Optional


class ModerationState(TypedDict):
    """State dictionary representing data flowing through the moderation workflow."""

    # ── Content fields ──
    content_id: str
    content_text: str
    author: str
    sanitized_text: str

    # ── Moderation fields ──
    moderation_result: str          # "approved" | "flagged"
    flagged_reasons: List[str]      # reasons content was flagged

    # ── Human review fields ──
    review_decision: str            # "approve" | "reject" | "revise" | ""
    reviewer_notes: str             # moderator feedback / notes

    # ── Final outcome ──
    final_status: str               # "published" | "rejected" | "revision_requested" | "pending" | "awaiting_review"
    final_message: str              # user-facing message about outcome

    # ── Metadata ──
    error: str
    submitted_at: str
    reviewed_at: str
