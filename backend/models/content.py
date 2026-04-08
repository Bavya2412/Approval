"""
In-memory content store for persisting content items and their moderation state.
In production, this would be backed by a database — here we use a dict for simplicity.
"""

import threading
from typing import Dict, List, Optional
from datetime import datetime


class ContentItem:
    """Represents a single piece of content flowing through the moderation pipeline."""

    def __init__(self, content_id: str, text: str, author: str):
        self.content_id = content_id
        self.text = text
        self.author = author
        self.sanitized_text = ""
        self.status = "pending"               # pending | approved | flagged | awaiting_review | published | rejected | revision_requested
        self.moderation_result = ""            # approved | flagged
        self.flagged_reasons: List[str] = []
        self.review_decision = ""              # approve | reject | revise
        self.reviewer_notes = ""
        self.final_message = ""
        self.submitted_at = datetime.utcnow().isoformat()
        self.reviewed_at = ""
        self.workflow_state: Optional[dict] = None  # Stores partial state for resume

    def to_dict(self) -> dict:
        return {
            "content_id": self.content_id,
            "text": self.text,
            "author": self.author,
            "sanitized_text": self.sanitized_text,
            "status": self.status,
            "moderation_result": self.moderation_result,
            "flagged_reasons": self.flagged_reasons,
            "review_decision": self.review_decision,
            "reviewer_notes": self.reviewer_notes,
            "final_message": self.final_message,
            "submitted_at": self.submitted_at,
            "reviewed_at": self.reviewed_at,
        }


class ContentStore:
    """Thread-safe in-memory store for content items."""

    def __init__(self):
        self._store: Dict[str, ContentItem] = {}
        self._lock = threading.Lock()

    def add(self, item: ContentItem) -> None:
        with self._lock:
            self._store[item.content_id] = item

    def get(self, content_id: str) -> Optional[ContentItem]:
        with self._lock:
            return self._store.get(content_id)

    def update_status(self, content_id: str, status: str, **kwargs) -> Optional[ContentItem]:
        with self._lock:
            item = self._store.get(content_id)
            if item:
                item.status = status
                for key, value in kwargs.items():
                    if hasattr(item, key):
                        setattr(item, key, value)
            return item

    def get_pending(self) -> List[ContentItem]:
        with self._lock:
            return [item for item in self._store.values() if item.status == "awaiting_review"]

    def get_all(self, status_filter: Optional[str] = None) -> List[ContentItem]:
        with self._lock:
            if status_filter:
                return [item for item in self._store.values() if item.status == status_filter]
            return list(self._store.values())

    def clear(self) -> None:
        with self._lock:
            self._store.clear()

    @property
    def count(self) -> int:
        with self._lock:
            return len(self._store)
