# Plan-Driven Development

An [Agent Skill](https://agentskills.io/specification) that turns a maintained plan into bounded, traceable work and keeps requirements, tasks, code, and verification evidence aligned.

Use it to scaffold a project from a plan, reconcile a changed plan with existing code, implement a planned task, or check whether a task is really done. It is not meant for small edits unrelated to a plan.

## Install

The folder name must stay `plan-driven-development`. Run one of these from your project root.

Codex, GitHub Copilot, Cursor, Antigravity, and Gemini CLI:

```bash
git clone https://github.com/Lecoeurdelest/plan-driven-development .agents/skills/plan-driven-development
```

Claude Code:

```bash
git clone https://github.com/Lecoeurdelest/plan-driven-development .claude/skills/plan-driven-development
```

The bundled scripts need Python 3. YAML models also need PyYAML; JSON models do not.

## Use

Ask your agent, for example:

- "Initialize this project from plan.md."
- "The plan changed. Update the affected tasks."
- "Implement T-007 and verify it."

Small, reversible tasks use a light track: a task entry, the relevant checks, and a one-line record. Interfaces, data, trust boundaries, and critical requirements use the full track.

## How completion is decided

By default a behavior-changing task passes the gate only when its checks (including executed behavior) and its build pass against the current source. Critical requirements, and plans that ask for it, also need a review by someone other than the author; elsewhere a missing review is recorded, not waited for. Protecting stored data that the program cannot rebuild is always critical: one requirement with its own task, so only that task waits. Projects with a validated calibration can require calibrated confidence instead. The helper checks report metadata; it does not run tests or prove correctness.

## Contents

| Path | Purpose |
|---|---|
| [`SKILL.md`](SKILL.md) | Instructions the agent loads |
| [`references/`](references/) | Project model, verification, task status, preservation, agent contract |
| [`assets/`](assets/) | Templates and worked examples |
| [`scripts/check_project.py`](scripts/check_project.py) | Validation, audits, adapter sync, completion gate |
| [`agents/README.md`](agents/README.md) | How the per-host manifests are generated |

## Upgrading to 0.2

- `AGENTS.md` at the root replaces `.agent/AGENTS.md` as the canonical instruction file. The old layout still passes the audit with a warning; see the [migration steps](references/agent-contract.md#migrate-from-agentagentsmd).
- New projects use the evidence-based gate. Models with `calibration_required_for_auto_advance: true` keep the calibrated gate.
- The evidence-based gate requires an independent review only for critical requirements and for criteria that list `manual_review`. Elsewhere, record the review as `not_run` with a `reason`. The calibrated gate now also checks the review for criteria that list `manual_review`.
- A project that keeps data it cannot rebuild gets a critical requirement for keeping it intact, with its own task, the next time its storage changes. Name the requirement in `verification.stored_data`, or write `none` if the program keeps no such data; `validate` warns while the field is missing. The gate asks for a review of that task under every policy.

## Develop

```bash
python3 scripts/render_adapters.py --check
```

Edit `.agent/manifest.yaml`, never a generated manifest.

## License

Licensed under the [Apache License 2.0](LICENSE).
