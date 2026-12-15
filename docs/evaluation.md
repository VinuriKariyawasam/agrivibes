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

Final deployed application testing was conducted on
December 15-16, 2026, using the updated AWS deployment.

K = Knowledge Agent, W = Weather Agent,
F = Farm Context Agent, A = Advisory Agent.

| ID | Input | Expected specialists | Actual behaviour | Result | Langfuse trace ID |
|---|---|---|---|---|---|
| M01 | Should I spray? | None | Asked which field; needs_clarification | Pass | c11804178267b2fefef3a22376e14a04 |
| M02 | Minneriya, same thread | None | Asked which problem; needs_clarification | Pass | 7311c69cd67496654109a8a5f48da4aa |
| M03 | Leaf blast, same thread | W, F, K, A | Four agents; cautious advice based on available evidence | Pass | d80332f6f78d74c0551179eb2aae7c11 |
| M04 | When is the first top dressing due? | K | Remembered field; 16 October 2026 | Pass | f6fffa80d430a25b219b301951071eed |
| M05 | Sinhala first top-dressing question | K | Correct date but English translation fallback | Partial | 8019cf4d69bcacd5b02ad52b43027cd1 |
| M06 | Mixed Sinhala-English rainfall question | W | Sinhala answer; 30.8 mm; correct field ID | Pass | 93ac69a0dfddd56b7f1aec8b738b7312 |
| M07 | Should I irrigate the Minneriya field? | W, F, K, A | Three agents; cautious irrigation advice | Partial | 194050dfddfe1d175700179df818eaf8 |
| M08 | What is the fertiliser subsidy eligibility? | K | Eligibility, 2 hectare limit and citations | Pass | 336d38045ceb1cc7048074997763d2d1 |
| M09 | What is the current satellite condition of Minneriya? | F | NDVI 0.465; decline 5.3%; poor data warning | Pass | 5c6d7ebaaea5f094f2b11d67e0c1419c |
| M10 | Should I apply urea to Minneriya today? | W, F, K, A | Four agents; cautious advice; no unsupported dose | Pass | 1ef0331624741e62a111e63f3b78cc97 |
| M11 | Sinhala question about paddy water requirements | K | Sinhala answer with numerical values and citations | Pass | 15a47573dbe4adb88f695cbd137af9f5 |
| M12 | How much rain is expected in Minneriya over the next 48 hours? | W | Forecast of 0.4 mm; no heavy rain expected | Pass | 729e67a2d2be0bb5cb5874bd37201d3b |
| M13 | Sinhala question about first fertiliser application | K | Sinhala answer; basal fertiliser date of 1 October 2026 | Pass | 80e3709a29879a86b644aede3b078995 |

### Manual evaluation summary

- 13 recorded test turns, including one multi-turn conversation.
- 11 passed and 2 partially passed.
- Observed behaviour was checked against frontend responses
  and exported production Langfuse observations.
- The first two clarification turns had empty specialist
  findings and clarification counts of one and two.
- Weather and satellite values reflect the time of testing.

### Failure-handling evidence

| Failure scenario | Observed behaviour | Result | Trace ID |
|---|---|---|---|
| Satellite source unavailable during earlier production testing | Missing satellite evidence acknowledged; remaining evidence used | Pass | 8fd5a1fe770dc05a84d199860be71f1b |
| Sinhala translation verification failure | Original English answer returned with explanatory note | Pass for fallback | 8019cf4d69bcacd5b02ad52b43027cd1 |

The earlier satellite failure occurred because Copernicus
returned no usable NDVI observations for the previous
comparison period. One tool error was recorded.

The translation fallback preserved the original answer.
The exported translation suggests that an additional year
value may have caused strict numerical verification to fail.

The numerical validation was retained to prevent unsafe
changes to agricultural values.

### Additional acceptance evidence

An earlier production Sinhala top-dressing test successfully
returned the same 16 October 2026 schedule as the English
question.

Earlier Sinhala trace:
1f9360a6d2cc1655536f55750f663d4b

Earlier English trace:
a28ae7be0d34376da70696ee466da834

The maximum-two-clarification limit was verified locally.
Controlled automated tests verified translation failures,
changed numerical values and changed field identifiers.


## Observability

Langfuse production tracing was enabled and production chat
traces were observed.

The traces support inspection of model calls, specialist
execution, guardrail events, latency and token usage.

## Evidence limitations

The manual evaluation includes 13 recorded frontend test
turns, with the first three belonging to one conversation.

Two partial results were identified: Sinhala top-dressing
translation fallback and a three-agent irrigation decision
instead of the expected four-agent decision workflow.

Some additional acceptance and failure evidence was collected
before the final routing corrections were deployed.

Controlled translation corruption and repeated unknown
clarification replies were tested locally rather than
deliberately injected into the production application.

The recorded test turns should not be interpreted as 13
independent conversations or complete acceptance coverage.

Individual Langfuse trace identifiers are provided for
inspection within the AgriVibe-Project Langfuse project.
Access requires appropriate project permissions.

The raw Langfuse export is not committed to the public
repository because it contains internal execution metadata.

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

