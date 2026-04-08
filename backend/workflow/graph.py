"""
LangGraph Workflow Definition — Human-in-the-Loop Content Moderation

Assembles the full StateGraph with conditional branching:
  SubmissionNode → ModerationNode → [conditional]
    → "approved"  → PublishNode → END
    → "flagged"   → HumanReviewNode → END (awaits resume)
    
On resume (after human decision):
  ReviewDecisionNode → [conditional]
    → "approve" → PublishNode → END
    → "reject"  → RejectNode → END
    → "revise"  → RevisionNode → END
"""

from typing import Dict, Any
from langgraph.graph import StateGraph, END

from workflow.state import ModerationState
from nodes.submission import submission_node
from nodes.moderation import moderation_node
from nodes.human_review import human_review_node, apply_review_decision
from nodes.final_action import publish_node, reject_node, revision_node
from utils.logger import get_logger

logger = get_logger("WorkflowGraph")


# ── Routing functions ──

def route_after_moderation(state: ModerationState) -> str:
    """Route based on automated moderation result."""
    if state.get("error"):
        logger.warning("Routing to error end due to previous error.")
        return "publish"  # Fallback — errors already captured in state

    result = state.get("moderation_result", "")
    logger.info(f"Routing after moderation: result='{result}'")

    if result == "approved":
        return "approved"
    elif result == "flagged":
        return "flagged"
    else:
        logger.warning(f"Unknown moderation result '{result}', defaulting to flagged for safety")
        return "flagged"


def route_after_review(state: ModerationState) -> str:
    """Route based on human reviewer's decision."""
    decision = state.get("review_decision", "")
    logger.info(f"Routing after human review: decision='{decision}'")

    if decision == "approve":
        return "approve"
    elif decision == "reject":
        return "reject"
    elif decision == "revise":
        return "revise"
    else:
        logger.warning(f"Unknown review decision '{decision}', defaulting to reject")
        return "reject"


# ── Graph builders ──

def build_submission_graph() -> StateGraph:
    """
    Build the initial submission workflow graph.
    This graph runs from submission through moderation.
    If content is approved, it publishes directly.
    If flagged, it queues for human review and stops.
    """
    logger.info("Building submission workflow graph...")

    workflow = StateGraph(ModerationState)

    # Add nodes
    workflow.add_node("SubmissionNode", submission_node)
    workflow.add_node("ModerationNode", moderation_node)
    workflow.add_node("PublishNode", publish_node)
    workflow.add_node("HumanReviewNode", human_review_node)

    # Linear path: Submission → Moderation
    workflow.set_entry_point("SubmissionNode")
    workflow.add_edge("SubmissionNode", "ModerationNode")

    # Conditional branching after moderation
    workflow.add_conditional_edges(
        "ModerationNode",
        route_after_moderation,
        {
            "approved": "PublishNode",
            "flagged": "HumanReviewNode",
        }
    )

    # Terminal edges
    workflow.add_edge("PublishNode", END)
    workflow.add_edge("HumanReviewNode", END)

    return workflow.compile()


def build_review_graph() -> StateGraph:
    """
    Build the review decision workflow graph.
    This graph handles the resume path after a human moderator submits a decision.
    """
    logger.info("Building review decision workflow graph...")

    workflow = StateGraph(ModerationState)

    # Add nodes
    workflow.add_node("ReviewDecisionNode", apply_review_decision)
    workflow.add_node("PublishNode", publish_node)
    workflow.add_node("RejectNode", reject_node)
    workflow.add_node("RevisionNode", revision_node)

    # Entry point
    workflow.set_entry_point("ReviewDecisionNode")

    # Conditional branching after review decision
    workflow.add_conditional_edges(
        "ReviewDecisionNode",
        route_after_review,
        {
            "approve": "PublishNode",
            "reject": "RejectNode",
            "revise": "RevisionNode",
        }
    )

    # Terminal edges
    workflow.add_edge("PublishNode", END)
    workflow.add_edge("RejectNode", END)
    workflow.add_edge("RevisionNode", END)

    return workflow.compile()


class ModerationWorkflow:
    """
    Orchestrates the full HITL moderation workflow using two LangGraph sub-graphs:
    1. Submission graph — processes new content through auto-moderation
    2. Review graph — resumes paused workflows after human decisions
    """

    def __init__(self):
        logger.info("Initializing Moderation Workflow Engine...")
        self.submission_graph = build_submission_graph()
        self.review_graph = build_review_graph()
        logger.info("Moderation Workflow Engine ready ✓")

    def submit(self, content_text: str, author: str = "anonymous", content_id: str = "") -> Dict[str, Any]:
        """
        Run the submission workflow for new content.
        Returns the final state after auto-moderation.
        """
        initial_state: ModerationState = {
            "content_id": content_id,
            "content_text": content_text,
            "author": author,
            "sanitized_text": "",
            "moderation_result": "",
            "flagged_reasons": [],
            "review_decision": "",
            "reviewer_notes": "",
            "final_status": "pending",
            "final_message": "",
            "error": "",
            "submitted_at": "",
            "reviewed_at": "",
        }

        logger.info("=" * 60)
        logger.info(f"Starting submission workflow for content from '{author}'")

        try:
            final_state = self.submission_graph.invoke(initial_state)
            logger.info(f"Submission workflow completed. Status: {final_state.get('final_status')}")
            return dict(final_state)
        except Exception as e:
            logger.error(f"Submission workflow failed: {e}")
            return {
                **initial_state,
                "error": str(e),
                "final_status": "error",
                "final_message": f"Workflow error: {str(e)}",
            }

    def review(self, state: Dict[str, Any], decision: str, notes: str = "") -> Dict[str, Any]:
        """
        Resume a paused workflow with a human review decision.
        Takes the stored state, injects the decision, and runs the review sub-graph.
        """
        # Inject the moderator's decision into the state
        state["review_decision"] = decision
        state["reviewer_notes"] = notes

        logger.info("=" * 60)
        logger.info(f"Resuming workflow with review decision: '{decision}'")

        try:
            final_state = self.review_graph.invoke(state)
            logger.info(f"Review workflow completed. Status: {final_state.get('final_status')}")
            return dict(final_state)
        except Exception as e:
            logger.error(f"Review workflow failed: {e}")
            return {
                **state,
                "error": str(e),
                "final_status": "error",
                "final_message": f"Review workflow error: {str(e)}",
            }


# ── Standalone demonstration ──
if __name__ == "__main__":
    wf = ModerationWorkflow()

    print("\n" + "=" * 70)
    print("🛡️  DEMONSTRATING HITL CONTENT MODERATION WORKFLOW 🛡️")
    print("=" * 70)

    # Test 1: Safe content
    print("\n--- Test 1: Safe Content ---")
    result = wf.submit("This is a wonderful product review. I really enjoyed it!", "Alice")
    print(f"  Status: {result['final_status']}")
    print(f"  Message: {result['final_message']}")

    # Test 2: Flagged content
    print("\n--- Test 2: Flagged Content ---")
    result = wf.submit("I hate this product, it's a complete scam and fraud!", "Bob")
    print(f"  Status: {result['final_status']}")
    print(f"  Message: {result['final_message']}")
    print(f"  Reasons: {result['flagged_reasons']}")

    # Test 3: Resume with approval
    print("\n--- Test 3: Resume — Approve Flagged Content ---")
    resumed = wf.review(result, "approve", "Content is borderline but acceptable.")
    print(f"  Status: {resumed['final_status']}")
    print(f"  Message: {resumed['final_message']}")

    print("\n" + "=" * 70)
