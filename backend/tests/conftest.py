"""
Shared pytest fixtures for the HITL Content Moderation test suite.
"""

import sys
import os
import pytest
from httpx import AsyncClient, ASGITransport

# Ensure backend is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app
from models.content import ContentStore
from utils.audit import AuditLog
from workflow.graph import ModerationWorkflow
from api.routes import init_dependencies


@pytest.fixture(autouse=True)
def fresh_state():
    """Reset all shared state before each test."""
    store = ContentStore()
    audit = AuditLog()
    workflow = ModerationWorkflow()
    init_dependencies(store, workflow, audit)
    yield store, audit, workflow


@pytest.fixture
def client():
    """Synchronous test client — not used directly, prefer async_client."""
    from fastapi.testclient import TestClient
    return TestClient(app)


@pytest.fixture
async def async_client():
    """Async test client for integration testing."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
