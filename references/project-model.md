# Project model and lifecycle

## Common model

Use one YAML/JSON object. Preserve extra project-specific fields. Keep execution status out of this specification.

| Field | Required common shape |
|---|---|
| `schema_version` | Integer `1` |
| `project` | Stable `id`, `plan_file` |
| `components` | Objects with `id`, `title` |
| `decisions` | Objects with `id`, `title`, `status`: proposed, accepted, rejected, superseded |
| `requirements` | Objects with `id`, `title`, `risk`: standard or critical, `source` (file/section), nonempty `acceptance` |
| Each acceptance criterion | Globally unique `id`, explicit `statement`, nonempty `verification` method-name list |
| `tasks` | `id`, `title`, lists `requirement_ids`, `component_ids`, `decision_ids`, `depends_on`, `acceptance_ids` |
| `verification` | `completion_policy` mapping `standard` and `critical` to `evidence` or `calibrated`; `thresholds` when either is `calibrated`; `stored_data`: ID of the requirement that keeps stored data intact, or `none`; optional complexity/comment policies |
| `preservation` | Optional compatibility baseline with `baselines`, `artifacts`, `conventions`, `status_dimensions`, and `approval_required_for` |

Each task needs at least one requirement and criterion. Criterion references must belong to its requirements. Methods can be `static_flow`, `behavioral_test`, `device_observation`, `manual_review` (an independent review the plan asks for), or `document_check`; require only applicable methods. Use the bundled automatic logic gate for code-behavior claims. Document/manual tasks follow their own applicable completion policy; manual evidence does not manufacture automated alignment confidence.

Data the program keeps and cannot rebuild always needs an independent review. Keeping it intact is one `critical` requirement with its own task, named in `verification.stored_data`; the gate asks for the review of that task under every policy. As far as they can happen in this program, the criteria cover an interrupted write, two changes at once, a damaged or older file, migration, and deletion. Other requirements keep their own risk, also when their tasks change the storage, so one task waits for the review and the others do not. When a later task changes any of this, wherever the code is, the data task is open again until every such change has been reviewed. An existing model gets this requirement and task with its next storage change, without approval, also when it has a `standard` one; old tasks stay as they are. Never lower a risk to avoid a review.

Without `completion_policy`, a model carrying the older `calibration_required_for_auto_advance: true` keeps the calibrated gate for both risk levels; any other model uses `evidence`. Switching an existing project is a completion-policy change that needs explicit authorization.

Add objectives, API/data contracts, invariant scopes, ownership, risks, release gates, non-goals, task inputs/outputs, test commands, estimates, explicit deferrals, and supersessions as needed. An unmapped requirement is a planning gap unless explicitly deferred or a non-implementation obligation.

Preserve proposed versus accepted decisions. What the user says or passes on is accepted; only your own inferences are proposed. Where the words of the plan or the user allow two results, record your provisional reading as a `proposed` decision in the `decision_ids` of its task; the task then stays `verifying`, with the question as its detail, until the user answers, while dependent work goes on. An implementation detail they are silent on is yours to choose: name it in the report, record no decision, and keep no task open for it. A fallback is conditional, not a second primary stack. Do not silently promote an assumption because a template needs a value.

## Preservation model

Add `preservation` whenever an existing project, previous accepted project, or user-selected template constrains the output. Read [preservation.md](preservation.md) before populating it.

- `baselines`: nonempty objects with stable `id`, `source`, and inspected `revision`.
- `artifacts`: protected objects with stable `id`, repository-relative `path` or glob, `role`, and `disposition`: `preserve`, `enhance`, `supersede`, or `remove`.
- A `supersede` or `remove` artifact requires a nonempty `approval` reference. A superseded artifact also requires nonempty `replacement_ids`.
- `conventions`: nonempty, unique statements describing protected relationships or workflows that cannot be captured by paths alone.
- `status_dimensions`: include `execution` and `relevance` so completed-but-superseded work remains representable.
- `approval_required_for`: include `remove`, `semantic_change`, and `authority_change`.

The model may index an accepted human-readable specification instead of replacing it. Mark generated ownership in the manifest and keep only one independently writable authority for each fact.

## Outputs

Reuse an existing layout and preserve its accepted artifact relationships. New projects may use:
- `plan.md`: maintained intent, optional generated progress region.
- `project.yaml`: validated structured view with sources.
- `.project/state.json`: lifecycle, blockers, history.
- `.project/generated-manifest.json`: managed outputs/regions, versions, hashes.
- `.project/bundles/<task-id>.md`: exact task context.
- `.project/evidence/<task-id>/<run-id>/`: reports and original artifacts.
- `AGENTS.md`: the one canonical agent contract, with nested files for subtrees when needed.
- `.agent/context/`, `.agent/index.json`: optional durable background and the document/adapter map.
- `CLAUDE.md`, `GEMINI.md`: generated import adapters, only for hosts the project uses that need one. See [agent-contract.md](agent-contract.md).
- `docs/requirements/`, `docs/task/`, `docs/technical/`, `docs/implement/`: readable specifications, a visible task index, and implementation records.

When an accepted baseline uses a navigable documentation index, visible task/status table, one task specification per ID, technical notes, and one implementation record per completed task, retain that contract. If a new project has no templates, adapt the bundled task-index, task, and implementation templates. Generate detailed technical prose when the plan supplies concrete content or a task needs it. Avoid speculative placeholder documents. Never generate completed implementation logs or passing evidence for future code.

## Choose the task track

Pick the lightest track that fits. An accepted baseline's own requirements override this table.

| | Light | Full |
|---|---|---|
| Use when | The change is small, reversible, and local | Any trigger below applies |
| Specification | One task entry: objective, scope, criteria, checks | Detailed task file and bundle |
| Verification | Applicable checks run and pass | Completion gate when the task claims code behavior |
| Record | One line in the execution record: result, evidence, gaps | Implementation record |

Use the full track when work touches a critical requirement, an interface or schema, stored data or a migration, a trust boundary, a global invariant, or a release gate, or when impact is uncertain. Move a light task to the full track as soon as a trigger appears. The light track reduces documents, never checks: criteria, evidence, and honest reporting of gaps still apply.

## Task execution

A full-track task specification or bundle contains ID; current model/source snapshot; objective; exclusions; requirement and acceptance IDs; dependencies and state; decisions; exact inputs, outputs, files, or symbols; global invariants; relevant contracts; output scope; verification commands or pending analyzer needs; required evidence; stop conditions.

A ready task has sufficient inputs, dependencies whose checks and build pass, required decisions that are accepted or provisional, and observable criteria. Execution can be `todo -> ready -> in_progress -> verifying -> done`, with `blocked` and `needs_revalidation` retaining reasons and history. Track relevance separately as `current`, `superseded`, or `retired`; `done` and `superseded` can both be true for the same historical task.

Project execution into exactly three visible markers: `[]` for `todo` and `ready`; `[!]` for `in_progress`, `verifying`, `blocked`, and `needs_revalidation`; `[x]` for `done`. The marker is a generated view, not another writable state. Require an attention detail for `[!]` and current evidence for `[x]`. Keep relevance in its own column so supersession never erases whether work was completed. See [task-status.md](task-status.md).

Keep readiness in execution records. The bundled gate evaluates task evidence and decision prerequisites; it does not load dependency completion state. Before starting a dependent task, check that its predecessors' checks and build pass and that nothing a review rejected is left unrepaired; a missing review or an open question elsewhere does not hold it back.

## Updating

1. Diff intent against the prior accepted model; diff code/dependencies against prior evidence.
2. Classify intent, implementation, state, generated-content, and compatibility changes. Preserve IDs, historical records, accepted artifact contracts, and linked replacements.
3. Compute impact across requirements, components, interface consumers, call/data dependencies, tasks, and tests. Use conservative invalidation for unresolved dependencies.
4. Reconcile model/output diffs. Preserve human edits, manual annotations, code, decisions, and execution history.
5. Refresh existing bundles and mark affected evidence stale. Reuse evidence only when all relevant inputs and policy remain unchanged.
6. Perform requested work and applicable verification, then render progress from observed state.

Keep plan revisions in version control where a project repository exists. Render from a validated model with pinned templates rather than repeating LLM extraction on each render. Stable outputs should not vary with timestamps/random IDs.

## Completion policy

Maintain one definition of done. Require each task's own criteria, applicable checks, current evidence, and disposition of deviations. Full notes apply to critical or contract-changing work; routine work needs a concise record with evidence and gaps. Distinguish implemented, verified, integrated, and released when relevant.

Scaffold build/smoke checks may pass while product requirements remain pending. Do not deadlock initialization on verification of future application behavior.
