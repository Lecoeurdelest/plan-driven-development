---
name: plan-driven-development
description: Initialize software projects from detailed plans and continuously align requirements, architecture, tasks, code, and verification evidence while preserving accepted project conventions. Use for plan-based scaffolding, migrations, plan updates, task context bundles, or requirement-to-code verification using NLP and AST-derived flow analysis. Preserve minimal comments and evidence-based completion gates; do not apply the full workflow to unrelated small edits.
license: Apache-2.0
---

# Plan-Driven Development

Turn the user's maintained plan into bounded, traceable work. Keep intent, implementation facts, and verification results distinct. Adapt existing repository conventions.

## Select the workflow

- **Initialize:** extract a structured model, resolve prerequisites, and generate the requested skeleton and task documents from the supplied plan.
- **Update:** reconcile explicit plan changes and current implementation with prior versions; preserve history and refresh affected artifacts.
- **Implement:** compile a self-contained task bundle, perform the work, verify affected criteria, and record the outcome.
- **Verify:** map requirements to symbols and behavior, inspect evidence, and determine whether the scoped task can advance.

Read [references/project-model.md](references/project-model.md) for the model, artifacts, and lifecycle. Read [references/verification.md](references/verification.md) for logic analysis, comments, complexity, scoring, and evidence. Read [references/task-status.md](references/task-status.md) before creating or updating a visible task index. Read [references/agent-contract.md](references/agent-contract.md) before writing any agent instruction file, so one root `AGENTS.md` serves every host. Use [assets/project.example.json](assets/project.example.json) as a small worked model and [assets/evidence.example.json](assets/evidence.example.json) as a pending report. When the accepted baseline has no equivalent templates, adapt [assets/task-index.template.md](assets/task-index.template.md), [assets/task.template.md](assets/task.template.md), and [assets/implementation.template.md](assets/implementation.template.md); never replace richer baseline templates with these generic ones. Use [assets/agent/AGENTS.template.md](assets/agent/AGENTS.template.md), [assets/agent/adapter.template.md](assets/agent/adapter.template.md), and [assets/agent/index.example.json](assets/agent/index.example.json) for the agent contract under the same rule. Do not copy example-specific product choices into unrelated projects.

When the user identifies an existing repository, previous project, template, or workflow as accepted, read [references/preservation.md](references/preservation.md) before initializing or restructuring anything. Treat that source as a compatibility baseline, not merely inspiration.

## Size the process to the work

Use the light track for small, reversible, local changes: one task entry, the applicable checks, and a one-line record. Skip bundles, manifests, and implementation records, but still write the user's decisions into the plan. Use the full track when work touches a critical requirement, interface, schema, stored data, trust boundary, invariant, or release gate, or when impact is uncertain. An accepted baseline's own requirements take precedence. See the track table in `references/project-model.md`.

## Preserve accepted approaches

- Inventory the baseline's document roles, paths, IDs, authority order, status views, task-to-implementation-to-evidence links, agent workflows, and supersession behavior before proposing a replacement.
- Preserve accepted structures and semantics by default. Improvements are additive unless the user explicitly approves removal, semantic replacement, or an authority change.
- Classify each affected baseline element as `preserve`, `enhance`, `supersede`, or `remove`. Record approval and replacements for `supersede` or `remove`; never infer approval from a request to improve the system.
- Preserve historical implementation records and evidence. A task may be execution-complete and later superseded; track execution state separately from current relevance.
- Retain human-readable requirement, technical, task, status, and implementation layers when the baseline uses them. A machine-readable model and generated bundles supplement those layers instead of collapsing them into summaries.
- Detect and repair drift inside the preserved structure, such as stale counts, broken links, contradictory statuses, or obsolete indexes. Drift is not permission to discard the structure.

## Preserve working preferences

- Use English for engineering artifacts; derive product languages and stack choices from the plan.
- Preserve existing requirement, invariant, decision, and task IDs; link supersessions rather than renumbering or deleting history.
- Keep comments minimal. Explain only complex or non-obvious logic remaining after refactoring: the reason, invariant, or constraint.
- Bound tasks with explicit acceptance criteria, dependencies, inputs, outputs, exclusions, and evidence. Use five estimated hours as a provisional splitting guideline when no project rule exists; document exceptions rather than inventing estimates.
- Give interface/schema changes explicit tasks and compatibility or migration plans. Avoid treating every file as frozen.
- Keep relevant global invariants and project fallback gates visible in task context.

## Assign one authority per fact

| Fact | Authority |
|---|---|
| Goals, scope, intended behavior, invariants, decisions | Maintained plan and accepted amendments |
| Structured requirement/task definitions | Validated model compiled from that intent |
| Task state, blockers, completion history | Execution records |
| Implemented behavior | Inspected code and observed execution |
| Outcomes and calibrated confidence | Evidence tied to exact input revisions |
| Maps, indexes, summaries, agent adapters | Generated views of the authorities above |

For a new project, default to `project.yaml`; JSON is also supported. For an accepted baseline, declare whether the model is authored or generated and preserve the baseline's established authority. Do not maintain two independently writable specifications. Keep execution state separately under `.project/`, while rendering the baseline's existing human-readable status view when it has one. A generated progress region in the plan may reflect state without rewriting intent.

## Initialize and maintain

1. Read the supplied plan; every agent instruction file already present, whichever host wrote it (`AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, `.agent/`, `.agents/`, `.claude/rules/`, `.cursor/rules/`, `.github/copilot-instructions.md`, `.github/instructions/`); existing task/architecture conventions; accepted reference projects; and relevant working-tree changes. Do not assume mentioned external files are accessible. If a required baseline is inaccessible, stop before designing a replacement and request the source.
2. Extract requirements, components, contracts, decisions, risks, gates, tasks, and criteria with source file/section references. Mark inferred and unresolved information. Translate prose into explicit logic obligations independently of current code. When the program keeps data it cannot rebuild, keeping that data intact is always one `critical` requirement with its own task, the data task: name the requirement in `verification.stored_data`, or write `none` when there is no such data.
3. Create or refresh the preservation baseline and classify proposed structural changes. Validate IDs, references, dependency cycles, acceptance coverage, scope, required artifacts, and protected conventions. What the user says or passes on is an accepted decision: record it in the plan with its date and source. Only your own inferences are proposed. Use authorized defaults and ordinary implementation judgment for details the plan leaves open, and name them in the report, not as decisions. An open question (words that allow two results) never stops a milestone: build everything that does not depend on the answer; for the rest, build the reading that is easiest to correct, usually the stricter one, mark it provisional in the plan, cover it with a test, ask, and keep its task `verifying` until the answer. Leave a rule out only when no reading is safe, for example when data would be lost or money would move. Work the user put on hold stays unbuilt. An unapproved compatibility break blocks only the work that depends on it.
4. Generate or update appropriate artifacts without reducing accepted detail: one canonical root `AGENTS.md`, plus a generated import adapter only for a host in use that needs one; architecture/API contracts; requirements; detailed task specifications; three-marker status/dependency indexes; technical notes; implementation-record templates; bundles; evidence locations; selected stack scaffold and real CI configuration when requested. Verify commands exist; keep unimplemented checks pending.
5. Record generated-file ownership, managed regions, template versions, and input/output hashes. Reconcile edited generated regions; preserve human sections, source code, state, and historical evidence.
6. On plan, code, dependency, analyzer, or policy changes, calculate affected dependencies and consumers. Mark dependent evidence stale and tasks needing revalidation. If impact is uncertain, invalidate conservatively. Any change to how stored data is written, migrated, or deleted, even by one small command, or to what happens with a damaged or older file, opens the data task again. A model without a data task gets the requirement and the task with this change; that needs no approval.
7. Regenerate indexes and progress summaries from records. Never silently change requirements, tests, or thresholds to make implementation pass.

Build full-track task specifications and bundles with objectives, exclusions, requirement/criterion IDs, dependencies and state, exact inputs and outputs, files or symbols, global invariants, relevant contracts, authorized decisions, verification commands, evidence outputs, stop conditions, and the current snapshot. Preserve the baseline's one-task-per-file and completion-record conventions when present. Avoid requiring agents to rediscover the document graph.

Render each task in the visible index with exactly one generated marker: `[]` for `todo` or `ready`, `[!]` for `in_progress`, `verifying`, `blocked`, or `needs_revalidation`, and `[x]` for `done`. Require detail for `[!]` and current evidence for `[x]`. Keep relevance separate, so a completed task later marked `superseded` remains `[x]`. Never hand-edit a marker independently of its execution record.

## Verify before advancement

Follow `references/verification.md`: use NLP for contracts and mappings, AST-derived control/data flow for behavior, and independently defined behavioral evidence. Similarity or a model's self-rating is insufficient.

Use `pass`, `fail`, or `inconclusive`. Confirmed violations fail. Missing, stale, or unsupported required evidence is inconclusive. Only pass permits automatic completion. A dependent task may start as soon as its predecessors' checks and build pass and nothing a review rejected is left unrepaired; a missing review does not hold it back. Diagnosis, repair, and unrelated work may continue.

By default the gate requires passing checks that include executed behavior and a passing build, tied to the current source and specification hashes. Critical requirements, and plans that ask for it, also need a review by someone other than the author. A subagent or a new session that did not write the change is such a reviewer. Start a subagent for a required review as soon as the checks pass, if the host offers one. When a new session starts on the next milestone, its first job is to review the previous one, if nobody has, and record the result. When no review is required and nobody has given one, record it as `not_run` with the reason, complete the task with the detail `not reviewed`, and go on. Do not record a self-review as independent. Calibrated confidence is an optional stricter basis, normally for critical requirements; an existing project that declares it keeps it until a policy change is authorized.

The data task is critical, so it always waits for a review, and no other task waits because of it. Without a task list, note the missing review in the plan. A session that finds the data task waiting for a review of changes it did not write is the reviewer, and starts with that. Reading is not enough: run the program on a copy or on test data, never on the real data, and try to lose or damage it in each of these ways that can happen there: two changes at once, an interrupted write, a damaged file, an older file. Data lost this way fails the review, also when no criterion names it. Record each of these runs, and repair what you found before you build on it.

Never invent calibrated confidence. Leave unavailable scores `null`. Calibration must apply to the actual language, requirement kind, evaluator versions, and scope. Keep manual decisions distinct from automated confidence. Record an explicitly authorized completion-policy change as a policy change, not as measured success.

Use concise completion records for routine work and full implementation notes for critical invariants, contracts, trust boundaries, or release gates. Include deviations and gaps. Preserve machine-generated results from actual runs, including failures.

Apply the completion gate to full-track tasks making code-behavior claims. For documentation, configuration, and scaffold work, use the applicable structural, build, or manual criteria without claiming domain-logic verification.

## Bundled helper

```bash
python3 <skill-dir>/scripts/check_project.py validate project.yaml
python3 <skill-dir>/scripts/check_project.py audit-preservation project.yaml --root .
python3 <skill-dir>/scripts/check_project.py audit-task-status docs/task/README.md
python3 <skill-dir>/scripts/check_project.py sync-agent-contract --root .
python3 <skill-dir>/scripts/check_project.py audit-agent-contract --root .
python3 <skill-dir>/scripts/check_project.py gate project.yaml .project/evidence/T-007.json --task T-007 --source-hash <current-source-snapshot-sha256>
```

The helper validates structure and report metadata. `audit-preservation` checks that declared `preserve` and `enhance` artifact paths still exist after generation; it cannot judge semantic equivalence or user approval. `audit-task-status` checks the visible marker, detailed execution state, relevance, attention detail, completion evidence, and duplicate IDs. `sync-agent-contract` writes the adapters declared in `.agent/index.json` and refuses to overwrite unmanaged or hand-edited content. `audit-agent-contract` checks the canonical file and that every declared adapter exists, imports it, and has an unedited managed region; it cannot judge whether the instructions are correct or whether a host still reads the file the matrix claims. The `gate` command is for automatic logic-verification decisions, not ordinary manual/document completion. It does not interpret prose, analyze ASTs, run tests, establish calibration, or authenticate artifacts and reviewers. Inspect real runner outputs before trusting reports. The current source hash must come from the runner's complete input manifest, including uncommitted files and transitive dependencies; a commit ID alone is insufficient for a dirty tree.

Exit codes: `0` valid/pass, `1` invalid/fail, `2` inconclusive/unusable input. YAML needs PyYAML; JSON uses the standard library. Report unavailable analyzers instead of claiming success.

## Host packaging

This skill's own per-host manifests are generated from `.agent/manifest.yaml`; see
`agents/README.md` in this repository. Do not hand-edit `agents/openai.yaml`,
`.claude-plugin/plugin.json`, or `gemini-extension.json`. Apply the same rule to a
project this skill generates: one neutral source, one generated file per host, and a
`--check` mode in CI so a stale manifest fails the build rather than drifting quietly.

## Scope and delivery

Maintain alignment during requested work and task/plan updates. The skill does not create a background service or scheduled task. Configure ongoing automation only when requested. Skill installation does not authorize deployments, publication, purchases, or messages to others.

Report what changed, what was actually checked, what nobody has reviewed (where a review is required, say that a new session can give it), which readings are provisional, which tasks can advance, and specific remaining blockers. Do not claim universal program correctness.
