"""
FastAPI route definitions for the Content Moderation API.
Provides endpoints for content submission, human review, and observability.
"""

import uuid
from datetime import datetime
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

from api.schemas import ContentSubmission, ReviewDecision, ContentResponse, StatsResponse, AuditEntry
from models.content import ContentItem, ContentStore
from workflow.graph import ModerationWorkflow
from utils.audit import AuditLog, MetricsCollector
from utils.logger import get_logger

logger = get_logger("APIRoutes")

# ── Shared instances (injected from main.py) ──
router = APIRouter(prefix="/api")

# These will be set by main.py at startup
content_store: ContentStore = None
workflow_engine: ModerationWorkflow = None
audit_log: AuditLog = None


def init_dependencies(store: ContentStore, workflow: ModerationWorkflow, audit: AuditLog):
    """Initialize shared dependencies — called from main.py."""
    global content_store, workflow_engine, audit_log
    content_store = store
    workflow_engine = workflow
    audit_log = audit


# ═══════════════════════════════════════════
#  POST /api/submit — Submit new content
# ═══════════════════════════════════════════

@router.post("/submit", response_model=ContentResponse)
async def submit_content(submission: ContentSubmission):
    """
    Submit new content for moderation.
    Runs the LangGraph submission workflow and returns the result.
    Safe content is auto-published; flagged content is queued for human review.
    """
    logger.info(f"New content submission from '{submission.author}'")

    # Generate unique ID
    content_id = str(uuid.uuid4())[:8]

    # Run the LangGraph submission workflow
    result = workflow_engine.submit(
        content_text=submission.text,
        author=submission.author,
        content_id=content_id,
    )

    # Check for workflow errors
    if result.get("error"):
        error_msg = result["error"]
        audit_log.log(content_id, "submission_error", error_msg, submission.author)
        raise HTTPException(status_code=400, detail=error_msg)

    # Persist to content store
    item = ContentItem(content_id, submission.text, submission.author)
    item.sanitized_text = result.get("sanitized_text", "")
    item.status = result.get("final_status", "pending")
    item.moderation_result = result.get("moderation_result", "")
    item.flagged_reasons = result.get("flagged_reasons", [])
    item.final_message = result.get("final_message", "")
    item.submitted_at = result.get("submitted_at", datetime.utcnow().isoformat())

    # Store the workflow state for potential resume
    if item.status == "awaiting_review":
        item.workflow_state = result

    content_store.add(item)

    # Audit trail
    audit_log.log(content_id, "submitted", f"Content submitted by {submission.author}", submission.author)
    audit_log.log(
        content_id,
        "moderated",
        f"Auto-moderation result: {item.moderation_result}"
        + (f" — Reasons: {', '.join(item.flagged_reasons)}" if item.flagged_reasons else ""),
        "system"
    )

    if item.status == "published":
        audit_log.log(content_id, "published", "Content auto-approved and published", "system")
    elif item.status == "awaiting_review":
        audit_log.log(content_id, "queued_for_review", "Content flagged — awaiting human review", "system")

    logger.info(f"Content {content_id} processed. Status: {item.status}")
    return ContentResponse(**item.to_dict())


# ═══════════════════════════════════════════
#  GET /api/pending — Fetch pending items
# ═══════════════════════════════════════════

@router.get("/pending")
async def get_pending_content():
    """Fetch all flagged content items awaiting human review."""
    pending = content_store.get_pending()
    return [ContentResponse(**item.to_dict()) for item in pending]


# ═══════════════════════════════════════════
#  POST /api/review/{content_id} — Submit review decision
# ═══════════════════════════════════════════

@router.post("/review/{content_id}", response_model=ContentResponse)
async def review_content(content_id: str, decision: ReviewDecision):
    """
    Submit a moderator's decision for flagged content.
    Resumes the paused workflow with the decision and processes the final outcome.
    """
    logger.info(f"Review decision for content {content_id}: {decision.decision}")

    # Retrieve the content item
    item = content_store.get(content_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Content '{content_id}' not found")

    if item.status != "awaiting_review":
        raise HTTPException(
            status_code=400,
            detail=f"Content '{content_id}' is not awaiting review (status: {item.status})"
        )

    # Get stored workflow state
    stored_state = item.workflow_state
    if not stored_state:
        raise HTTPException(status_code=500, detail="No stored workflow state for this content")

    # Resume the workflow with the review decision
    final_result = workflow_engine.review(
        state=stored_state,
        decision=decision.decision.value,
        notes=decision.notes,
    )

    # Update the content item
    content_store.update_status(
        content_id,
        final_result.get("final_status", "error"),
        review_decision=decision.decision.value,
        reviewer_notes=decision.notes,
        final_message=final_result.get("final_message", ""),
        reviewed_at=final_result.get("reviewed_at", datetime.utcnow().isoformat()),
        workflow_state=None,
    )

    # Audit trail
    audit_log.log(
        content_id,
        f"review_{decision.decision.value}",
        f"Moderator decision: {decision.decision.value}"
        + (f" — Notes: {decision.notes}" if decision.notes else ""),
        "moderator"
    )

    updated_item = content_store.get(content_id)
    logger.info(f"Content {content_id} reviewed. Final status: {updated_item.status}")
    return ContentResponse(**updated_item.to_dict())


# ═══════════════════════════════════════════
#  GET /api/content/{content_id} — Get content details
# ═══════════════════════════════════════════

@router.get("/content/{content_id}", response_model=ContentResponse)
async def get_content(content_id: str):
    """Get the full details and status of a specific content item."""
    item = content_store.get(content_id)
    if not item:
        raise HTTPException(status_code=404, detail=f"Content '{content_id}' not found")
    return ContentResponse(**item.to_dict())


# ═══════════════════════════════════════════
#  GET /api/content — List all content
# ═══════════════════════════════════════════

@router.get("/content")
async def list_content(status: Optional[str] = Query(None, description="Filter by status")):
    """List all content items, optionally filtered by status."""
    items = content_store.get_all(status_filter=status)
    # Sort by submitted_at descending
    items.sort(key=lambda x: x.submitted_at, reverse=True)
    return [ContentResponse(**item.to_dict()) for item in items]


# ═══════════════════════════════════════════
#  GET /api/audit — Audit trail
# ═══════════════════════════════════════════

@router.get("/audit")
async def get_audit_trail(
    content_id: Optional[str] = Query(None, description="Filter by content ID"),
    limit: int = Query(100, ge=1, le=500, description="Max entries to return"),
):
    """Get the audit trail of all moderation workflow events."""
    entries = audit_log.get_entries(content_id=content_id, limit=limit)
    return entries


# ═══════════════════════════════════════════
#  GET /api/stats — Dashboard statistics
# ═══════════════════════════════════════════

@router.get("/stats", response_model=StatsResponse)
async def get_stats():
    """Get aggregate moderation statistics for the observability dashboard."""
    stats = MetricsCollector.compute_stats(content_store)
    return StatsResponse(**stats)
