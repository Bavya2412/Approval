"""
Pydantic request/response schemas for the Content Moderation API.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum


class ReviewAction(str, Enum):
    approve = "approve"
    reject = "reject"
    revise = "revise"


class ContentSubmission(BaseModel):
    """Request body for submitting new content for moderation."""
    text: str = Field(..., min_length=1, max_length=5000, description="Content text to moderate")
    author: str = Field(default="anonymous", max_length=100, description="Author name")


class ReviewDecision(BaseModel):
    """Request body for submitting a moderator's decision on flagged content."""
    decision: ReviewAction = Field(..., description="Moderator decision: approve, reject, or revise")
    notes: str = Field(default="", max_length=1000, description="Moderator notes or revision feedback")


class ContentResponse(BaseModel):
    """Response body for content item details."""
    content_id: str
    text: str
    author: str
    sanitized_text: str
    status: str
    moderation_result: str
    flagged_reasons: List[str]
    review_decision: str
    reviewer_notes: str
    final_message: str
    submitted_at: str
    reviewed_at: str


class StatsResponse(BaseModel):
    """Response body for dashboard statistics."""
    total_submissions: int
    total_published: int
    total_rejected: int
    total_flagged: int
    total_awaiting_review: int
    total_revision_requested: int
    approval_rate: float
    flag_rate: float


class AuditEntry(BaseModel):
    """Single audit log entry."""
    timestamp: str
    content_id: str
    action: str
    details: str
    actor: str
