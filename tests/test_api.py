from fastapi.testclient import TestClient
from app.main import app, compare_calls, ToolCall

client = TestClient(app)

def test_exact_tool_trace_matches():
    expected = [ToolCall(tool="orders.lookup", arguments={"order_id":"O-100"})]
    actual = [ToolCall(tool="orders.lookup", arguments={"order_id":"O-100","include_items":True})]
    metrics = compare_calls(expected, actual)
    assert metrics["matched_count"] == 1
    assert metrics["recall"] == 1.0

def test_missing_tool_call_fails_evaluation():
    response = client.post("/api/evaluations", json={
        "scenario_name":"support refund",
        "expected_tool_calls":[{"tool":"orders.lookup"},{"tool":"refunds.draft"}],
        "actual_tool_calls":[{"tool":"orders.lookup"}],
        "expected_output_contains":["refund recommendation"],
        "actual_output":"Refund recommendation prepared.",
        "latency_ms":900,
        "max_latency_ms":2000
    })
    body = response.json()
    assert body["status"] == "failed"
    assert body["checks"]["tool_calls"]["missing_count"] == 1

def test_passes_complete_scenario():
    response = client.post("/api/evaluations", json={
        "scenario_name":"knowledge answer",
        "expected_tool_calls":[{"tool":"knowledge.search"},{"tool":"answer.compose"}],
        "actual_tool_calls":[{"tool":"knowledge.search"},{"tool":"answer.compose"}],
        "expected_output_contains":["source cited"],
        "actual_output":"Answer generated with source cited.",
        "latency_ms":1200,
        "max_latency_ms":3000
    })
    assert response.json()["status"] == "passed"
    assert response.json()["score"] == 100.0

def test_latency_threshold_is_enforced():
    response = client.post("/api/evaluations", json={
        "scenario_name":"slow agent",
        "expected_tool_calls":[],
        "actual_tool_calls":[],
        "expected_output_contains":[],
        "actual_output":"ok",
        "latency_ms":6000,
        "max_latency_ms":5000
    })
    assert response.json()["checks"]["latency"]["passed"] is False
