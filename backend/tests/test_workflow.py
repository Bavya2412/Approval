"""
Workflow unit tests — verifies the LangGraph moderation pipeline end-to-end.

Test Cases:
1. Safe content → should publish directly
2. Flagged content → should route to human review
3. Human approves flagged content → should publish
4. Human rejects flagged content → should notify rejection
5. Human requests revision → should return feedback
6. Invalid/empty input → should return validation error
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from workflow.graph import ModerationWorkflow


class TestWorkflowPipeline:
    """Tests for the full LangGraph workflow execution."""

    def setup_method(self):
        self.wf = ModerationWorkflow()

    # ── Test 1: Safe content publishes directly ──
    def test_safe_content_publishes_directly(self):
        """Content without flagged keywords should be auto-approved and published."""
        result = self.wf.submit(
            content_text="This is a wonderful product review. I really enjoyed using it!",
            author="Alice",
        )

        assert result["moderation_result"] == "approved"
        assert result["final_status"] == "published"
        assert "approved" in result["final_message"].lower() or "published" in result["final_message"].lower()
        assert result["error"] == ""
        assert len(result["flagged_reasons"]) == 0

    # ── Test 2: Flagged content routes to human review ──
    def test_flagged_content_routes_to_review(self):
        """Content with banned keywords should be flagged and queued for review."""
        result = self.wf.submit(
            content_text="I hate this product, it's a total scam and fraud!",
            author="Bob",
        )

        assert result["moderation_result"] == "flagged"
        assert result["final_status"] == "awaiting_review"
        assert len(result["flagged_reasons"]) > 0
        assert any("hate" in reason.lower() or "scam" in reason.lower()
                    for reason in result["flagged_reasons"])

    # ── Test 3: Human approves flagged content → publish ──
    def test_human_approves_flagged_content(self):
        """When a moderator approves flagged content, it should be published."""
        # First, submit flagged content
        submit_result = self.wf.submit(
            content_text="This product is so stupid, I hate it!",
            author="Charlie",
        )
        assert submit_result["final_status"] == "awaiting_review"

        # Then, moderator approves
        review_result = self.wf.review(
            state=submit_result,
            decision="approve",
            notes="Content is frustrated but not malicious.",
        )

        assert review_result["final_status"] == "published"
        assert "approved" in review_result["final_message"].lower() or "published" in review_result["final_message"].lower()

    # ── Test 4: Human rejects flagged content ──
    def test_human_rejects_flagged_content(self):
        """When a moderator rejects flagged content, user should be notified."""
        submit_result = self.wf.submit(
            content_text="Violence and threats are unacceptable!",
            author="Dave",
        )
        assert submit_result["final_status"] == "awaiting_review"

        review_result = self.wf.review(
            state=submit_result,
            decision="reject",
            notes="Content promotes violence.",
        )

        assert review_result["final_status"] == "rejected"
        assert "rejected" in review_result["final_message"].lower()

    # ── Test 5: Human requests revision ──
    def test_human_requests_revision(self):
        """When a moderator requests revision, feedback should be returned."""
        submit_result = self.wf.submit(
            content_text="This is spam spam spam with fraud content!",
            author="Eve",
        )
        assert submit_result["final_status"] == "awaiting_review"

        review_result = self.wf.review(
            state=submit_result,
            decision="revise",
            notes="Please remove inflammatory language and resubmit.",
        )

        assert review_result["final_status"] == "revision_requested"
        assert "revise" in review_result["final_message"].lower() or "revision" in review_result["final_message"].lower() or "feedback" in review_result["final_message"].lower()

    # ── Test 6: Invalid/empty input returns error ──
    def test_empty_input_returns_error(self):
        """Empty or whitespace-only content should fail validation."""
        result = self.wf.submit(content_text="", author="Ghost")

        assert result["error"] != ""
        assert result["final_status"] == "error"

    def test_whitespace_only_input_returns_error(self):
        """Whitespace-only content should fail validation."""
        result = self.wf.submit(content_text="   \n\t  ", author="Ghost")

        assert result["error"] != ""
        assert result["final_status"] == "error"

    # ── Additional edge cases ──
    def test_content_with_html_is_sanitized(self):
        """HTML tags should be stripped from content."""
        result = self.wf.submit(
            content_text="<script>alert('xss')</script>This is a great review!",
            author="Hacker",
        )

        # Should be sanitized and content should process normally
        assert "<script>" not in result.get("sanitized_text", "")

    def test_multiple_flagged_reasons(self):
        """Content with multiple triggers should report all reasons."""
        result = self.wf.submit(
            content_text="I HATE THIS FRAUD SCAM DRUG ABUSE!!!",
            author="Spammer",
        )

        assert result["moderation_result"] == "flagged"
        assert len(result["flagged_reasons"]) >= 2  # Multiple keywords + patterns
