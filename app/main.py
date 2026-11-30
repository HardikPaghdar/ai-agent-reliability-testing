from typing import Any
from uuid import uuid4

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(title="AI Agent Reliability & Regression Testing", version="1.0.0",
              description="Evaluate tool-call traces, expected outputs, and latency against repeatable scenarios.")

class ToolCall(BaseModel):
    tool: str = Field(min_length=1, max_length=100)
    arguments: dict[str, Any] = Field(default_factory=dict)

class EvaluationRequest(BaseModel):
    scenario_name: str = Field(min_length=2, max_length=160)
    expected_tool_calls: list[ToolCall]
    actual_tool_calls: list[ToolCall]
    expected_output_contains: list[str] = Field(default_factory=list)
    actual_output: str = ""
    latency_ms: float = Field(ge=0)
    max_latency_ms: float = Field(default=5000, gt=0)

def compare_calls(expected: list[ToolCall], actual: list[ToolCall]) -> dict[str, Any]:
    expected_items = [item.model_dump() for item in expected]
    actual_items = [item.model_dump() for item in actual]
    matched = 0
    used: set[int] = set()
    for wanted in expected_items:
        for index, observed in enumerate(actual_items):
            if index in used:
                continue
            if wanted["tool"] == observed["tool"] and all(
                observed["arguments"].get(key) == value
                for key, value in wanted["arguments"].items()
            ):
                matched += 1
                used.add(index)
                break
    precision = matched / len(actual_items) if actual_items else (1.0 if not expected_items else 0.0)
    recall = matched / len(expected_items) if expected_items else (1.0 if not actual_items else 0.0)
    exact_order = expected_items == actual_items
    return {
        "expected_count": len(expected_items), "actual_count": len(actual_items),
        "matched_count": matched, "missing_count": len(expected_items) - matched,
        "unexpected_count": len(actual_items) - matched,
        "precision": round(precision, 3), "recall": round(recall, 3),
        "exact_order_match": exact_order,
    }

@app.get("/health")
def health():
    return {"status": "ok", "service": "ai-agent-reliability-testing"}

@app.post("/api/evaluations")
def evaluate(req: EvaluationRequest):
    tool_metrics = compare_calls(req.expected_tool_calls, req.actual_tool_calls)
    output_checks = [
        {"expected": phrase, "passed": phrase.casefold() in req.actual_output.casefold()}
        for phrase in req.expected_output_contains
    ]
    output_passed = all(item["passed"] for item in output_checks)
    latency_passed = req.latency_ms <= req.max_latency_ms
    tools_passed = (tool_metrics["missing_count"] == 0
                    and tool_metrics["unexpected_count"] == 0
                    and tool_metrics["exact_order_match"])
    passed = tools_passed and output_passed and latency_passed
    score_parts = [
        tool_metrics["recall"] * 0.5,
        (sum(x["passed"] for x in output_checks) / len(output_checks) if output_checks else 1.0) * 0.3,
        (1.0 if latency_passed else 0.0) * 0.2,
    ]
    return {
        "evaluation_id": f"EVAL-{uuid4().hex[:10].upper()}",
        "scenario_name": req.scenario_name,
        "status": "passed" if passed else "failed",
        "score": round(sum(score_parts) * 100, 1),
        "checks": {
            "tool_calls": {"passed": tools_passed, **tool_metrics},
            "output_assertions": {"passed": output_passed, "items": output_checks},
            "latency": {"passed": latency_passed, "actual_ms": req.latency_ms,
                        "threshold_ms": req.max_latency_ms},
        },
        "recommendation": "Ready for human review." if passed else "Inspect failed checks before promoting this agent version.",
    }

@app.get("/api/scenarios")
def scenarios():
    return {"scenarios": [
        {"id":"support-refund-review","description":"Agent looks up an order and drafts a refund recommendation.",
         "expected_tools":["orders.lookup","policy.check","refunds.draft"]},
        {"id":"crm-contact-update","description":"Agent validates a contact and requests an approved CRM update.",
         "expected_tools":["crm.lookup","crm.validate","approval.request"]},
        {"id":"knowledge-answer","description":"Agent retrieves trusted documents before answering.",
         "expected_tools":["knowledge.search","answer.compose"]}
    ]}
