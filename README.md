# AI Agent Reliability & Regression Testing

A repeatable evaluation harness for AI agents. It compares expected and observed tool-call traces, checks required output phrases, enforces latency thresholds, and returns a structured quality report.

> **Demo scope:** Fixture-based deterministic evaluation. The project does not call an LLM, execute an agent, or connect to a model provider. Supply an expected trace and an observed trace from your own test run.

## Evaluation dashboard preview

![Illustrative agent reliability dashboard](docs/screenshots/evaluation-dashboard-preview.svg)

*Illustrative UI concept. The runnable demo exposes a FastAPI service and Swagger UI, not a browser dashboard.*

## Why agent evaluation matters

A demo that succeeds once is not evidence that an agent is reliable. Tool selection, argument correctness, output quality, and latency can regress when prompts, models, tools, or orchestration code change.

This project provides a small foundation for repeatable checks:
- Did the agent call the expected tools?
- Were the required arguments present?
- Did it follow the expected order?
- Did the final response contain required information?
- Did the run stay within its latency budget?

## Features

- **Tool-call trace comparison** with expected vs. observed tools and argument subsets.
- **Precision and recall metrics** for tool selection.
- **Order-sensitive pass/fail** checks to catch workflow regressions.
- **Output assertions** for required response phrases.
- **Latency budget** with explicit threshold reporting.
- **Weighted evaluation score** and actionable pass/fail recommendation.
- FastAPI, synthetic evaluation fixture, tests, Docker, and GitHub Actions CI for Python 3.11/3.12.

## Architecture

![Evaluation architecture](docs/architecture.svg)

```mermaid
flowchart TD
  A[Evaluation scenario] --> B[Expected tool trace]
  A --> C[Observed agent trace]
  B --> D[Trace comparator]
  C --> D
  D --> E[Tool precision and recall]
  F[Observed response] --> G[Output assertions]
  H[Latency measurement] --> I[Threshold check]
  E --> J[Evaluation report]
  G --> J
  I --> J
```

## Quick start

Requires Python 3.11+.

```bash
git clone https://github.com/HardikPaghdar/ai-agent-reliability-testing.git
cd ai-agent-reliability-testing
python -m venv .venv
source .venv/bin/activate
# Windows: .venv\Scripts\Activate.ps1
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs. No API key is required.

## Run an evaluation

```bash
curl -X POST http://127.0.0.1:8000/api/evaluations \
  -H "Content-Type: application/json" \
  --data-binary @examples/evaluation_run.json
```

The response contains:
- Overall score and pass/fail status.
- Tool-call counts, matches, missing calls, unexpected calls, precision, and recall.
- Output assertion results.
- Actual latency and configured threshold.
- A recommendation for the next review step.

## API reference

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/api/scenarios` | List example evaluation scenario types |
| POST | `/api/evaluations` | Evaluate expected vs. observed behavior |

## Evaluation logic

**Tool trace matching:** Each expected call must match an observed call with the same tool name and all expected argument key/value pairs. Additional observed arguments are allowed. Precision and recall are calculated from matched calls. The final gate also requires the full trace to match exactly and in order.

**Output assertions:** Every required phrase must appear in the observed output, case-insensitively. These are simple string checks, not semantic quality evaluation.

**Latency:** The observed latency must be less than or equal to the scenario's maximum latency.

**Score:** 50% tool-call recall, 30% output assertion pass rate, and 20% latency gate. The score is a compact diagnostic metric; a failed hard gate still results in a failed evaluation even if the numeric score is relatively high.

## Example scenario types

| Scenario | Expected workflow |
|---|---|
| Support refund review | Order lookup → policy check → refund draft |
| CRM contact update | CRM lookup → validation → approval request |
| Knowledge answer | Knowledge retrieval → answer composition |

These are illustrative scenario descriptions. The API currently evaluates the traces supplied in each request rather than running those workflows.

## Project structure

```text
app/main.py                              # Trace comparator, metrics and evaluation API
examples/evaluation_run.json            # Sample expected and observed trace
tests/test_api.py                       # Metric and API tests
docs/architecture.svg                   # Evaluation workflow diagram
docs/screenshots/evaluation-dashboard-preview.svg
.github/workflows/ci.yml                # Python 3.11 / 3.12 CI
pyproject.toml
Dockerfile
```

## Tests and Docker

```bash
pytest -q
docker build -t ai-agent-reliability-testing .
docker run --rm -p 8000:8000 ai-agent-reliability-testing
```

Then open http://127.0.0.1:8000/docs.

## Limitations

- This is an evaluation harness, not an agent runtime or model benchmark.
- Tool matching uses names and expected argument subsets; it does not assess tool side effects.
- Output checks are phrase-based and do not measure factuality, helpfulness, or semantic correctness.
- Latency is supplied by the caller; the service does not measure an agent run itself.
- Evaluation results are returned per request and are not persisted.
- No statistical significance, multi-run variance, token cost, or model-provider telemetry is included.
- Production use needs versioned datasets, durable run history, access controls, and review of evaluation coverage.

## Possible extensions

- Dataset versioning and regression baselines.
- Multi-run evaluation with variance and confidence intervals.
- LLM-as-judge checks with calibrated rubrics and human adjudication.
- OpenTelemetry traces, token/cost metrics, and model latency collection.
- LangGraph, CrewAI, and custom agent-runner adapters.
- CI gates that compare a branch against a protected evaluation baseline.

## Related projects

- [AI Agent Evaluation Platform](https://github.com/HardikPaghdar/ai-agent-evaluation-platform) — broader agent evaluation workflows.
- [LLM Evaluation & Observability Platform](https://github.com/HardikPaghdar/llm-evaluation-observability-platform) — LLM quality and monitoring concepts.
- [AI Automated QA Test Generator](https://github.com/HardikPaghdar/ai-automated-qa-test-generator) — test generation automation.
- [More projects on my portfolio](https://hardikpaghdar.netlify.app/).

## License

MIT — see [LICENSE](LICENSE).
