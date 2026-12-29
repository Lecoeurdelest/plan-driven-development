# Logic verification and evidence

## Contracts and program analysis

Extract obligations independently of code: entities, inputs, preconditions, exact predicates/units, time windows, state transitions, required outputs, forbidden effects, exceptions, retries, and idempotency. Preserve source references and unresolved ambiguities. Deriving both code and expected behavior from the same implementation can conceal the same defect twice.

Use NLP/semantic retrieval to map domain terms to candidate symbols. Similarity supports discovery, not correctness. Keep mappings in a sidecar file rather than adding inline comments everywhere.

Use language-aware AST parsing, symbol/type resolution where available, call graphs, control-flow graphs, and data-flow or taint analysis. Check callees and error paths. Compare guards, ordering, effects, units, and transitions. Similar graph shapes can mean opposite behavior; equivalent refactorings may have different shapes.

Bounded symbolic checks can help supported predicates. Retain assumptions, bounds, and counterexamples. Unmodeled dynamic calls, reflection, concurrency, external libraries, unsupported syntax, or timeouts are limitations. No finding under incomplete analysis is not proof of absence.

Record analyzer-adapter capabilities. Python's `ast` supplies syntax, not complete control/data flow. Tools such as CodeQL may supply deeper models for supported environments. Consult current official documentation when selecting/installing tools. Never describe a parser or regex as a full logic verifier.

## Behavioral checks

Select boundary/negative cases, property tests, model-based state transitions, integration checks, and device observations according to the requirement. Define expectations from the plan. Branch coverage measures exercised outcomes rather than correctness.

Targeted mutation tests can expose tests that miss changed operators, removed guards, or reversed transitions. Report surviving, unexecuted, invalid, and equivalent mutants accurately; do not impose a universal mutation score.

Example: "offline more than 20% of the window" needs cases at and around the boundary. An invariant forbidding entitlement reads on a free relay path needs dependency/flow evidence; a passing paid-user test is insufficient. Do not copy these product examples into unrelated projects.

## Complexity and comments

Suggested per-function budgets: cyclomatic complexity 10, cognitive complexity 15, nesting depth 3. These are configurable policies, not universal testing standards. Pin language/analyzer definitions. Report unsupported metrics; separate generated/vendor code using explicit scope.

Use complexity to trigger refactoring review. Explain only necessary complex algorithms, invariants, subtle domain behavior, timing, or concurrency. Low structural scores may still hide complex logic. Do not demand comments on ordinary functions, use comment-density targets, or clear complexity violations merely by adding comments. Record justified exceptions with scope, reason, and revalidation conditions.

Avoid comment-sensitive maintainability indexes as primary gates. Prefer meaningful behavior checks over implementation-mirroring tests or coverage padding.

## Completion basis

`verification.completion_policy` chooses the basis per risk level.

| Basis | A criterion can pass when | Use |
|---|---|---|
| `evidence` (default) | Every required check passed, at least one of them executed behavior, the build passed, and, for critical requirements or where the plan asks for it, an independent review passed | Most projects |
| `calibrated` | Every required check passed, a calibrated confidence meets its threshold, and, for the data task or where the plan asks for it, an independent review passed | Optional, for critical requirements in projects that own a validated calibration |

An independent reviewer is a different person or a separate agent context that did not write the change and judges it against the plan, not the author's summary. A new session that did not write the change counts; the author's own second look does not. Where a review is required, start a subagent for it as soon as the checks pass, if the host offers one; otherwise that task stays `verifying` until the next session, which is then the reviewer, has reviewed it, while dependent work goes on. A person may still record a manual completion decision, kept distinct from a gate pass. A review of the data task runs the program on a copy or on test data, never on the real data, and tries each way to lose or damage it that can happen there: two changes at once, an interrupted write, a damaged file, an older file. Data lost this way fails the review and is repaired before anything builds on it; the artifacts show each run. A review stays valid until the code it covers changes or, for the data task, until any change opens that task again: carry it into the next report and name the version it covered. Where no review is required, record it as `not_run` with the reason.

Decide per required criterion, without averaging:
- **Fail:** confirmed violation, failed mandatory check, failed build, or rejected review.
- **Inconclusive:** ambiguity, or incomplete, stale, missing, unsupported, or untrusted evidence; under `calibrated`, also insufficient or uncalibrated confidence.
- **Pass:** every criterion and check passes with current, complete evidence for its basis.

A hard failure overrides everything else. Scope pass to the selected task; never imply the entire product is correct. A failure blocks completion and dependents while permitting repair and unrelated work; a missing review never blocks dependents. Once a rejected change is repaired and its checks pass, the review counts as missing, not rejected.

## Confidence

Confidence is needed only for the `calibrated` basis. Under `evidence`, leave it `null`; the gate ignores it. Separate semantic similarity, evidence completeness, and alignment confidence. Confidence is per criterion and bounded by declared scope, as a finite value in `[0,1]`.

Never use invented weights or LLM self-ratings as correctness probabilities. Calibration needs independently reviewed correct/incorrect pairs, realistic defects, equivalent refactorings, project-separated holdout evaluation, reliability assessment, and measured false-pass rates with uncertainty. It must apply to current languages, requirement types, evaluator versions, and scope. Repeated model agreement alone is not independent evidence. This skill ships no calibration tool.

Provisional thresholds are standard 0.95 and critical 0.99. They are policy targets until validation supports them. An explicitly authorized policy amendment remains a policy change, not measured success.

## Evidence shape

The bundled metadata gate reads:
- `schema_version: 1`, `task_id`, `spec_hash` (SHA-256 of exact model bytes), `source_hash` (SHA-256 of the runner's complete input snapshot).
- `build`, for the `evidence` basis: `status` pass with nonempty `artifacts`, or `not_applicable` with a `reason`.
- `review`, for the `evidence` basis, for the stored-data task, and for tasks with a criterion that lists `manual_review`: `status`, `reviewer`, `author`, and nonempty `artifacts`. Reviewer and author must differ; for two sessions of one agent, name the session. `not_run` with a nonempty `reason` is accepted when the task has no critical or stored-data requirement and no criterion that lists `manual_review`; list that method where the plan asks for a review. The result's `reviewed` is `true` only for an accepted review and `null` when the gate did not look at one.
- `calibration`, for the `calibrated` basis: `status: validated`, nonempty `id`, `artifact`, `evaluator_version`, `applicable: true`, only after verifying these claims.
- `criteria`: one record per selected task criterion: `id`, `status`, `confidence`, `analysis_complete`, `checks`.
- Each check: `method`, `status`, `artifacts`. Include every method required by the model. Statuses: pass, fail, inconclusive, not_run.

Also retain source locations, obligation mappings, analyzer/model/prompt versions, limitations, test IDs, commands, environment, results, counterexamples, artifact digests, and time of execution. Keep original runner outputs including failures. Never edit test artifacts to manufacture success.

The helper cannot authenticate artifacts, reviewer identity, or calibration. Inspect referenced records and verify their provenance and scope. Compute the current snapshot independently of the report, including relevant code, dependencies, tests, config, and uncommitted edits. A commit SHA does not describe a dirty tree.

## Primary references

These support techniques, not the proposed thresholds. Recheck official guidance when version behavior matters.
- [Complexity metrics](https://docs.sonarsource.com/sonarqube-server/user-guide/code-metrics/metrics-definition)
- [CodeQL data flow](https://codeql.github.com/docs/writing-codeql-queries/about-data-flow-analysis/)
- [CodeQL Python control flow](https://codeql.github.com/docs/codeql-language-guides/analyzing-control-flow-in-python/)
- [Python AST](https://docs.python.org/3/library/ast.html)
- [Branch coverage](https://coverage.readthedocs.io/en/latest/branch.html)
- [Stateful tests](https://hypothesis.readthedocs.io/en/latest/stateful.html)
- [Mutation outcomes](https://stryker-mutator.io/docs/mutation-testing-elements/mutant-states-and-metrics/)
- [Calibration research](https://proceedings.mlr.press/v70/guo17a.html)
- [Radon metrics](https://radon.readthedocs.io/en/latest/intro.html)
