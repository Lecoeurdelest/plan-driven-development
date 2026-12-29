# Agent contract

Canonical instructions for every agent working in this repository. Edit this file. Never
edit a generated region in a tool-specific file such as `CLAUDE.md`.

## Authority order

1. `<plan file>` — goals, scope, intended behaviour, invariants, decisions.
2. `<model file>` — validated structured requirements and tasks.
3. `.project/state.json` — execution state, blockers, history.
4. Inspected code and observed runs — implemented behaviour.
5. `.project/evidence/` — outcomes tied to exact input revisions.

Indexes, summaries, and adapters are generated views. Do not edit a generated view to
change a fact.

## Commands

| Purpose | Command |
|---|---|
| Install | `<command>` |
| Build | `<command>` |
| Test | `<command>` |
| Lint / typecheck | `<command>` |
| Validate the model | `<command>` |

Do not invent a command. If a check does not exist yet, leave it pending and say so.

## Working rules

- Take one task at a time from `docs/task/`. Work only inside its declared scope.
- For full-track tasks, read `.project/bundles/<task-id>.md` before touching code. Light-track tasks need only their task entry.
- Keep comments minimal: only complex or non-obvious logic — the reason, invariant, or constraint.
- Preserve existing IDs. Link supersessions; never renumber or delete history.
- Never change a requirement, test, or threshold to make an implementation pass.
- What the user says or passes on is an accepted decision: write it into the plan with date and source. An implementation detail the plan is silent on is yours to choose: name it in your report, not as a decision.
- An open question never stops a milestone. Build what is clear; where the words allow two results, build the one easiest to correct, mark it provisional, test it, ask, and keep its task `verifying` until the answer. Leave a rule out only when the user put it on hold or when every reading could lose data or move money.
- Before the next milestone, a session that wrote none of the previous one reviews it, if nobody has, and records the result; a review of your own work is never independent. A missing review never holds back the next task, but a task with a critical requirement, or one the plan wants reviewed, is not done without it.

## Completion

A task is done only with its own acceptance criteria met, applicable checks run, original
runner output preserved, and a completion record written: one line for the light track, a
full implementation record otherwise. Update the execution record
first; the visible `[]` / `[!]` / `[x]` marker is regenerated from it.

## Global invariants

- `<invariant ID>` — `<statement and how work must preserve it>`

## Do not

- `<forbidden path, effect, or dependency>`
