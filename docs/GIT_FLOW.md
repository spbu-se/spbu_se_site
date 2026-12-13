______________________________________________________________________

## title: "Git Flow" tags: ["git", "workflow"] scope: agent

# Git Flow

<!-- encoding: utf-8 -->

Version control workflow, branching model, commit conventions, and guardrails for the SE Site project. Every practice here answers: *which Strategic Priority does this serve? Which Operational Heuristic does it follow?* See `docs/DEVELOPMENT_PROCESS.md` §Process Identity → Project Doctrine.

Covers: branching, merge strategy, commit discipline, rebase policy, signoff policy, versioning. Does not cover: planning phase, development process, code review — see `docs/DEVELOPMENT_PROCESS.md`. Retrospectives — see `docs/RETROSPECTIVES.md`.

## Branching

### Prefixes

| Prefix | Purpose | Merges to | Lifecycle |
|--------|---------|-----------|-----------|
| `feat/` | New features | current | Delete after squash-merge |
| `fix/` | Bug fixes | current | Delete after squash-merge |
| `refactor/` | No behavior change | current | Delete after squash-merge |
| `docs/` | Documentation | current | Delete after squash-merge |
| `test/` | Test-only | current | Delete after squash-merge |
| `hotfix/` | Emergency production bug or broken CI | current (direct) | Delete after merge |
| `ci/` | CI workflow changes | current | Delete after squash-merge |
| `chore/` | Maintenance, deps, build config | current | Delete after squash-merge |
| `staging-auto-*` | Auto-mode scratch space | current (squash) | Squash-merged with clean feature-grouped commits |
| `experiment/` | Throwaway ideas | never | `git branch -D` |

### Rules

- **Branch from `upstream/current`** — always. `hotfix/` branches from `current` too, but merges via the direct lane (\[[#Hotfix--current-direct-lane]\]) instead of a PR.
- **Dirty tree guard** — before `git checkout -b`, commit or stash all working tree changes. Uncommitted edits silently leak into the wrong commits.
- **Stash triage before every commit/push** — `git stash list`. If any stash contains intended work (not a temporary build-time cleanup), pop it and commit. A stash with real changes is invisible, unlinked from any branch, and gets consumed by the first subagent that runs `stash pop`. Stashing for a clean working directory is fine — the triage ensures the stash doesn't become lost work.
- **One concern per commit**: a commit addresses exactly one root cause. Same root cause + same file + same fix pattern → one commit. Different root causes (different bugs, different patterns) → different commits. Pre-analysis findings that share a root cause with the reported issue can be grouped; findings with independent root causes are separate commits. A commit message must include `(#N)` for the primary issue it resolves, and `Closes #N` in the PR body.
- **Auto-branch naming** — in unattended mode: `git checkout -b staging-auto-<UTC-timestamp> origin/current`.

### Legacy staging

Prior to 2026-09 this project used a two-branch model (feature → staging → current). `origin/staging` still exists with 79 orphan commits. No new work branches from staging.

## Merge Strategy

### Feature → current

**Why**: Squash-merge keeps `current` history linear and readable — one commit per feature, easy to review and revert. This aligns with [Strategic Priority: Low effort] and [Strategic Priority: Clean history].

**How**:

```bash
gh pr create --base current --head <branch> --title "<summary>"
gh pr checks <number> --watch
gh pr merge <number> --squash --delete-branch
```

The PR → squash-merge lane is the standard path for all feature branches; `AGENTS.md` (pre-flight checklist) documents the same flow — create a PR, wait for CI green, then squash-merge via `gh pr merge --squash --delete-branch`.

**Exception for `experiment/`**: never merged. Delete with `git branch -D experiment/<name>`.

**Quality gate — pre-push**: Before proposing squash-merge, ensure the branch's pre-push hooks passed cleanly. The pre-push gate is the minimum bar for `current` — if a branch cannot pass pre-push, it should not be merged.

**Quality gate — CI (PR gate)**: Feature branches (`feat/`, `fix/`, `refactor/`, `docs/`, `test/`, `ci/`, `chore/`) do not trigger CI on their own branch — the `ci.yml` workflow runs on pushes to `current` and on PRs targeting `current`. Before merging any pushed feature branch:

1. Create a PR: `gh pr create --base current --head <branch> --title "<summary>"`
1. Wait for CI: `gh pr checks <number> --watch`
1. If CI fails, fix on branch, push, retry
1. Only when green, merge: `gh pr merge <number> --squash --delete-branch`

**Mandatory retrospective before any PR**: every PR must have a session
retrospective entry appended to `docs/RETROSPECTIVES.md` (run
`docs/AI_AGENTS.md §Skills`) before the PR is created. If a PR was opened
without one, add the retro as the last commit and update the PR description. See
`[[DEVELOPMENT_PROCESS.md#Session-Lifecycle]]`.

**Exception**: `staging-auto-*` branches skip the PR gate — their name pattern already matches the CI workflow trigger.

**Never continue on a squash-merged branch without explicit user instruction**. After `gh pr merge --squash` to `current`, the branch is consumed. Any further work must either start a new branch or be explicitly approved — squash-merge creates a different commit tree, and git cannot cleanly merge subsequent changes.

### Hotfix → current (direct lane)

**Why**: Production-blocking bugs must reach production immediately — aligns with [Strategic Priority: Zero bugs]. The debt log documents the quality tradeoff: speed now, backfill later.

**How**:

```bash
git checkout -b hotfix/<name> current
# fix, test, commit
git checkout current
git merge hotfix/<name>
git tag v<version>
```

Bypasses the PR lane for production-blocking bugs only. Can also use `gh pr merge --admin --squash` for cross-fork hotfixes — but **only after CI is green**
(`gh pr checks <N>` passes lint/test/assets). Never `--admin` before CI
completes: a broken `current` takes hours to recover.

If pre-commit hooks must be skipped (`--no-verify` for a broken hook), run
manually immediately after the commit:

```bash
uv run mdformat --check <all-changed-docs>
uv run pre-commit run --all-files --hook-stage pre-push
```

Push only after both pass.

After merge, verify CI on `current` — `gh run list --branch current --limit 1 --json conclusion` must show `success`. If red, fix immediately.

Log debt in `TODO.md`:

```
[HOTFIX_DEBT] Review origin of hotfix/<name>, then backfill docs, expand test coverage, and verify the fix is complete
```

### Only signed, verifiable commits and tags on `current`

**Rule**: every commit and tag that lands on `current` must be **signed and
verifiable** — a commit whose GitHub verification is not `true`/`valid` is a
process violation and must be investigated before anything else is merged on
top of it.

**Why**: unsigned history on a production branch cannot be attributed or
re-verified, and a single unverified commit hides a broken merge lane. One
lane produces verified commits automatically; the other must not be used
without a signature.

- **Standard lane (PR squash-merge)**: `gh pr merge <n> --squash` — the merge
  commit is created and signed by GitHub (committer `GitHub`), so
  verification is `true`/`valid` automatically. This is the only lane for
  regular work.
- **Emergency lane (hotfix direct push, \[[#Hotfix--current-direct-lane]\])**: permitted for
  production-blocking fixes only, and the pushed commits **must be signed
  with a key registered to the committer's GitHub account** so GitHub marks
  them Verified:
  ```bash
  git commit -S          # GPG or SSH signing key uploaded to GitHub
  git tag -s v<version>  # release tags are signed too
  ```
  An unsigned hotfix commit on `current` is a process violation even though
  the emergency was legitimate.
- **Post-merge check** (mirror of the deploy check, `docs/TOOLING.md`
  §Signed-commit verification): after every merge assert the head commit
  verifies; an unverified result means a direct push or rebase-merge leaked
  into `current`.

**Counter-example**: `446e39f` ("chore: sync uv.lock for dependabot pip group
bump", 2026-09-02) is the newest unsigned commit on `current` — a locally
committed lock sync that bypassed the squash lane. The 268 older unsigned
commits in history predate this rule and are left as-is (never rewrite public
history); the rule is going-forward.

### Staging is legacy

Staging is never deleted, but it is no longer used. It was the integration branch in the two-branch model (feature → staging → current); since 2026-09 the project is single-branch — features merge straight to `current` via PR squash-merge (\[[#Feature--current]\]). `origin/staging` still exists with 79 orphan commits; no new work branches from it and no merges target it.

**Quality gate**: Feature → current (tests pass via PR CI; full verification per `[[DEVELOPMENT_PROCESS.md#Code-Review-Checklist]]`).

## Commit Discipline

### Staging discipline

**Why**: Explicit staging prevents accidental commits of build artifacts and generated files — these pollute history and create noise in blame and review. Keeping them out from the start avoids later cleanup cost.

**What**: Stage files explicitly, never `git add .` or `git add -A`. Reject build artifacts, generated binaries, and vendored dependencies (see `.gitignore` for the canonical deny list).

**How**:

```bash
git add <file1> <file2>
git diff --cached --name-only
```

### Adding a new tool

When introducing a linter, formatter, or build tool that produces files:

1. Add its artifact patterns to `.gitignore` **before** running the tool
1. Verify with `git status --short` that nothing unexpected appeared
1. Only then commit the tool config

**Default pattern**: `git check-ignore <path>` should return a rule. If it doesn't, the artifact is not protected.

### Rescue

**Why**: Accidents happen. A documented rescue pattern saves debugging time and prevents further corruption (like accidentally committing the fix instead of removing the artifact). This aligns with [Strategic Priority: Low effort].

**What**: If an artifact was committed by accident, remove it from tracking and add its pattern to `.gitignore`.

**How**:

```bash
git rm --cached <path/to/artifact>
echo "<pattern>" >> .gitignore
git add .gitignore
git commit -m "chore: remove <artifact> from tracking"
```

### Branch prefix → commit type

| Branch prefix | Commit type |
|---|---|
| `feat/` | `feat:` |
| `fix/` | `fix:` |
| `refactor/` | `refactor:` |
| `docs/` | `docs:` |
| `test/` | `test:` |
| `hotfix/` | `hotfix:` |
| `ci/` | `ci:` |
| `chore/` | `chore:` |

### Linter-only commits

**Why**: Formatting-only changes are mechanical — they carry no behavioral risk and blocking the author for review wastes time. This aligns with [Strategic Priority: Low effort].

**What**: Commits that only touch formatters or linters (ruff, mdformat, dprint) and pass all checks need no user review. May be committed and pushed directly to staging.

**How**: After such a commit lands on staging, add its hash to `.git-blame-ignore-revs` (create if missing). Run `git blame --ignore-revs-file .git-blame-ignore-revs` to skip formatting noise.

## Signoff Policy

| Merge type | Signoff | Why |
|-----------|---------|-----|
| Feature → staging | `--no-gpg-sign` | Avoids GPG agent unlock during frequent commits |
| `staging-auto-*` commits | `--no-gpg-sign` | Required for unattended automation |
| Interactive staging merges | GPG signoff | Merges to permanent integration branch |
| `staging` → `current` | GPG signoff | Production gate |
| `hotfix/` → `current` | GPG signoff | Production gate |
| `git tag v<version>` | GPG signoff | Tagged merge commit |

**Guardrail**: signoff policy is enforced via per-command flags, not global git config. Never set `commit.gpgsign` globally — automation branches must not trigger keylocker dialogs.

## Rebase Policy

- **When allowed**: feature branches only, pre-stage only, solo branches only.
- **How**: use safe force-push (see git documentation for the correct flag — never bare `--force`).
- **When recommended**: if a stale branch has 10+ commits or 5+ file conflicts, rebasing onto staging before squash-merging turns a single huge conflict resolution into manageable per-commit steps.

## Stale Branch Audit

**Why**: Stale branches accumulate and create confusion — which branches are active? which were abandoned? Cleaning after each merge keeps the branch list trustworthy and reduces cognitive load. This aligns with [Strategic Priority: Low effort].

**What**: After each merge to current, delete merged local branches. Before new tasks, list stale remote branches.

**How**:

```bash
git branch --merged current | Select-String -NotMatch "current"
```

Delete all listed branches. List stale remote branches before new tasks:

```bash
git branch -r --no-merged origin/current
git branch -r --no-merged origin/staging
```

## Versioning

Date-based versions: every release is tagged `vYYYY.MM.DD` (zero-filled, e.g.
`v2025.09.09`, `v2026.08.08`). Date versions are inherently ordered and
unambiguous, and they match the release cadence — there is no semantic bump to
derive. The release tag is created only when a release is actually shipped, not
on every merge to `current`.

**Release flow** (see `docs/DEVELOPMENT_PROCESS.md` §Release):

```bash
git tag -s vYYYY.MM.DD           # signed tag (GPG or SSH) at current
git push <upstream> vYYYY.MM.DD  # pushes to the canonical repo
```

Pushing the `v*.*.*` tag to `upstream` **prepares** the release — it does not
deploy. When the `OPENCODE_ZEN_API_KEY` secret is configured, the `release` job
in `deploy_to_production.yml` creates a **DRAFT** GitHub release with notes
generated by the `release-notes` skill (`.skills/release-notes/`). The draft is
never auto-published: the maintainer reviews the notes and publishes manually.
Until the secret is set, draft notes are created by hand following the skill.

Production deploys only when a release is **published**: the `deploy` job in
`deploy_to_production.yml` runs on `release: published` and POSTs the production
webhook with the release tag and its pinned commit. A tag that is never released
never reaches production.

If a tag already exists and must be re-created (e.g. a mis-tag), delete it first:
`git tag -d vYYYY.MM.DD` and `git push <upstream> --delete vYYYY.MM.DD`.

## GitHub Integration

### Branch protection (aspirational)

**Why**: Prevents accidental pushes to `current` and ensures CI quality gates are enforced before production merges. This aligns with [Strategic Priority: Robust] — no bypass of the feature→current gate.

**What**: Protect `current` from direct pushes and enforce status checks. Requires repo admin access.

### status

**Why**: Fast CI feedback reduces debugging cost — catching a failure seconds after push is cheaper than finding it hours later. This aligns with [Strategic Priority: Low effort].

**What**: Before starting new work, verify CI on `current` is green. After push, wait for CI completion.

**How**:

```bash
gh run list --branch current --json status,conclusion,databaseId
gh run view <run-id> --log-failed
gh run watch <run-id>
```

### Pre-merge refresh

**Why**: `uv.lock` is the deploy lock — if it drifts from `pyproject.toml`, `uv sync --frozen` fails and blocks deploy. Pre-push and CI check parity, so verifying locally saves a cycle.

**What**: Before proposing merge to current, confirm the lock is in sync.

```bash
uv lock --check
```

### PR gate for feature branches

See \[[#Feature--current]\] — the PR gate is the standard path for all feature branches pushed to remote. Always create a PR before merging to current.

**PR body contract** — the body documents *results and non-obvious decisions*,
not a file-by-file changelog (recoverable from `git diff`). Cover:

- **Root cause** — traced to the actual reason (missing check, missing doc,
  wrong assumption), not "various X accumulated"
- **Profit** — measurable benefit, numbers if possible
- **Trade-offs** — alternatives rejected and why
- **Verification** — proof not visible in the diff or CI
- **Out of scope** — explicit non-goals (optional but encouraged)

Do NOT list changed files, CI status, or commit hashes — all visible elsewhere.
The squash-merge body (feature → staging) carries this information forward.

Wrap-up protocol is in `[[DEVELOPMENT_PROCESS.md#Session-Lifecycle]]` — includes DESIGN_DECISIONS.md and AI_AGENT_EXPERIENCE.md updates, docs-review for drift, self-improvement check, and the **mandatory session retrospective** (every PR must carry a `docs/RETROSPECTIVES.md` entry; if missing, add it as the last commit and update the PR description).

### Fork workflow (contributions to upstream)

**When**: Contributing to the canonical repo (`spbu-se/spbu_se_site`) from a fork (`iakov/spbu_se_site`).

**Rules**:

1. **Work only in the fork** — never push branches to `upstream`. `origin` = fork, `upstream` = canonical.

1. **Squash-merge into fork `staging`** — each feature branch is squash-merged into the fork's `staging` (local: `git checkout staging && git merge --squash <branch> && git commit`), then pushed: `git push origin staging`.

1. **Stacked PRs to upstream `current`** — the canonical repo has **no `staging` branch**; all PRs target `current`. Open the PR from `iakov:staging`:

   ```bash
   gh pr create --repo spbu-se/spbu_se_site --base current --head iakov:staging
   ```

   Multiple phases accumulate on the same `staging` head, so the PR stays open and grows — each phase is one squash commit on top.

1. **No upstream merges by the contributor** — unless explicitly authorized, open the PR and stop; the maintainer merges.

1. **Re-sync after each upstream merge** — fast-forward fork `current` and `staging` to `upstream/current`:

   ```bash
   git fetch upstream && git checkout current && git merge --ff-only upstream/current
   git push --no-verify origin current   # and same for staging
   ```

   The next phase's PR from `iakov:staging` then carries only the new phase's diff.

   **Diverged fork `staging`** (2026-08-15): a plain `--ff-only` fails when `staging` is *ahead* of `upstream/current` — which happens when the re-sync was skipped after a stacked-PR squash (#193): `staging` still carries the pre-squash phase commits while `current` holds the squash. These commits are functionally already in `current`. Recover:

   1. Verify nothing is lost — each `staging`-only commit must be functionally present in `current` (tree/content check, e.g. `git show upstream/current:<file>` for the touched paths; `git cherry` is patch-id-based and reports `+` for squash-merged commits — not evidence of loss).
   1. `git checkout staging && git reset --hard upstream/current`
   1. `git push --force-with-lease --no-verify origin staging`
      Only do this when `staging` has no open stacked PR; if a PR head depends on the old commits, rebase that PR first.

**Why**: The canonical `current` is a protected production branch; working entirely inside the fork keeps CI + review on the contributor's side and avoids cluttering upstream with WIP branches.

**Gotchas**: The `staging` head being shared means a PR body must be updated per phase (`gh api -X PATCH repos/spbu-se/spbu_se_site/pulls/<n> -f body="$(cat body.md)"` — the `gh pr edit` GraphQL path is deprecated).

**Pushing a branch to the canonical repo directly**: the `upstream` remote's push URL is deliberately `no-push-to-upstream`. To update a canonical branch (e.g. repairing a dependabot PR's head) push to the bare URL:
`git push --force-with-lease=<ref>:<oid> https://github.com/spbu-se/spbu_se_site.git <local>:<remote>`.
The lease **must be the explicit `<remote-ref>:<expected-oid>` form** — a tracked-ref lease fails with "stale info" because the bare URL has no remote-tracking ref. Read the current remote oid first (`git fetch <url> <ref>`) and pass it as the expected value.

**Stacked-PR merge discipline**: merge **bottom-up** (the PR whose base is
`current` first) and **gate on CI after each merge** before merging the next PR.
Never `--delete-branch` an upstream PR whose head is the shared fork `staging` —
deleting it auto-closes the next stacked PR. If a base/head branch is gone and a
stacked PR auto-closed:

1. Recreate the deleted branch from `upstream/current` (`git branch <name> upstream/current; git push origin <name>`)
1. Reopen and retarget: `gh pr reopen <N>` then `gh pr edit <N> --base current`
1. Delete the temporary base branch
1. Rebuild the head onto the latest `current`: `git reset --hard upstream/current` then `git cherry-pick <first>^..<last>` (its own commits only; skip commits already upstream)
1. `git push --force-with-lease`

**Multi-PR sessions — avoid stacking collisions** (2026-08-15): when a session ships several independent PRs, **branch each PR from `origin/staging` synced to `upstream/current` — never from a sibling PR's branch**. Squash-merge rewrites commit hashes, so a branch built on an unmerged sibling PR conflicts with the merged result on every shared file (`docs/RETROSPECTIVES.md`, `docs/TESTING.md`, `tests/conftest.py`, `TODO.md`). Rules:

1. **Independent PRs → independent bases**: branch each from the synced `staging`/`current`; they merge in any order with no rebase cascade.
1. **Stack only on a real dependency** (the next PR needs the previous PR's code), then **rebase the dependent onto `upstream/current` immediately after each upstream merge** (`git rebase --onto upstream/current <old-base> <branch>`; replay only the dependent's own commits) and force-push.
1. **Commit per branch before switching** when branches share a working tree (stacked development): uncommitted changes follow `git checkout` into whichever branch you switch to, and block the next `git rebase` ("cannot rebase: you have unstaged changes") or leak into the wrong branch's commit. When a CI fix for PR-A and feature code for stacked PR-B sit mixed in one tree, commit each set to its own branch first (`git checkout <A>`, commit A's files, push; `git checkout <B>`, continue).
1. After a squash-merge of a dependency PR, **rebase dependents with `--onto`** (drop the already-merged ancestor commits) rather than a plain `git rebase current` — a plain rebase tries to re-apply the merged squash content and conflicts.
1. **Mid-session upstream re-sync → rescan**: any `fetch`/`pull`/switch during an *active* session (not init/warmup) must be followed by the Upstream re-sync rescan — diff vs the last-known OID, re-read changed AGENTS/docs/CI deltas, apply them to the session, and report a Rescan summary to the user. Fetching without applying is a missed-knowledge gap. See `[[DEVELOPMENT_PROCESS.md#Upstream-re-sync]]`.
1. **Each PR carries only its own retro entry**; when resolving RETROSPECTIVES/TESTING conflicts keep upstream's content and append your own — never drop entries already merged upstream (verify with `git diff upstream/current...<branch> docs/RETROSPECTIVES.md`).
1. After any merge touching the shared docs tail, run `uv run mdformat --check` post-merge (stacked retro merges produce blank-line/EOF artifacts).
