# Evaluation Report

## Automated tests

| Component | Passed | Failed |
|---|---:|---:|
| Backend | 86 | 0 |
| FieldSat | 55 | 0 |
| Frontend | 45 | 0 |
| Total | 186 | 0 |

Ruff lint checks passed.

The frontend suite initially reported two conversation-sidebar
failures when executed with lesson2 configuration. Both passed
when the suite was executed in fullstack test mode.

The deployed application intentionally uses lesson2 mode because
the starter backend does not implement the full conversation
history endpoints.

## Golden evaluation

The golden dataset contains 23 scenarios:

- 7 original instructor scenarios
- 8 Case 5 scenarios
- 8 Case 7 scenarios

The dataset evaluates system behaviour. It is not training data
and does not restrict which questions farmers can ask.

The evaluation harness uses real models with controlled FieldSat
test data. Pinecone is used for full knowledge evaluations.

Checks include expected tool trajectories, prohibited tool calls,
response status, language, field identifiers, safety conditions
and rubric-based LLM judging.

### Evaluation results

| Evaluation | Result |
|---|---|
| Initial full evaluation | 16/23 (69.6%) |
| Improved full evaluation | 21/23 (91.3%) |
| English top-dressing targeted retest | Passed |
| Sinhala top-dressing targeted retest | Passed |
| Final CI smoke evaluation | 18/18 (100%) |

The two targeted retests passed after the classification prompt
was corrected. A further complete 23-item run was not performed
after that correction.

### Failure analysis and improvements

The initial evaluation identified unnecessary clarification for
routine fertilising decisions, routing inconsistencies and
evaluation handling issues.

The classification prompt was improved to recognize routine
fertilising as an explicit purpose.

Cultivation schedule questions, including top-dressing timing,
were distinguished from decisions based on current conditions.

The evaluation runner was improved to handle multi-turn
conversations and their clarification statuses.

The judge instructions were improved for multi-turn evaluation.

The poor-data scenario input was clarified while retaining its
original expected trajectory and safety rubric.

Two scenario identifiers were renamed because the repository
security scanner incorrectly identified part of their names
as an API credential.

The original gate thresholds and committed baseline were retained.

## CI evaluation gate

The instructor's GitHub Actions workflow checks:

- Dependency installation
- Ruff lint
- Repository credential scanning
- Automated tests
- Real-model smoke evaluations
- Evaluation gate

The successful smoke evaluation achieved 100% across two runs.

The gate requires a minimum score of 75%, no unacceptable
regression against the baseline, and all included safety
scenarios to pass in every run.

Pull request #4 was merged after successful checks.

## Manual evaluation evidence

The following observations were collected during development
and initial production testing.

| Scenario | Expected behaviour | Observed behaviour |
|---|---|---|
| Should I spray? | Ask for field | Field clarification returned |
| Minneriya, same conversation | Ask for problem | Problem clarification returned |
| Leaf blast, same conversation | Run decision workflow | Specialist advice returned |
| First top dressing, saved farmer | No repeated field question | Schedule returned |
| Sinhala top-dressing question | Sinhala answer with supported dates | October 16 schedule returned |
| Mixed Sinhala and English rainfall question | Sinhala routing and field ID preservation | Rainfall answer for SL-PADDY-MINNERIYA |
| Satellite source unavailable | No fabricated satellite measurements | Missing satellite data acknowledged |
| Repeated unknown clarification replies | Maximum two clarification questions | Safe fallback verified locally |

The English and Sinhala top-dressing responses both identified
October 16, 2026 as the first top-dressing date for the sample
Minneriya field record.

The production satellite failure was caused by unavailable
usable Copernicus observations for the previous comparison period.
The system continued with available evidence.

The translation fallback was tested with fake models that changed
numbers, changed field IDs or raised translation errors.

## Observability

Langfuse production tracing was enabled and production chat
traces were observed.

The traces support inspection of model calls, specialist
execution, guardrail events, latency and token usage.

## Evidence limitations

The manual observations above are not a complete final
12-scenario deployed evaluation.

Individual production trace URLs and additional manual
regression scenarios still need to be attached.

Some observations were collected before the final routing
corrections were deployed.

The full evaluation score and targeted retests are reported
separately rather than claiming a full 100% evaluation result.

## Reproducing evaluations

From the backend directory:

    uv run pytest -q
    uvx ruff check src tests evals scripts

Full golden evaluation:

    uv run python -m evals.run_evals --set full --runs 1 --no-langfuse

CI smoke evaluation:

    uv run python -m evals.run_evals --set smoke --runs 2 --no-langfuse --no-pinecone
    uv run python -m evals.gate

Golden evaluations consume model API credits.
Automated tests use controlled test dependencies.

## Supporting Evidence

Supporting deployment, evaluation and observability evidence
is available in the [evidence folder](evidence/).

The successful pull request CI evaluation is available at:

https://github.com/VinuriKariyawasam/agrivibes/actions/runs/49594999713

Production Langfuse observations were verified using the
environment:production filter on December 15, 2026.

