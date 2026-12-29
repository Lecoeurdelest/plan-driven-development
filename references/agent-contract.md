# Cross-platform agent contract

Keep one authored instruction file: `AGENTS.md` at the repository root. Most hosts load it directly. Generate a tool-specific file only for a host that needs one, and never maintain two writable copies of the same instruction.

## Layout

| Path | Role | Authority |
|---|---|---|
| `AGENTS.md` | The single instruction set: commands, conventions, authority order, task workflow, completion gates | Authored |
| `<package>/AGENTS.md` | Instructions for one subtree; the closest file takes precedence | Authored, optional |
| `.agent/context/*.md` | Durable background: architecture map, contracts, domain glossary | Authored or generated from the model, optional |
| `.agent/index.json` | Machine-readable map of the documents and adapters; needed only when adapters or audits are used | Generated |

Execution state stays in `.project/`. Human-readable specifications stay in `docs/`. An agent contract never becomes a second place to record task status.

Keep `AGENTS.md` under about 200 lines. Codex stops adding instruction files at 32 KiB combined by default. Name each context file in `AGENTS.md` together with when to read it; hosts do not discover `.agent/context/` themselves.

## Host matrix

Checked against vendor documentation on 2026-12-29. Recheck a row before relying on it.

| Host | Instructions it reads | What to generate |
|---|---|---|
| Codex | `AGENTS.md` from the project root down to the working directory | Nothing |
| Claude Code | `CLAUDE.md`; reads `AGENTS.md` natively from v2.1.277, by default only when no project `CLAUDE.md` exists | `CLAUDE.md` containing `@AGENTS.md` when older versions are in use or Claude-specific instructions exist |
| GitHub Copilot | `AGENTS.md` anywhere in the repository; `.github/copilot-instructions.md` | Nothing by default |
| Cursor | `AGENTS.md` at the root and in subdirectories; `.cursor/rules/*.mdc` | Nothing by default |
| Antigravity | `AGENTS.md` or `GEMINI.md` at the workspace root; `.agents/rules/*.md` | Nothing |
| Gemini CLI | `GEMINI.md`, configurable through `context.fileName` | Set `context.fileName` to include `AGENTS.md`; otherwise `GEMINI.md` containing `@AGENTS.md` |

Antigravity CLI replaced Gemini CLI for unpaid-tier and Google One users on 2026-06-18. Treat Gemini CLI as a secondary host.

Sources: [AGENTS.md](https://agents.md/), [Codex](https://learn.chatgpt.com/docs/agent-configuration/agents-md), [Claude Code](https://code.claude.com/docs/en/memory), [Copilot](https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions), [Antigravity](https://antigravity.google/docs/rules), [Gemini CLI](https://geminicli.com/docs/cli/gemini-md/). Cursor's documentation URLs currently redirect to [docs.grok.com](https://docs.grok.com/build/agents-window/rules), which supplied that row.

## Scoped rules

Prefer a nested `AGENTS.md` when a rule applies to one directory. Use a host-specific rule file only when the scope is a glob that directories cannot express:

| Host | Location | Scope field |
|---|---|---|
| Claude Code | `.claude/rules/*.md` | `paths` |
| Cursor | `.cursor/rules/*.mdc` | `globs`, `alwaysApply`, `description` |
| GitHub Copilot | `.github/instructions/*.instructions.md` | `applyTo` |
| Antigravity | `.agents/rules/*.md` | `trigger` |

A scoped rule adds detail for its host. A rule every agent must follow belongs in `AGENTS.md`.

## Adapter form

An adapter for a host with imports is one import line inside a managed region:

```
<!-- pdd:generated:begin id=claude source=AGENTS.md -->
@AGENTS.md
<!-- pdd:generated:end id=claude -->
```

Write the import as plain text. Claude Code skips imports inside backticks and fenced code, and a Markdown link leaves loading to the agent. Host-specific instructions may follow outside the region; regeneration preserves them.

A symlink to `AGENTS.md` works where every checkout is on a POSIX filesystem. Default to real files: Windows checkouts and archive exports do not reliably preserve symlinks.

## Generate and audit

Declare adapters in `.agent/index.json`, then run:

```bash
python3 <skill-dir>/scripts/check_project.py sync-agent-contract --root .
python3 <skill-dir>/scripts/check_project.py audit-agent-contract --root .
```

`sync-agent-contract` writes the managed regions and records a `region_hash` for each. It writes nothing if any adapter is unsafe to update: an existing file without the managed region, or a region that no longer matches its recorded hash. Move edits into `AGENTS.md`, then use `--force` to replace a changed region. `--force` never overwrites a file without a managed region.

`audit-agent-contract` reports a hand-edited region, a missing import, a missing adapter, or a second canonical file. It cannot judge whether instructions are correct, notice conflicting text outside the managed region, or confirm that a host still behaves as the matrix says.

## Preservation

An existing instruction file is an accepted baseline artifact. Inventory it and classify it under [preservation.md](preservation.md). Turning an authored `CLAUDE.md` into an adapter is a `supersede` and needs explicit approval, because it moves where a human edits. When approved, move its content into `AGENTS.md`, keep host-specific content outside the managed region, and record the replacement. Never discard instructions because a template had no slot for them.

## Migrate from `.agent/AGENTS.md`

Earlier versions of this skill made `.agent/AGENTS.md` canonical and generated a pointer at the root. The audit still accepts that layout with a warning. The move changes authority, so obtain approval first, then:

1. Move any human-written text in the root `AGENTS.md` into `.agent/AGENTS.md`.
2. Replace the root `AGENTS.md` with `.agent/AGENTS.md`, fix relative links, and delete the old file.
3. In `.agent/index.json`, set `canonical` to `AGENTS.md`, remove the adapter whose path is `AGENTS.md`, and remove `source_hash` from the others.
4. Move `.agent/rules/*.md` into `AGENTS.md`, a nested `AGENTS.md`, or a host-scoped rule, and update `rules`.
5. Remove pointer files for hosts that read `AGENTS.md` directly.
6. Run `sync-agent-contract --force`, then `audit-agent-contract`.
