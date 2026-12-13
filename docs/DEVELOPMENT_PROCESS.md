______________________________________________________________________

## title: "Development Process" tags: ["process", "workflow", "release"] scope: agent

# Development Process

<!-- encoding: utf-8 -->

Covers: planning, session lifecycle, code review, release management, dependency management, and discipline policies. Does not cover: version control workflow — see `docs/GIT_FLOW.md`, testing strategy — see `docs/TESTING.md`, architecture — see `docs/ARCHITECTURE.md`.

Flask-based website for the SPbSU System Programming Department. See `AGENTS.md` for pre-flight and setup quirks, `docs/GIT_FLOW.md` for version control, and `docs/AI_AGENTS.md` for AI tooling.

All doc management rules (creation, formatting, encoding, integrity checks) are in `docs/DOCS.md`.

## Process Identity

Foundational principles that shape every decision. See `docs/DEVELOPMENT_PROCESS.md` for the full doctrine.

### Pattern recurrence escalation

When a gap appears in consecutive retrospectives, the fix must escalate:

| Recurrence | Minimum escalation | Example |
|---|---|---|
| 1st | Layer 3 — documentation | Add rule to canonical doc |
| 2nd | Layer 2 — CI check | Add CI step that catches the gap |
| 3rd+ | Layer 1 — tool config | Pre-commit hook, linter rule, structural guard |

A fix at the same layer as the previous recurrence is not escalation — the layer must increase.

This project blends agile practices suited for single-agent development:

| From | We use | We deliberately reject |
|---|---|---|
| **XP** | TDD (test-first from specs), CI, coding standards (ruff), collective ownership, zero bugs | Pair Programming (replaced with batched staging review), fixed cadence |
| **Kanban** | Continuous flow, pull-based work selection (priority ladder), WIP-limited (one task) | Cycle time tracking, explicit board |
| **Shape Up** | Shaping phase (planning + doc-first), appetite sizing (S/M/L estimates) | 6-week cycles, betting table |

## Project Doctrine

Four layers guide every decision. A lower layer never violates a higher one.

### Layer 1 — Supreme Directives (inviolable)

| # | Directive | Meaning |
|---|-----------|---------|
| I | Never hurt the user | Students, staff, faculty. No technical choice degrades their experience, loses their data, or breaks their workflow. |
| II | Never hurt the product | Codebase, docs, infra, tests are long-term assets. Architectural debt, test gaps, missing docs erode them. |

### Layer 2 — Strategic Priorities (ordered, drive product success)

| Priority | Meaning |
|----------|---------|
| 1. Business workflows are the product | The user-facing feature journeys (propose a theme → review → accept → status → re-edit) ARE the site's value, not the code. Every role's journey must keep working end-to-end. The map of journeys lives in `docs/BUSINESS_FEATURES.md`; any route/UI change must keep that map and its parity tests truthful |
| 2. Security & compliance | First-class values, never traded for convenience or speed. Posture, decisions, and backlog: `docs/PRIVACY_COMPLIANCE.md`, `docs/SPBU_REGULATIONS.md` |
| 3. Good UX is a feature | Usability and accessibility are part of "working": a flow the user cannot reach or finish is a bug (#274: theme editing was unreachable behind a dead, non-clickable review table) |
| 4. Zero bugs | Any behavior deviating from documented specs blocks feature work |
| 5. Maintainability & code quality | The codebase is a long-term asset (Layer 1.II): readable, simple, typed, tested — never a throwaway |
| 6. Docs consistency | Docs are code. Registries (`API_REFERENCE.md`, `DOCS.md`, `BUSINESS_FEATURES.md`) must match executable sources; route-parity tests keep the maps honest |
| 7. Robust | CI gates, staging flow, pre-commit, test coverage — safety over convenience |
| 8. Clean history | Linear git, squash-merges, conventional commits, no stale branches |
| 9. Low effort | Automate, simple solutions, fast feedback — remove friction from all aims |

### Layer 3 — Operational Heuristics (cross-cutting, all apply simultaneously)

Like special ops: each has its mission, they coordinate, no single one dominates.

- **Document first** — intelligence before action. Write the decision, spec, or design before implementing.
- **Automate toil** — logistics. Anything done twice gets scripted. Manual steps are a risk vector.
- **Fail fast** — reconnaissance. Validate the riskiest assumption first. Break it on purpose in isolation before integrating.
- **Prefer simple** — KISS. The simplest correct solution wins. Over-engineering is the #1 repeated gap.
- **Save attempts, not screen space** — Re-running is the most expensive operation in the feedback loop. Optimize every command to produce complete diagnostics on the first attempt. Prefer full logs over clean output, batch-fix siblings before re-running, baseline before investigating new errors.

### Layer 4 — Practices (concrete, changeable)

Everything in `docs/GIT_FLOW.md`, `docs/TESTING.md`, `docs/TOOLING.md`, `.pre-commit-config.yaml`, CI workflows. Each practice traces upward to one or more Heuristics or Priorities.

Design decisions about deliberate deviations are recorded in `docs/DESIGN_DECISIONS.md`.

Covers: planning, testing, linting, code review, release, dependencies, session lifecycle, workflow discipline. Does not cover: CLI commands, architecture design, AI tooling, version control — see `docs/GIT_FLOW.md`.

## Quick Reference

```bash
uv sync                                       # install dependencies (dev + main)
uv run python src/flask_se.py                 # run dev server (http://127.0.0.1:5000)
uv run python src/flask_se.py init            # initialize database
uv run python src/wsgi.py                     # run via WSGI
uv run pytest                                 # run tests (full suite ~600s with -n auto)
uv run ruff check src/                        # lint
uv run ruff format src/                       # format
uv run python src/flask_se.py build               # build static site (Frozen-Flask)
```

## Doc-to-Code Sync

When docs describe code that does not yet exist:

1. Add a `# TODO` comment in the doc
1. Implement in a `feat:` or `fix:` commit
1. Run tests before merging

## Planning Phase

Before any implementation: enter **planning phase** (read-only analysis). Always:

1. Check CI status — if `upstream/current` CI is red, stop and fix first
1. Apply the priority ladder: CI failures -> PRs -> backlog -> icebox
1. Present findings and top candidate tasks to the user, each with effort estimate (S/M/L) and brief rationale
1. User reviews, adjusts, approves
1. Load relevant skill from `docs/AI_AGENTS.md` §Skills if available (e.g., `test-writer` for test tasks)
1. Discuss approach, confirm scope, get approval
1. Only then branch and implement

**Effort sizing:**

- **S**: Single-file change, no new deps, ~1h
- **M**: Multi-file, 2-3 modules, ~half day
- **L**: Multi-module, new patterns/deps, ~1d+

Planning phase is non-negotiable. Never jump to implementation without prior discussion.

## Workflow Discipline

### Architecture first

Write design decisions in `docs/DESIGN_DECISIONS.md` before implementation.

### Doc first

Update docs that describe code that does not exist yet, commit, then implement.

### Check existing first

Before proposing any new tool, script, workflow, or process change — follow this required sequence:

1. **State the problem** in one sentence
1. **List existing tools** that might already solve it (and why they don't fit)
1. **Only then propose** new solutions

Over-engineering (solving completeness over practicality) is the #1 repeated gap — flagged in 4 consecutive retros.

This applies to all problem-solving modes (planning, troubleshooting, ad-hoc suggestions), not just formal planning. Examples:

- **CI fails on lockfile drift** → check whether the tool itself validates (`uv lock --check`, `pip install --dry-run`) before proposing a new script or workflow
- **Need to format code** → check what formatters are already configured (ruff, mdformat, dprint) before adding a new one
- **Need a test pattern** → check `docs/AI_AGENTS.md` §Skills and existing test files before creating a new fixture template

If the existing tool covers the need, use it. If not, prefer the simplest addition that closes the gap.

### Mid-sprint violation

If architecture-first or doc-first step was skipped, create a `TODO.md` Backlog entry. Fixing it (document decision, rearrange code if needed) is a **must-have** before the next feature.

### TDD

Write tests from docs → implement → format → test → commit.

### Enforcement self-check

Before the merge gate, audit each decision from this session:

- Can it be automated? → tool config (layer 1)
- Can it be CI-checked? → add a workflow step (layer 2)
- Is documentation the only option? → document (layer 3)
- Is its git tracking status correct? → every new file must be either `.gitignored` (local-only) or tracked (shared). Verify intent before commit.
- If a rule is documented WITHOUT checking layers 1-2 first, the session is incomplete. Add the automated check before proceeding to the gate.

### Pre-merge refresh

Before proposing merge to current:

1. Run `uv lock --check` (lock in sync with `pyproject.toml`). See `[[GIT_FLOW.md#GitHub-Integration]]`.
1. Scan `docs/CODE_ISSUES.md` for stale [OPEN] entries — any bug whose fix was already committed but status not updated to [FIXED]. Update before merging.

### Upstream re-sync (active session)

Triggered when the user asks to refresh/sync from upstream **or** the agent
self-initiates a `fetch`/`pull`/branch switch mid-session — **not** session
init or warmup. Fetching alone is not enough: upstream changes carry
prescriptive and descriptive knowledge that must reach the running session
before work continues.

1. Sync as usual (two-remote fetch — `AGENTS.md` §Pre-flight; `[[GIT_FLOW.md#Fork-workflow]]`).
1. Map the incoming changes: `git log <last-known-oid>..origin/<branch> --oneline` and `git diff --stat <last-known-oid>..origin/<branch>` (merges from other contributors, dep bumps, CI/workflow edits).
1. Re-scan the changed files, reading **deltas, not just names**: prescriptive (`AGENTS.md`, `CLAUDE.md`, `.pre-commit-config.yaml`, `.github/workflows/*` CI scripts, `pyproject.toml`), descriptive docs (`docs/*.md`, canonical and in-scope), and tests.
1. **Apply** new/updated rules to the running session before continuing — updated quality gates, hook behavior, commands, and conventions take effect immediately.
1. Re-analyze code/test deltas to understand external changes (features/refactors beyond this build host).
1. Report a **Rescan summary** to the user: changed files, rules now in effect, and their impact on the current task.

### Pre-merge validation

Before merging after bulk doc edits, run the `mdformat` command that CI will use — not just `--check`. This catches missing files and path errors early. See `[[DOCS.md#mdformat]]` for the command.

### Pre-push discipline

Three tiers of quality, from local convenience to production gate:

#### Pre-commit (fast, ~1s, changed files only)

Auto-fix formatting on touched files. Runs on every `git commit`.
Not a quality gate — local commits can be imperfect. Using `git commit --no-verify` is acceptable.

#### Pre-push (strict, all files, fail-fast)

Checks (in order): requirements format → actionlint → `uv lock --check` → format + lint (mdformat, ruff format `--check`, ruff check on `src/ tests/`, pylint similarities, vulture, asset-pipeline guard — via `scripts/pre_push_checks.py`) → basedpyright. Runs on every `git push`.

Failure at any step aborts. Format failure skips later checks.
This is the local quality gate that prevents unformatted or type-unsafe code from reaching `current`. The hook is cross-platform — it runs identically on Linux and PowerShell/Windows.

The pre-push gate exists because the agent has a documented pattern of skipping fast local checks to save seconds, costing minutes in CI round-trips. The fail-fast chain ensures that a format failure wastes at most ~3s instead of triggering a full check cycle.

An agent may propose `git push --no-verify` only when:

1. The user gives a direct, unbiased instruction (states a goal, not a method)
1. The agent clearly documents the risk before proceeding

#### CI (async, ~10min)

pytest runs on CI, not in pre-push. See `docs/AI_AGENTS.md` §CI discipline for when to check CI status.

#### Merge to `current`

Every PR merged to `current` should be publishable. The pre-push gate is the minimum bar. CI must be green before merging (see `[[GIT_FLOW.md#Feature--current]]`).

### Context compaction

Before compacting context or ending session:

- Update `docs/DESIGN_DECISIONS.md` with new choices
- Update `TODO.md` (remove completed — implemented work belongs in commit messages, not TODO; reorder backlog)
- Run AI instructions drift check (see `[[DOCS.md#AI-Instructions-Drift-Check]]`)
- Audit cross-references: scan every `.md` file under `docs/` and `.skills/` for hardcoded step numbers. Replace with section-title references.
- If session involved doc restructuring, propose retrospective as the finalization step (do not run mid-session)

### Task management

- **TODO.md**: every unimplemented idea MUST live in TODO.md Backlog or Icebox. Removing from Icebox requires explicit user request. Document rejection reasons in `docs/DESIGN_DECISIONS.md` when declining a feature.
- **Priority ladder**: CI fixes > PRs > stale branches > backlog > icebox.

### Process docs during code work

Do not update process documentation while implementing features or fixing bugs on a feature branch. Instead, gather observations and suggest improvements. Process doc changes happen on dedicated `docs/` branches.

**Exception**: if the architecture-first or doc-first cycle was violated (code before doc), add a `TODO.md` debt entry mid-sprint — this is a violation record, not a doc change.

### Stop signal

When any commit requires user review (AI instruction change, process change, non-trivial decision), output a visible stop banner and do NOT proceed:

```
🟡 STOP — <reason>
```

Do not commit, stash, or proceed without user approval. This overrides all automation rules — if in doubt, STOP.

### .editorconfig sync

Every new file type should have an `.editorconfig` entry. Keep `.editorconfig` in sync with formatter configs (dprint, ruff).

## Session Lifecycle

### Session start

**Why**: Every session starts from a known state — no orphaned WIP, no stale assumptions, no format drift.

**What**:

1. Sync with remote and check for lingering work from the last session
1. Read `.unfinished.plan.md` to understand what was interrupted
1. Sync with upstream and verify `upstream/current` is not unexpectedly ahead of `origin/current`
1. Verify pre-commit hooks pass before touching any code
1. Branch from `upstream/current`

The exact commands for each step are in `AGENTS.md` §Pre-flight checklist and `[[GIT_FLOW.md#Rules]]` (branch from `upstream/current`).

### Plan-state discipline (run start + checkpoints)

Plan-state updates are a **mandatory part of agentic development**, not an end-of-session nicety: at the **start of any task run** and at named **checkpoints**, refresh the session plan state — todo list + `.unfinished.plan.md` (date/time, focus, branch, base hash, dirty files, done/remaining, key decisions; the file is written out at \[[#Session-end--wrap-up-protocol|session end, step 8]\]). Concrete checkpoints: **run start, after every commit, after every test or gate run, before opening a PR, before every squash-merge, and at session end** — a plan left stale between commits is the exact miss this rule prevents (2026-09-06: `todowrite` drifted while PR work progressed). Mandatory in long gated/batched runs because the plan (1) **keeps the user informed** — state is always readable, never reconstructed at the end; (2) **keeps the agent focused** — it is the contract that gates and retro analysis read; (3) **keeps the session crash-safe** — sessions do crash, and `.unfinished.plan.md` is the exact recovery handoff read at the next Session start.

**Plan-task doc references**: every todo in a work plan that enforces a project discipline rule (stash triage, build-from-clean, subagent isolation, merge discipline, etc.) must include a direct `Read more in <doc> §<section>` reference. A subagent executes the rule only when it can read it from the source — the reference is its proof of conformance. A plan todo without a doc reference for a discipline requirement is incomplete.

**Plan-task skill loading**: before writing a plan todo, check `.skills/<name>/` for a matching skill README. If one exists, the todo must include a line: `Read more in .skills/<name>/README.md`. The executor reads the skill before the first tool call, not during execution. A plan todo for a documented area (release, testing, audit, review) without a skill reference is incomplete.

**Plan gates**: every plan must include explicit gates for each todo — a binary observable check that proves the todo was done correctly (e.g., "file exists and has two parts separated by `---`"). The executor does not decide what counts as done; the plan defines it.

**OMO-specific**: agents running under OhMyOpenCode may use the `.omo/` boulder system (`.omo/boulder.json` + `.omo/plans/<name>.md`) instead of `.unfinished.plan.md` — see `[[TOOLING.md#OMO]]`. The dev process docs stay agent-agnostic; `.unfinished.plan.md` is the general mechanism.

### Session end — wrap-up protocol

**Why**: Knowledge must persist across sessions. Every session produces new decisions, dead ends, and metric changes — these must be captured before they are lost.

**What**:

1. **Update `docs/DESIGN_DECISIONS.md`** — any new tech/framework decision made during the session? Append dated entry.
1. **Update `docs/AI_AGENT_EXPERIENCE.md`** — any dead ends, debugging trails, or workarounds discovered? Append entry (also write immediately when hitting the dead end, not only at end).
1. **Commit `uv.lock`** if dependencies changed (`uv lock`; `uv lock --check` must pass).
1. **Run docs-review for drift**:
   - Load the docs-audit skill (see `docs/AI_AGENTS.md` §Skills)
   - Run doc health checks (freshness, cross-references, scope, encoding)
   - EXCLUDE frequently changed knowledge docs: `AI_AGENT_EXPERIENCE.md`, `TODO.md`, `CODE_ISSUES.md`, `AGENTS.md` (these are expected to drift)
1. **Self-improvement check** — any new guardrails needed?
   - Process rules → `docs/DEVELOPMENT_PROCESS.md`
   - Pre-flight items → `AGENTS.md`
1. **Run the session retrospective — mandatory before any PR** — load the `retrospective-analysis` skill (light or full) and append the entry to `docs/RETROSPECTIVES.md` before opening a PR. If a PR was opened without it, add the retro as the last commit and update the PR description. This replaces the old "retro is not part of wrap-up" rule — every shipped session gets a retro entry. See `docs/RETROSPECTIVES.md`.
1. **Upstream re-sync check** — did this session refresh from upstream after the initial sync? If yes, a **Rescan summary** must have been produced and reported to the user (see \[[#Upstream-re-sync]\]). A silent refresh that never applied the upstream doc/CI changes to the session is a missed-knowledge gap.
1. Write `.unfinished.plan.md` with date/time, focus task, branch, last commit hash, dirty files, completed and remaining steps, undocumented decisions.
1. If on a feature branch with unfinished code: commit WIP, create `_UNFINISHED.md` as the final commit. `_UNFINISHED.md` is always the last commit — stripped automatically by squash-merge. `.unfinished.plan.md` is never committed (see `.gitignore`).
1. Verify working tree is clean.

### CI green rule

**Why**: Broken CI hides regressions from everyone. A red `upstream/current` CI blocks all work until fixed.

**What**:

- CI on `upstream/current` must be green at all times
- Never commit to `current` directly — all work goes to feature branches
- Before every push: tests, lint, format, pre-commit, secrets check — all must pass
- After every push: wait for CI, fix immediately if red

The full pre-flight checklists are in `AGENTS.md` (Pre-flight checklist). The push command reference is in `[[GIT_FLOW.md#CI-status]]` and `[[GIT_FLOW.md#Feature--current]]`.

## Skill Conventions

Skills live in `.skills/<name>/README.md` (canonical). Per-vendor stubs in `.opencode/skills/`, `.claude/skills/`, `.agents/skills/`.
Skills architecture (definition, delegation chain, extraction triggers, creation checklist, lifecycle, maintenance) is in `docs/AI_AGENTS.md` §Skills.

## New Artifact Checklist

Before creating new files or directories, verify scope and existing overlap.

## Tool Source of Truth

Python tools (ruff, pytest, mdformat, pre-commit) are installed via `uv` — managed in `pyproject.toml` `[dependency-groups]`. Non-Python tools (dprint, commitlint) are managed via pre-commit repo hooks. Never install linting/formatting tools globally — always use `uv run`.

To upgrade a Python tool: bump the version in `pyproject.toml` → `uv lock` → commit. No pre-commit config update needed.

## Decision Enforcement

Every process rule is enforced at one of three layers:

| Layer | Mechanism | Example |
|---|---|---|
| 1 — Tool config | Automated guard in tooling | Pre-commit hooks, ruff rules, commitlint |
| 2 — CI check | Fails in CI pipeline | CI runs `uv lock --check` (lock ↔ pyproject parity) |
| 3 — Documentation | Documented, manually enforced | Planning phase, doc-first cycle |

When adding a new rule: enforce at the lowest possible layer. Only document (layer 3) what cannot be automated (layers 1-2). Add CI checks (layer 2) to verify layer-1 configs are honored.

## Tooling Parity

Every CI check must have a corresponding local check that behaves identically.
A CI check with no local equivalent, or a local check that silently passes while
CI fails, creates false confidence and wastes server time.

### Parity rules

1. **Match entry points** — pre-commit hook `entry:` must match the CI workflow
   command exactly (minus `--check` flag). If CI runs `uv run mdformat --check docs/`,
   the hook must run `uv run mdformat docs/`.
1. **Test locally** — after adding or modifying a pre-commit hook, verify it
   actually runs and catches violations:
   ```bash
   uv run pre-commit run <hook-id> --all-files
   ```
   If this passes, but the file violates the hook's rule, the hook is broken.
1. **Same paths** — if CI uses explicit file paths, the local check must use the
   same paths. A hook that uses `mdformat .` while CI uses `docs/ AGENTS.md ...`
   will work on Linux (no `.venv/` traversal issue) but silently fail on Windows.
1. **No silent failures** — every pre-commit hook must exit non-zero on
   violation. If a hook can crash (UnicodeDecodeError, missing tool, path issue),
   fix the entry point rather than ignoring the failure.

### What to do when adding a new CI step

1. Add the check to the CI workflow file
1. Add a matching pre-commit hook in `.pre-commit-config.yaml`
1. Run the hook locally to verify it catches a deliberate violation
1. Run the CI workflow to verify it produces the same result

### CI job vs step separation

Sequential steps in a single job use fail-fast (`bash -e` by default) — a failed step aborts the job, masking later results. This is acceptable for local pre-push (fast iteration, fix and retry in seconds).

For CI, use separate jobs with `needs: [...]` + `if: always()` so lint/type failures do not block test execution. Both results are visible in the CI summary. See `[[QUALITY_MANAGEMENT.md#CI-Discipline]]` for rationale and pattern.

### Diagnosis: pre-commit hook not catching what CI catches

## Visual QA Before Merge

Any PR that changes `src/templates/`, `src/static/assets/css/`, or any render
logic must be visually verified before merge. CI checks syntax but cannot detect
layout breaks (overlapping text, missing script execution, broken CSS classes).

### Scope: changed pages only

You don't need to screenshot the whole site. Only pages affected by the diff:

- Changed a template → screenshot that template
- Changed CSS → screenshot one page per affected component
- Changed a form/filter → interact with it (type, click, verify response)

### How

1. Start the local demo server (use gunicorn, not Flask's reloader):
   ```bash
   SE_SECRET_KEY=demo SE_START_SCHEDULER=0 gunicorn -w 1 -b 0.0.0.0:5000 'flask_se:app'
   ```
1. Use Playwright to navigate, screenshot, and interact with changed pages.
1. Verify: rendered output matches your intent. Search works. Forms submit.
   Layout matches existing page patterns (`slice bg-dark pt-9` for base_dark).

### CI cannot catch this

CI runs `pytest`, `ruff`, `basedpyright`, and `pytest --cov`. None of these
render a page and check that a filter dropdown actually filters, or that a
search input dispatches its event. Visual QA is the only gate for behavioral
correctness of rendered HTML.

If CI fails on a check that pre-commit should have caught:

1. Run the hook manually: `uv run pre-commit run <hook-id> --all-files`
1. Does it crash? (check exit code + error output)
1. Does it use different paths/arguments than the CI workflow?
1. Does it work on one platform but not another?
1. Fix the entry point so the local check matches the CI check exactly.

## Error triage

After every command that produces error output or a non-zero exit, ask:

"Was this expected? Would I have been surprised if it succeeded?"

- If yes (expected) → proceed, the error is a known path
- If no (unexpected) → stop and investigate. Root cause first, fix second, skip third.

## Encoding Policy

All source files must be UTF-8. Declare encoding at the top of every file.

## Version Control

See `docs/GIT_FLOW.md` — branching, merge strategy, commit discipline, signoff policy.

## Retrospectives

See `docs/RETROSPECTIVES.md` — historical record of process gaps and fixes.

## Testing

See `docs/TESTING.md` for testing discipline, coverage targets, xfail policy, and long-term gaps.

## Styling & Linting

```bash
ruff check src/
ruff format src/
mdformat docs/ AGENTS.md CLAUDE.md README.md TODO.md .skills/ .opencode/commands/ .claude/ .agents/
```

Ruff and mdformat are enforced via pre-commit hooks. See `.pre-commit-config.yaml`.

The mdformat pre-commit hook uses **explicit paths** matching the CI workflow:
`docs/ AGENTS.md CLAUDE.md README.md TODO.md .skills/ .opencode/commands/ .claude/ .agents/`.
Never use `mdformat .` — on Windows it traverses `.venv/` which contains vendor `.md` files with non-UTF-8 bytes, causing a silent crash.

## Code Review Checklist

Every item must pass before merge to `current`:

| # | Check | What to verify |
|---|---|---|
| 1 | **Tests pass** | `docs/TESTING.md` — full suite green, coverage within target |
| 2 | **Lint** | `ruff` clean |
| 2a | **Types** (active) | `basedpyright src/` passes, no new `# pyright: ignore[code]` — per-module overrides in pyproject.toml |
| 3 | **Format** | `ruff format` + `mdformat` applied |
| 4 | **Edge cases** | `[[TESTING.md#Testing-Discipline]]` — empty inputs, boundary values, failure modes tested |
| 5 | **Error messages** | Actionable, follow existing pattern (field → reason) |
| 6 | **Docs sync** | `[[DOCS.md#Integrity]]` applied — H1 → aim → scope on every `.md`, encoding declarations, cross-references resolved |
| 7 | **AI instructions** | New quirks added? Existing ones still accurate? Verify no unique content — every claim cross-references a canonical doc (`[[DOCS.md#Canonical-Source-Discipline]]`). |
| 8 | **`uv.lock` in sync** | `uv lock --check` passes; commit `uv.lock` if deps changed |
| 9 | **Backward compat** | Existing behavior unchanged |
| 10 | **No secrets** | No hardcoded keys, tokens, or production URLs |
| 11 | **Conventions** | Code style matches existing patterns |
| 12 | **Process compliance** | Architecture-first cycle followed? Zero bug policy respected? Any violations documented in `TODO.md`? |
| 13 | **Crash safety scan** | No bare `except:`, no `sys.exit()` in non-CLI modules, routes handle DB errors, `request.form.get(...)` has default values |
| 14 | **File safety scan** | Upload path traversal blocked, file extension validated, `send_file` paths sanitized, temp files cleaned up |
| 15 | **Secrets in logs** | Scan CI output and application logs for leaked keys, tokens, passwords — distinguish ephemeral vs persistent |
| 16 | **Redirect validation** | Scan for unvalidated `next`-parameter redirects — verify relative URL check or whitelist |
| 17 | **Deprecation scan** | Check each P4 entry in `docs/CODE_ISSUES.md` against current dependency versions — escalate if now breaking |
| 18 | **Feature removal sweep** | When a feature is removed/abandoned, sweep the whole surface: its UI in **all** templates (not only the page where it was noticed), routes, config, deps, DB schema, sitemap/og/CSP exclusions, and docs (compliance tables, catalog). Record the decision in `docs/DESIGN_DECISIONS.md`. Pattern origin: Google-SSO removal (2026-07-01) swept only `login.html`, leaving a day-one dead Google button on `register_basic.html` and a fully live backend OAuth path — see `docs/RETROSPECTIVES.md` 2026-08-31 |

## Security alerts (dedicated PR, before release)

Security is a priority above feature work. Triage and fix GitHub security alerts
in a **dedicated PR** (never bundled with a feature or a cleanup PR), and land
security cleanup **before** cutting a release. The release gate is
`docs/RELEASE_CHECKLIST.md` B4.

1. **Triage** all three alert surfaces on the default branch:
   - Dependabot: `gh api "repos/<owner>/<repo>/dependabot/alerts?state=open"`
   - Code scanning: `gh api "repos/<owner>/<repo>/code-scanning/alerts?state=open"`
   - Secret scanning: `gh api "repos/<owner>/<repo>/secret-scanning/alerts?state=open"`
1. **Assess** each: real vs false positive; native code vs test-only; new vs
   pre-existing. Record the disposition (fix, or accept/dismiss with a reason)
   per `docs/AI_AGENTS.md §Skills`.
1. **Fix** in the dedicated PR — prefer a hard, static-analysis-recognizable
   guarantee over a "looks sanitized" one (e.g. explicit path containment, a
   linear parser instead of a backtracking regex). Add a regression test.
1. If a fix cannot land immediately, record the accepted risk and the plan; do
   not silently ship an untriaged alert.
1. **Dependabot PRs are part of the gate**: before tagging a release there must be
   **zero open Dependabot PRs** — triage and merge each one (they must be green),
   or get an explicit user waiver for a specific PR (e.g. a bump that breaks
   something). An open dependency PR at release time means the release ships with
   a known pending update.

## Dependencies

`pyproject.toml` is the dependency source of truth; the committed `uv.lock` is
the deploy lock. Dev, CI, and prod all install with uv (see `docs/DESIGN_DECISIONS.md`
[2026-09-10], which supersedes the old uv+pip split):

```bash
uv add <package>            # add a dependency (updates pyproject.toml + uv.lock)
uv sync                     # install all deps (main + dev)
uv sync --frozen --no-dev   # exactly what prod runs (see docs/RELEASE_CHECKLIST.md B1)
uv lock --check             # lock ↔ pyproject parity (pre-push + CI enforce this)
```

**Declare direct imports as direct dependencies.** A package imported in `src/`
must be listed in `[project] dependencies` — never rely on it being present as
a transitive of something else. When removing a dependency, grep `src/` for
direct imports of its transitive packages first (removing `flask-migrate`
silently dropped `flask-sqlalchemy`/`sqlalchemy`, both imported directly;
`uv sync --frozen` on the prod path now surfaces this at install time).

## Release

Versioning is date-based — every release is tagged `vYYYY.MM.DD` (see
`docs/GIT_FLOW.md` §Versioning). Releasing:

0. **Run the release guardrail** — `docs/RELEASE_CHECKLIST.md` §A must-update
   items (summer-school year, TESTING reference, roadmap marks) are fixed in the
   release commit; §B check-only items are verified. The sitemap lastmod and
   footer copyright are auto-derived (no bump needed — see checklist B14).
1. **Determine the previous release tag** — query live data, do NOT hardcode:
   `gh release list --repo spbu-se/spbu_se_site --limit 10 --json tagName,isDraft`
   Filter to the latest published (non-draft) tag. Using a guessed or assumed
   tag instead of querying live data is a process violation — the tag determines
   the PR list, compare link, and dependency context.
1. Run the `release-notes` skill (`docs/AI_AGENTS.md §Skills`) to generate
   `.tmp/release-notes.md` — Part 1 plain-English user summary, Part 2 developer
   changelog (dependencies table, major changes, contributors, compare link).
   Drafts live in `.tmp/` (gitignored) — never at the repo root.
1. Update version references if any
1. Build static site if needed: `uv run python src/flask_se.py build`
1. Confirm the prod install path still works if dependencies changed: `uv sync --frozen --no-dev`
1. Tag and push to the canonical repo (signed, GPG or SSH):
   ```bash
   git tag -s vYYYY.MM.DD && git push <upstream> vYYYY.MM.DD
   ```
   Pushing the tag does **not** deploy — it only prepares the release.

**Release notes gate**: before tagging, verify `.tmp/release-notes.md` exists and was generated by `.skills/release-notes`. A hand-written or missing file blocks the tag. The file must have two parts separated by `---` — Part 1 (user-facing, no jargon) and Part 2 (developer reference, dependency table, compare link). Run `grep '^---$' .tmp/release-notes.md` — if it fails, the skill was not used.

1. **Verify the signing gate (hard rule — deploy/release only signed):** confirm
   the `verify-signature` job in `deploy_to_production.yml` is **green** on the
   tag-push run (`gh run list --branch vYYYY.MM.DD`) and run
   `git verify-tag vYYYY.MM.DD` locally. If either fails, STOP — do not create or
   publish the release. The `deploy` job runs only after this gate passes, so an
   unsigned/lightweight tag can never deploy (checklist B15).
1. Create (or let CI create) the draft release:
   - When `OPENCODE_ZEN_API_KEY` is set, the `release` job in
     `deploy_to_production.yml` creates a **draft** GitHub release with the
     generated notes on the tag push.
   - Until the secret is configured, create the draft manually from the notes
     in `.tmp/release-notes.md` (see the `release-notes` skill).
1. **Publish the draft manually** — drafts are never auto-published. Publishing
   is what triggers the production deploy: the `deploy` job in
   `deploy_to_production.yml` runs on `release: published` and POSTs the
   production webhook with the release tag and its pinned commit.

### Open Source Recommendations

For public deployment, consider: `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `CHANGELOG.md`, `CITATION.cff` (academic citation metadata), `.github/FUNDING.yml` (funding channels).

## Process Improvements Backlog

Acknowledged process improvement ideas that are not yet implemented. These are process-debt items, not project tasks — they live here rather than `TODO.md`.

| # | Topic | Description |
|---|-------|-------------|
| 1 | **Recovery procedures** | Document `git reflog`, `git revert`, `git reset` guidance for recovery from bad merges or lost commits |
| 2 | **Conflict resolution strategy** | Define how to handle merge conflicts during squash-merge to `current` |
| 3 | **Push cadence** | Rule for when to push branches to remote (after every commit? only before PR?) |
| 4 | **Definition of Done** | Rename §3.5 checklist to "Definition of Done" for clarity, add any missing items |
| 5 | **CI pipeline documentation** | Document what runs in CI (same as pre-commit + tests? additional steps?) |
| 6 | **.editorconfig sync** | Auto-detect new file types and add editorconfig entries |
| 7 | **Branch protection** | Set up GitHub branch protection on `current` (require status checks, block direct pushes). Requires repo admin access — discuss with repo owner. |
