"""
FastAPI Application — Human-in-the-Loop Content Moderation System

Entry point that wires up CORS, dependencies, and routes.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router, init_dependencies
from models.content import ContentStore
from workflow.graph import ModerationWorkflow
from utils.audit import AuditLog
from utils.logger import get_logger

logger = get_logger("Application")

# ── Initialize application ──
app = FastAPI(
    title="HITL Content Moderation API",
    description="Human-in-the-Loop content moderation with LangGraph workflow orchestration",
    version="1.0.0",
)

# ── CORS middleware for Vite frontend ──
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, lock this down
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Initialize shared dependencies ──
content_store = ContentStore()
audit_log = AuditLog()
workflow_engine = ModerationWorkflow()

# Inject dependencies into routes
init_dependencies(content_store, workflow_engine, audit_log)

# ── Register router ──
app.include_router(router)


@app.get("/")
async def root():
    return {
        "service": "HITL Content Moderation API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": [
            "POST /api/submit",
            "GET  /api/pending",
            "POST /api/review/{content_id}",
            "GET  /api/content/{content_id}",
            "GET  /api/content",
            "GET  /api/audit",
            "GET  /api/stats",
        ]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002)
