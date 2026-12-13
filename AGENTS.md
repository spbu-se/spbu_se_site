______________________________________________________________________

## title: "Agent Instructions" tags: ["agent", "instructions", "pre-flight"] scope: agent

# SE Site

<!-- encoding: utf-8 -->

Сайт кафедры системного программирования СПбГУ.
`docs/DEVELOPMENT_PROCESS.md` for full workflow. `docs/GIT_FLOW.md` for branching.
`docs/TESTING.md` for testing strategy.

Available skills: `docs/AI_AGENTS.md` lists all `.skills/<name>/` workflows.
Read the matching `.skills/<name>/README.md` manually before starting a task — the `skill` tool does not surface project skills.

Every line must answer: "Would an agent likely miss this without help?" If not, cut it.
CLAUDE.md defers to this file. This file defers to `docs/`.

## Pre-flight checklist

- **Plan-first** — before any work in a task run, update the session plan state: todo list + `.unfinished.plan.md` (date/time, focus, branch, base hash, dirty files, done/remaining, key decisions). **Refresh after every commit, after every test/gate run, and before every push/PR/merge milestone**; complete at the end. Mechanics + rationale: `docs/DEVELOPMENT_PROCESS.md` §0.7. (If using OMO, the `.omo/` boulder system replaces `.unfinished.plan.md` — see `docs/TOOLING.md` §OMO.) The planning agent must identify every `.skills/<name>/` matching each todo, reference it in the todo, and define the completion gate. The executor never decides what to load or what counts as done — the plan does.

- **Never lose local changes** — uncommitted changes found at any point: discuss with user, or commit to a branch. Stashing is for temporary cleanups only — a stashed change you intend to keep is lost work waiting to happen.

- **Plan-task doc references** — every todo in a work plan that enforces a project discipline rule (stash triage, build-from-clean, subagent isolation, merge discipline, etc.) must include a direct `Read more in <doc> §<section>` reference. A subagent executes the rule only when it can read it from the source — the reference is its proof of conformance. A plan todo without a doc reference for a discipline requirement is incomplete. Read more in `docs/DEVELOPMENT_PROCESS.md` §Plan-state discipline.

- `git fetch --prune origin` then `git fetch --prune upstream` — two remotes (`origin` = fork, `upstream` = canonical). The single-command form `git fetch --prune origin upstream` fails with "couldn't find remote ref upstream"

- Create a branch BEFORE any work: `git checkout -b <prefix>/<short-desc> upstream/current`
  Prefixes: feat/, fix/, refactor/, docs/, test/, chore/, ci/, hotfix/, experiment/
  (see `docs/GIT_FLOW.md` §1.1). Never commit directly to `current`.

- Verify current branch is NOT `current`: `git branch --show-current`

- Check `upstream/current` CI — `gh run list --repo spbu-se/spbu_se_site --branch current --limit 1 --json conclusion` — if red, stop and fix first

- **Stash triage before every commit/push** — `git stash list`. If any stash contains intended work (not a temporary build-time cleanup), pop it and commit. A stash with real changes is invisible, unlinked from any branch, and gets consumed by the first subagent that runs `stash pop`. Stashing for a clean working directory is fine — the triage ensures the stash doesn't become lost work. Read more in `docs/GIT_FLOW.md` §Branching → Rules.

- **Load the matching skill before every task** — before starting any task, check `.skills/<name>/` for a matching skill README. If one exists, load it — the skill's rules override your defaults. Skipping this is a process violation.

- **Pre-tag gate** — before `git tag -s v*`, verify:

  1. `uv run python scripts/check_tag.py v*` — verifies HEAD matches upstream/current, gpg.format is `gpg`, signing key exists, email matches key
  1. **Staging has the commit**: the latest CD to staging run for upstream/current HEAD must show `conclusion: success` — `gh run list --repo spbu-se/spbu_se_site --workflow "CD to staging" --branch current --limit 1 --json conclusion --jq '.[0].conclusion'` must be `"success"`
  1. If check passes, run `git tag -s v* -m "Release v*"`
  1. Push tag to upstream
  1. Draft release exists after tag push (`gh release list --repo spbu-se/spbu_se_site`)

- **`--no-verify` discipline** — `git commit --no-verify` bypasses all pre-commit hooks (formatting, encoding checks, secrets scan). Permitted ONLY when a hook is genuinely broken (e.g., LFS stash-bug on unmatched files). When used, MUST manually run:

  - `uv run mdformat --check <all-changed-docs>` immediately after the commit
  - `uv run pre-commit run --all-files --hook-stage pre-push` before the push
  - If mdformat fails, fix and amend the commit; do not push unformatted code

- **No person names in published docs** — RETROSPECTIVES.md, release notes, and any doc in the public repo must NOT contain real person names, GitHub usernames, or emails. Pre-push check: `rg '@|^Contributors|.*<.*@.*>'` on changed docs. Use placeholder roles instead ("the user", "site admin", "ops team").

- **`--admin` merge discipline** — `gh pr merge --admin --squash` bypasses all branch protection (CI checks, review requirements). Permitted ONLY:

  1. When CI is **already green** on the PR (verify via `gh pr checks <N>` before merge)
  1. Or on explicit user order (must acknowledge the bypass risk aloud)
  1. After merge, verify CI on `current` — if CI is red, fix immediately
  1. Never `--admin` before CI starts — waiting costs minutes, fixing a broken current costs hours

- **Read the skill README for this task** — identify which task/skill matches (e.g., `retrospective-analysis`, `test-writer`, `merge-gate`) and read `.skills/<name>/README.md` before starting. Confirm by stating which skill READMEs were read.

- Before PowerShell piped/chained commands or `2>&1`, read `docs/TOOLING.md` §PowerShell (flatten ErrorRecords with `| ForEach-Object { "$_" }`, or suppress stderr with `2>($null)`)

- Before editing any doc, re-read its first 5 lines (scope/aim header). Verify your changes match that scope. If existing content doesn't match, flag it.

- After any command that produces error output or non-zero exit, ask: "Was this expected?" If unexpected, stop and investigate.

- **Timeout recovery**: if a command times out, READ the partial output — calc ETA from progress rate → retry ONCE with right timeout. See `docs/AI_AGENT_EXPERIENCE.md` for the failure pattern.

- Before merge: verify CI shows test results, not just lint results — inspect the CI run log to confirm pytest actually ran, not just basedpyright

- Before merging a pushed feature branch: CI won't trigger on the branch. Create a PR first, wait for CI green, then squash-merge via `gh pr merge --squash --delete-branch`

- Before merging any dependabot PR: verify its head is a descendant of the base branch (`git diff --stat upstream/current..<head>` must show only intended files). Asset-pipeline dep bumps must regenerate the committed min outputs (`npm run build`). Repair + gate: `docs/TOOLING.md` §Dependabot PR repair.

- **Multi-PR sessions**: branch each PR from `upstream/current` (never from a sibling PR's branch); stack only on a real code dependency and rebase dependents onto `upstream/current` after each merge; each PR carries only its own retro — never drop merged retros. See `docs/GIT_FLOW.md §8.5`.

- **Mid-session upstream re-sync** (user- or self-triggered, NOT init/warmup): after fetch/pull/switch, diff + re-scan the changed AGENTS/docs/CI-script deltas, APPLY them to this session, and report a Rescan summary to the user. Steps: `docs/DEVELOPMENT_PROCESS.md` §0.6 (Upstream re-sync).

- Before merge: verify TODO.md has no completed items that belong in commit messages instead

- Before deleting any branch (local or remote): prove it is merged via `gh pr list --repo <owner>/<repo> --state merged --json number,headRefName` — squash-merged branches are never ancestors of `current`, so `git branch --merged`/`-d` can't detect them; forced `-D` is justified only by merged-PR evidence. See `docs/AI_AGENT_EXPERIENCE.md`.

- **Session retrospective is mandatory before any PR** — run `.skills/retrospective-analysis` and append the entry to `docs/RETROSPECTIVES.md` before opening the PR. If a PR was opened without it, add the retro as the last commit and update the PR description. See `docs/DEVELOPMENT_PROCESS.md` §0.7.

- **Templates/CSS changed → visual QA before merge** — start local demo, screenshot changed pages with Playwright, interact with new filters/forms. CI does not catch layout breaks. See `docs/DEVELOPMENT_PROCESS.md` §0.13.

- Before any session summary or handoff: scan `docs/AI_AGENTS.md` §Output Format for the prescribed format — comply with timing, state, and section structure

- When running tests: never use `-q` — always run with `--tb=long` and capture the full output to a log (`2>&1 | tee .tmp/<run>.log`). Never truncate test/tool output (`Select-Object -Last/-First`, `head`/`tail`) — search the captured log with `rg`/grep instead. See `docs/TESTING.md` §3a.

- Proactively use `git-history_git_wrapup_instructions` at session start (orientation snapshot), mid-session (checkpoint against acceptance criteria), and pre-merge (readiness gate) — not just at the end. See `docs/DEVELOPMENT_PROCESS.md` §0.7 (Session lifecycle — wrap-up protocol).

- Before staging templates/HTML or Python: run the auto-fix hooks on ALL files first (`pre-commit run djlint --all-files` for templates, `uv run ruff format src/` for Python) — these hooks reformat more than the staged set and abort with "Stashed changes conflicted with hook auto-fixes" if staged edits differ. See `docs/AI_AGENT_EXPERIENCE.md` §djLint / §ruff-format.

- If a template change touches any CSS class — a **new** class, a stock class no template used yet, or removing the last usage of a class (the purge strips all three; `btn-outline-success` was purged, #280; `.d-none` on removal, #315) — the committed purged/minified assets must match or CI `assets` fail. The local guard (`uv run pytest tests/test_asset_pipeline.py`) only catches the add direction, not removal, so run `npm run build` and commit both min files for add **or** remove edits; or reuse only classes present in the committed CSS. Nuance + rebase-onto-merged rule: `docs/TOOLING.md` §Purged/minified assets.

- Verify the active branch before committing — `git branch --show-current` must be the intended feature branch, never `current`/`staging`. If work was committed to the wrong branch, recover via `git cherry-pick -n` + `git commit --no-gpg-sign` (see `.tooling.md` §cherry-pick).

- Before creating any PR: include `Closes #<n>` / `References #<n>` per fixed/referenced issue in the body (one per line). See `docs/AI_AGENTS.md` §PR description.

- Always learn, never forget — encode patterns before session ends

## Live metrics

Always query live, never hardcode:

| Metric | Command | Duration |
|--------|---------|----------|
| Test count + xfails | `pytest --tb=long 2>&1 \| tee .tmp/pytest.log` | ~1 min |
| Coverage | `pytest --cov=src --cov-report=term-missing` | ~1 min |
| CI status | `gh run list --repo spbu-se/spbu_se_site --branch current --limit 1 --json conclusion` | ~2s |
| pyright ignores | `basedpyright src/` | ~30s |
| Python file count | `ls src/*.py \| wc -l` | ~1s |
| Template count | `find src/templates -name '*.html' \| wc -l` | ~1s |

Local durations (measured 2026-09-07 on the Linux dev box; the CI `test` job
runs the full suite in ~1.5-2 min). Always query live, never hardcode results.

See `docs/QUALITY_MANAGEMENT.md §6` for interpretation thresholds.

## Quality gates

Three tiers of quality, from local convenience to production gate. Full mechanics in `docs/DEVELOPMENT_PROCESS.md §0.6`; tier rationale in `docs/QUALITY_MANAGEMENT.md §2`.

- **Pre-commit** (fast, ~1s, changed files only): runs on `git commit`, auto-fixes formatting. Not a quality gate — local commits can be imperfect; `git commit --no-verify` is acceptable if a hook genuinely blocks you for a non-formatting reason.
- **Pre-push** (strict, all files, fail-fast): runs on `git push`. Checks in order: actionlint → `uv lock --check` → format + lint (mdformat, ruff format `--check`, ruff check on `src/ tests/`, pylint similarities, vulture, asset-pipeline guard — via `scripts/pre_push_checks.py`) → basedpyright. Failure at any step aborts. This is the real local quality gate.
- **CI** (async, ~10min): pytest runs on CI, not pre-push. See `docs/AI_AGENTS.md` §CI discipline for when to check.
- **Security first** — security outranks features: triage GitHub alerts (Dependabot / code scanning / secret scanning) in a **dedicated PR** (never bundled with a feature or cleanup), and land security cleanup **before** any release. **No open Dependabot PRs** may remain at release time (merge each green one, or get an explicit user waiver). Release gate: `docs/RELEASE_CHECKLIST.md` B4; workflow: `docs/DEVELOPMENT_PROCESS.md §4.6`.

Before every `git push`, verify locally — the pre-push hook is **cross-platform** (runs identically on Linux and PowerShell/Windows): `uv run pre-commit run --all-files --hook-stage pre-push` and fix any failures.

**Never use `git push --no-verify`** unless the user gives a direct, unbiased instruction.
An unbiased instruction states the goal without suggesting the method. Every `--no-verify` must be logged in the retrospective as a process violation.

### Merge to `current`

PRs are squash-merged into `current` via `gh pr merge --admin --squash`. Never push directly to `current`.
CI must be green before merging (see `docs/AI_AGENTS.md` §CI discipline).

- **Post-merge deploy verification** — after any `gh pr merge`, confirm the deploy actually landed: the latest deployment on the upstream repo's `deploy_environment` must point at the merged SHA with `state == success`. Deploys are fire-and-report. Command + incident: `docs/TOOLING.md` §Staging environment.
- **Signed commits only on `current`** — only signed, GitHub-verifiable commits and tags land on `current`: squash-merge is the standard lane (GitHub-signed, auto-verified); the hotfix direct-push lane (§2.2 in `docs/GIT_FLOW.md`) requires `git commit -S` with a GitHub-registered key — never unsigned. After every merge assert verification `true`/`valid` (`docs/TOOLING.md` §Signed-commit verification); an unverified result stops the flow.

### First-time setup

```powershell
uv run pre-commit install --install-hooks --hook-type pre-commit --hook-type pre-push
```

## Testing quirks

- **FTS5 search index in session DB template** — `_seeded_db_path` (seeded) session fixture builds the DB once; FTS5 index lives inside the DB file, so per-test `shutil.copy2` copies it (~ms). No separate index management (Whoosh was replaced by SQLite FTS5 in PR #11).
- **Application factory** — `create_app(config_overrides, start_scheduler)` in `flask_se.py`; module-level `app = create_app()` singleton preserved for wsgi/scripts/tests. `config_overrides` builds test instances without import-time patching.
- **scrypt unsupported on Python 3.13** — conftest.py mocks `check_password_hash` at module level
- **APScheduler gated off in tests** — conftest sets `SE_START_SCHEDULER=0` before importing `flask_se` (replaces the old `scheduler.shutdown()`). Production leaves it unset → jobs run.
- **Login bypass fixture** — `logged_client` injects `session["_user_id"]` instead of POST login (avoids scrypt)
- **e2e browser suite is separate** — top-level `e2e/` (real server, no mocks), excluded from the default `tests` suite; run `uv run pytest e2e -m e2e --no-cov -n 0`. CI runs it only in the path-filtered, browser-cached `e2e` job — never in the `test` job. See `docs/TESTING.md` §3c.
- **CI-cost review** — before adding/expanding a CI job or test tier that materially increases CI time (new always-on job, ~doubling a job's median, or +≳2 min median), state the reasoning and pick a good-enough compromise (budget/path-filter/cache/scope). See `docs/TESTING.md` §3b.

## Environment quirks

- **Main branch**: `current` (not `main`)
- **Git LFS** — `src/static/thesis/**` and `src/static/files/**` are LFS-tracked: a fresh clone needs `git lfs install` (+ `git lfs pull` for pre-LFS clones) or those files check out as pointers. Without it, local demo builds silently lack thesis PDFs/PPTs/PracticesGuide. See README §Setup.
- **Config files** (never committed): `flask_se_secret.conf`, `flask_se_mail.conf`, `flask_se_practice_yandex_secret.conf`, `flask_se_vk_secret.conf`, `flask_se_thesis.conf`
- **SSOT: `pyproject.toml`; the committed `uv.lock` is the deploy lock** — dev, CI, and prod all install with `uv` (`uv sync`; prod uses `uv sync --frozen --no-dev` via `extra/deploy.sh`); there is no `requirements.txt`. Dev tooling lives only in uv's dev group. See `docs/TOOLING.md` §Universal lockfile resolution.
- **Line endings** — `.gitattributes` normalizes all text to LF (`* text=auto eol=lf`), so checkouts are LF on Windows too; mdformat behaves identically locally and in CI
- **GPG keylocker** — if `git config commit.gpgsign` is true, use `git commit --no-gpg-sign` on all branches (only `current` gets signed commits)
- **Config-secret path vs contents** — secrets live in config files, and the code reads their **contents** via `flask_se_config.read_secret_from_file()`. Never treat a config file's *path* as the secret (that was CVE-class bug: `SECRET_KEY` was a path string → forgeable sessions). CSRF is globally enforced (`CSRFProtect`): any new POST form must include `{{ csrf_token() }}`, and new state-changing actions must be POST, not GET
- **Generated/temp files** — all scratch and generated files must live in `.tmp/` (gitignored): session notes, log captures, route-map dumps, release-note drafts. Never leave them at the repo root. See `docs/DOCS.md` §3.
- **Staging** — URL and semantics live in `docs/TOOLING.md` §Staging environment (single source, may change). Staging mirrors `current` via CD webhook; its DB is not guaranteed prod-like; live rate limiters apply. **Never define Flask routes under `/staging/*`** — the deploy host's nginx intercepts that prefix and it never reaches Flask.
- **Local prod-like env** — `init_db` seeds deterministic role accounts (`src/se_seed_data.py`, password `1`, see `docs/ROLE_FEATURE_MATRIX.md`). Optional dev-only toggles (all default-off, never set in prod): `SE_MAIL_DEV_DIR` captures mail as `.eml` files instead of SMTP; `SE_SECRET_KEY` pins the session key across restarts; `SE_DISABLE_RATE_LIMITS=1` lifts login/register throttling for repeated-login suites. Config templates live in `src/configs/*.conf.example` (real `*.conf` files stay gitignored).
- **Local demo (dev-facing feature of this project)** — when the user asks to show/run/demo the site: (1) start the local demo server asynchronously — seed once (`uv run python src/flask_se.py init`), then launch `uv run python src/flask_se.py` in the background (dev toggles for a pleasant demo: `SE_SECRET_KEY`, `SE_MAIL_DEV_DIR=.tmp/mail`, `SE_DISABLE_RATE_LIMITS=1`); (2) open the browser at `http://127.0.0.1:5000` asynchronously via the platform launcher (`xdg-open` on Linux, `Start-Process` on Windows); (3) present the accounts table — email, password `1`, short role description (`docs/ROLE_FEATURE_MATRIX.md`). May double as a pre-PR smoke gate when interactive — never in non-interactive auto-batch mode.

## Process improvement

- **Fix vs design strategy** — fix-only work gets the safe conservative change (+ "we can design a better solution" when relevant); any design discussion offers BOTH a conservative and an architectural (senior-dev) track and recommends one; "simple/fast fix" → conservative only, "smart fix" → architectural (still product-safe, tested, browser-verified). See `docs/AI_AGENTS.md` §Session strategy.
- **UI verification in full-auto batches** — any change touching rendered UI is verified against the local demo via Playwright before merge; warmup fallback when no MCP: ask the user to install `playwright-cli` or set it up via `playwright-cli install --skills`. See `docs/AI_AGENTS.md` §UI verification.
- **MCP & agent tooling** — browser verification uses `playwright-cli` (CLI+skills); deterministic/CI-scheduled work uses a script/CLI, not MCP. MCP selection, security, and token policy + catalog: `docs/MCP.md`. Never commit MCP config.
- **Rules apply by default from the moment they are issued** — a directive from the user is in force immediately, without prompting or confirmation; only an explicit deferral of the application date changes that. When timing is genuinely ambiguous the agent may ask, but the recommended default is **apply ASAP**.
- **Root-cause analysis** — when something goes wrong, fix the root cause, not the symptom (a surface fix repeats). Trace past the surface error to one of: **missing hook** (no trigger/checklist exists — add one), **missing in docs** (knowledge wasn't recorded — write it down), **forgot to search** (add a "check docs" step), **ignored error signal** (tool produced `fatal:` but execution continued — add an "On tool error" hook).
- **Gaps escalate** — 1st occurrence: document (canonical doc); 2nd: automate (CI check or pre-commit hook); 3rd+: tool config (linter rule, structural guard).
- **Safe updates** (when removing/changing documented content) — (1) would removing this change agent behavior? if yes, keep it; (2) is the claim provably wrong? only then delete/correct — verify against executable sources (config, workflow, code); (3) does it enforce a docs/structure contract? keep structural-convention rules even when the wording looks generic. Rationale must never be deleted — relocate it, don't drop it.
- **AGENTS↔docs consistency** — AGENTS lines must be derivable from docs (cue + pointer; why lives in the referenced doc), and every prescriptive doc rule needs an AGENTS retrieval cue at its decision boundary; a fault in either direction is a process fault. Lean + re-audit rules: `docs/DOCS.md` §2a.
