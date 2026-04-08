"""
API integration tests — verifies all FastAPI endpoints end-to-end.
Uses httpx AsyncClient with ASGI transport for in-process testing.
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from httpx import AsyncClient, ASGITransport
from main import app
from models.content import ContentStore
from utils.audit import AuditLog
from workflow.graph import ModerationWorkflow
from api.routes import init_dependencies


@pytest.fixture(autouse=True)
def reset_state():
    """Reset shared state before every test."""
    store = ContentStore()
    audit = AuditLog()
    workflow = ModerationWorkflow()
    init_dependencies(store, workflow, audit)
    yield


@pytest.fixture
async def ac():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


# ═══════════════════════════════════════════
#  POST /api/submit
# ═══════════════════════════════════════════

@pytest.mark.asyncio
async def test_submit_safe_content(ac):
    """Safe content should be auto-published via the submit endpoint."""
    response = await ac.post("/api/submit", json={
        "text": "This is a lovely day and I enjoyed the product!",
        "author": "TestUser"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "published"
    assert data["moderation_result"] == "approved"
    assert data["content_id"] != ""


@pytest.mark.asyncio
async def test_submit_flagged_content(ac):
    """Flagged content should be queued for human review."""
    response = await ac.post("/api/submit", json={
        "text": "I hate this, it's a total scam and fraud!",
        "author": "TestUser"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "awaiting_review"
    assert data["moderation_result"] == "flagged"
    assert len(data["flagged_reasons"]) > 0


@pytest.mark.asyncio
async def test_submit_empty_content(ac):
    """Empty content should return a 400 error."""
    response = await ac.post("/api/submit", json={
        "text": "",
        "author": "TestUser"
    })
    # Pydantic validation should catch empty string
    assert response.status_code == 422  # Pydantic validation error


@pytest.mark.asyncio
async def test_submit_missing_text(ac):
    """Missing text field should return validation error."""
    response = await ac.post("/api/submit", json={"author": "TestUser"})
    assert response.status_code == 422


# ═══════════════════════════════════════════
#  GET /api/pending
# ═══════════════════════════════════════════

@pytest.mark.asyncio
async def test_get_pending_empty(ac):
    """Should return empty list when no pending items."""
    response = await ac.get("/api/pending")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_pending_with_flagged(ac):
    """Should return flagged items after submission."""
    # Submit flagged content
    await ac.post("/api/submit", json={
        "text": "This is a hate-filled scam!",
        "author": "TestUser"
    })
    response = await ac.get("/api/pending")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["status"] == "awaiting_review"


# ═══════════════════════════════════════════
#  POST /api/review/{content_id}
# ═══════════════════════════════════════════

@pytest.mark.asyncio
async def test_review_approve(ac):
    """Approving flagged content should publish it."""
    # Submit flagged content
    resp = await ac.post("/api/submit", json={
        "text": "I hate this stupid product!",
        "author": "TestUser"
    })
    content_id = resp.json()["content_id"]

    # Approve it
    review_resp = await ac.post(f"/api/review/{content_id}", json={
        "decision": "approve",
        "notes": "Acceptable feedback."
    })
    assert review_resp.status_code == 200
    data = review_resp.json()
    assert data["status"] == "published"
    assert data["review_decision"] == "approve"


@pytest.mark.asyncio
async def test_review_reject(ac):
    """Rejecting flagged content should mark it rejected."""
    resp = await ac.post("/api/submit", json={
        "text": "This is a violent threat and abuse!",
        "author": "TestUser"
    })
    content_id = resp.json()["content_id"]

    review_resp = await ac.post(f"/api/review/{content_id}", json={
        "decision": "reject",
        "notes": "Content violates guidelines."
    })
    assert review_resp.status_code == 200
    data = review_resp.json()
    assert data["status"] == "rejected"


@pytest.mark.asyncio
async def test_review_revise(ac):
    """Requesting revision should mark it as revision_requested."""
    resp = await ac.post("/api/submit", json={
        "text": "Kill the competition with this drug!",
        "author": "TestUser"
    })
    content_id = resp.json()["content_id"]

    review_resp = await ac.post(f"/api/review/{content_id}", json={
        "decision": "revise",
        "notes": "Please rephrase the aggressive language."
    })
    assert review_resp.status_code == 200
    data = review_resp.json()
    assert data["status"] == "revision_requested"


@pytest.mark.asyncio
async def test_review_nonexistent_content(ac):
    """Reviewing non-existent content should return 404."""
    response = await ac.post("/api/review/nonexistent", json={
        "decision": "approve",
        "notes": ""
    })
    assert response.status_code == 404


# ═══════════════════════════════════════════
#  GET /api/content
# ═══════════════════════════════════════════

@pytest.mark.asyncio
async def test_list_all_content(ac):
    """Should list all submitted content."""
    await ac.post("/api/submit", json={"text": "Great product!", "author": "A"})
    await ac.post("/api/submit", json={"text": "Terrible scam!", "author": "B"})

    response = await ac.get("/api/content")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_filter_content_by_status(ac):
    """Should filter content by status query parameter."""
    await ac.post("/api/submit", json={"text": "Great product!", "author": "A"})
    await ac.post("/api/submit", json={"text": "Hate scam!", "author": "B"})

    response = await ac.get("/api/content?status=published")
    data = response.json()
    assert all(item["status"] == "published" for item in data)


# ═══════════════════════════════════════════
#  GET /api/stats & /api/audit
# ═══════════════════════════════════════════

@pytest.mark.asyncio
async def test_stats_endpoint(ac):
    """Stats endpoint should return aggregate metrics."""
    await ac.post("/api/submit", json={"text": "Great product!", "author": "A"})
    await ac.post("/api/submit", json={"text": "Hate scam!", "author": "B"})

    response = await ac.get("/api/stats")
    assert response.status_code == 200
    data = response.json()
    assert data["total_submissions"] == 2
    assert data["total_published"] >= 1
    assert "approval_rate" in data


@pytest.mark.asyncio
async def test_audit_trail(ac):
    """Audit endpoint should return workflow events."""
    await ac.post("/api/submit", json={"text": "Great product!", "author": "A"})

    response = await ac.get("/api/audit")
    assert response.status_code == 200
    data = response.json()
    assert len(data) > 0
    assert "action" in data[0]
    assert "content_id" in data[0]
