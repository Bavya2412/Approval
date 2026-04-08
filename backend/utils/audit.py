"""
Audit trail and observability metrics for the moderation workflow.
Tracks all workflow events and computes aggregate statistics.
"""

import threading
from datetime import datetime
from typing import List, Dict, Any, Optional


class AuditLog:
    """Thread-safe audit logger that records all moderation workflow events."""

    def __init__(self):
        self._entries: List[Dict[str, str]] = []
        self._lock = threading.Lock()

    def log(self, content_id: str, action: str, details: str, actor: str = "system") -> None:
        """Record a new audit event."""
        entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "content_id": content_id,
            "action": action,
            "details": details,
            "actor": actor,
        }
        with self._lock:
            self._entries.append(entry)

    def get_entries(self, content_id: Optional[str] = None, limit: int = 100) -> List[Dict[str, str]]:
        """Retrieve audit entries, optionally filtered by content_id."""
        with self._lock:
            if content_id:
                filtered = [e for e in self._entries if e["content_id"] == content_id]
            else:
                filtered = list(self._entries)
            # Return most recent first
            return list(reversed(filtered[-limit:]))

    def clear(self) -> None:
        with self._lock:
            self._entries.clear()

    @property
    def count(self) -> int:
        with self._lock:
            return len(self._entries)


class MetricsCollector:
    """Computes observability metrics from the content store."""

    @staticmethod
    def compute_stats(content_store) -> Dict[str, Any]:
        """Compute aggregate dashboard statistics from the content store."""
        all_items = content_store.get_all()
        total = len(all_items)

        if total == 0:
            return {
                "total_submissions": 0,
                "total_published": 0,
                "total_rejected": 0,
                "total_flagged": 0,
                "total_awaiting_review": 0,
                "total_revision_requested": 0,
                "approval_rate": 0.0,
                "flag_rate": 0.0,
            }

        published = sum(1 for i in all_items if i.status == "published")
        rejected = sum(1 for i in all_items if i.status == "rejected")
        flagged = sum(1 for i in all_items if i.moderation_result == "flagged")
        awaiting = sum(1 for i in all_items if i.status == "awaiting_review")
        revision = sum(1 for i in all_items if i.status == "revision_requested")

        return {
            "total_submissions": total,
            "total_published": published,
            "total_rejected": rejected,
            "total_flagged": flagged,
            "total_awaiting_review": awaiting,
            "total_revision_requested": revision,
            "approval_rate": round((published / total) * 100, 1) if total > 0 else 0.0,
            "flag_rate": round((flagged / total) * 100, 1) if total > 0 else 0.0,
        }
