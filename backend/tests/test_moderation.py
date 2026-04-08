"""
Moderation logic unit tests — verifies keyword detection, pattern matching,
sanitization, and edge cases in the moderation node.
"""

import sys
import os
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from nodes.moderation import moderation_node, BANNED_KEYWORDS
from utils.sanitizer import sanitize_text, is_valid_content


class TestModerationNode:
    """Tests for the automated moderation node logic."""

    def _make_state(self, text: str) -> dict:
        return {
            "content_id": "test-001",
            "content_text": text,
            "author": "tester",
            "sanitized_text": text,
            "moderation_result": "",
            "flagged_reasons": [],
            "review_decision": "",
            "reviewer_notes": "",
            "final_status": "",
            "final_message": "",
            "error": "",
            "submitted_at": "",
            "reviewed_at": "",
        }

    def test_clean_content_is_approved(self):
        """Content without any triggers should be approved."""
        state = self._make_state("I absolutely love this product! Wonderful quality.")
        result = moderation_node(state)
        assert result["moderation_result"] == "approved"
        assert len(result["flagged_reasons"]) == 0

    def test_single_banned_keyword_flags(self):
        """A single banned keyword should flag the content."""
        state = self._make_state("I hate this experience")
        result = moderation_node(state)
        assert result["moderation_result"] == "flagged"
        assert any("hate" in r.lower() for r in result["flagged_reasons"])

    def test_multiple_banned_keywords(self):
        """Multiple banned keywords should all be reported."""
        state = self._make_state("This scam is fraud and abuse!")
        result = moderation_node(state)
        assert result["moderation_result"] == "flagged"
        assert len(result["flagged_reasons"]) >= 1

    def test_excessive_caps_flagged(self):
        """Content with 20+ uppercase chars should trigger pattern detection."""
        state = self._make_state("THIS IS ALL CAPS AND VERY AGGRESSIVE SHOUTING")
        result = moderation_node(state)
        assert result["moderation_result"] == "flagged"

    def test_excessive_punctuation_flagged(self):
        """Excessive punctuation (3+ ! or ?) should trigger."""
        state = self._make_state("What is this product even???")
        result = moderation_node(state)
        assert result["moderation_result"] == "flagged"

    def test_url_in_content_flagged(self):
        """URLs in content should be flagged as potential spam."""
        state = self._make_state("Check out this deal at https://example.com/malware")
        result = moderation_node(state)
        assert result["moderation_result"] == "flagged"

    def test_repeated_chars_flagged(self):
        """Repeated characters (5+) should trigger pattern detection."""
        state = self._make_state("This is sooooo annoying!!!!!!")
        result = moderation_node(state)
        assert result["moderation_result"] == "flagged"

    def test_skips_on_prior_error(self):
        """Node should pass through if there's a prior error in state."""
        state = self._make_state("hate scam fraud")
        state["error"] = "Previous error occurred"
        result = moderation_node(state)
        # Should return the state as-is without overwriting
        assert result.get("error") == "Previous error occurred"

    def test_case_insensitive_keyword_detection(self):
        """Keyword detection should be case-insensitive."""
        state = self._make_state("I HATE this SCAM!")
        result = moderation_node(state)
        assert result["moderation_result"] == "flagged"


class TestSanitizer:
    """Tests for the text sanitization utilities."""

    def test_strips_html_tags(self):
        result = sanitize_text("<b>Hello</b> <script>alert('xss')</script> World")
        assert "<b>" not in result
        assert "<script>" not in result
        assert "Hello" in result
        assert "World" in result

    def test_normalizes_whitespace(self):
        result = sanitize_text("Hello    World\n\n\tFoo")
        assert result == "Hello World Foo"

    def test_strips_leading_trailing_spaces(self):
        result = sanitize_text("   Hello World   ")
        assert result == "Hello World"

    def test_enforces_max_length(self):
        long_text = "A" * 10000
        result = sanitize_text(long_text, max_length=5000)
        assert len(result) == 5000

    def test_empty_string_returns_empty(self):
        assert sanitize_text("") == ""

    def test_validation_rejects_empty(self):
        is_valid, error = is_valid_content("")
        assert not is_valid
        assert "empty" in error.lower()

    def test_validation_rejects_too_short(self):
        is_valid, error = is_valid_content("A")
        assert not is_valid

    def test_validation_accepts_normal_content(self):
        is_valid, error = is_valid_content("This is a normal piece of content.")
        assert is_valid
        assert error == ""

    def test_validation_rejects_too_long(self):
        is_valid, error = is_valid_content("A" * 6000)
        assert not is_valid
        assert "5000" in error
