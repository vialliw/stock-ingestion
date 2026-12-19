# OPENCODE.md — Onboarding for external coding agents (Opencode)

You are picking up work on **stock-ingestion**, a project normally run by a
multi-agent Devin workflow (Orchestrator → Executor → Challenger → Critic)
coordinated through a git-committed file blackboard. You are a single agent —
this file tells you how to follow the same practices without the subagents.

`AGENTS.md` is the binding rules file. This document is the practical
onboarding; where they conflict, `AGENTS.md` wins.

---

## 1. Mandatory first step — read the blackboard

Before doing anything, read:

```
devin_blackboard/STATE.md     # canonical project state, per-task summaries, blockers
devin_blackboard/EVENTS.log   # append-only audit trail (read the tail, ~last 50 lines)
devin_blackboard/TASKS.json   # the task DAG — statuses, dependencies, file scope
```

The blackboard is the inter-agent communication channel. Agents never talk to
each other — they read and write these files.

## 2. Mandatory last step — write the blackboard

When you finish a work unit:

1. Append a line to `devin_blackboard/EVENTS.log`:
   `[<ISO-8601 UTC>] [OPENCODE] <what you did> -> <evidence or reason>`
2. Update `devin_blackboard/STATE.md` — extend the task's `## <task-id>`
   section (or add one) with what changed, why, and verification evidence.
3. Commit. Blackboard commits are the durability mechanism.

## 3. How work is organized

All work flows through `devin_blackboard/TASKS.json`. Each task has:
`id`, `title`, `role`, `status` (`todo` → `in_progress` → `done`/`blocked`),
`depends_on`, `input_files`, **`output_files`**, `acceptance_criteria`.

**Scope discipline (hard rule):** you may only edit files listed in the task's
`output_files`, plus the blackboard files themselves. Reviewers audit
`git show --stat` against that list — out-of-scope edits get flagged.

### Task lifecycle — use `scripts/poll_tasks.py`, never ad-hoc

```bash
python scripts/poll_tasks.py --claim <task-id> B      # atomic claim: lock + in_progress + commit
python scripts/poll_tasks.py --verify <task-id>       # run structured ACs -> JSON evidence map
python scripts/poll_tasks.py --done <task-id> B --evidence "<evidence>"
python scripts/poll_tasks.py --blocked <task-id> B --reason "<reason>"
python scripts/poll_tasks.py --clean-stale            # recover locks older than 10 min
```

- `--done` **re-runs the acceptance criteria and refuses to close on
  failure** — you cannot mark done on a red task.
- Every mutating command commits (and may push) the blackboard.
- **⚠ `poll_tasks.py` runs `git add -A`.** It will sweep ANY pre-existing
  uncommitted changes in the worktree into the cycle's commit — this has
  bitten the project twice. Before `--claim`/`--done`: run `git status`,
  ensure the tree is clean except your declared `output_files`, and never
  leave stray files (`nul`, `=`, scratch files) around.

### If the user asks for work with no matching task

- If a matching `todo` task exists → claim it and work it.
- If not → propose the task (id, title, output_files, acceptance_criteria)
  and ask the user to confirm before registering it in `TASKS.json` yourself.
  Copy a recent entry **verbatim** for the schema (`id`, not `task_id`;
  `status: "todo"`, not `"pending"`; include `assigned_to`). Schema drift has
  crashed the poll script before.
- For small ad-hoc fixes the user clearly wants done directly, just do them —
  but still log to EVENTS.log and STATE.md.

### Role separation, adapted for a single agent

The project's quality comes from B (implement) → C (adversarial review) →
D (independent acceptance re-verification). You can't spawn those agents, so
run the passes yourself, in order, honestly:

1. **Implement** — claim the task, edit only `output_files`.
2. **Adversarial self-review** — re-read your diff hunting for false
   positives/negatives, edge cases, vacuous tests (tests that assert
   nothing), and scope creep. Fix findings before proceeding.
3. **Acceptance verification** — run `python scripts/poll_tasks.py --verify
   <id>` fresh and capture real output. Evidence means command output and
   `file:line` citations, not "looks done".

Do **not** restart services, run deploys, or touch the live Flight server —
that's an orchestrator duty. Ask the user first.

## 4. Coding conventions

- **Python 3.10+**. Source in `src/`, tests in `tests/`. Run tests:
  `python -m pytest tests/`
- **Performance hierarchy (enforced):** SQL/DuckDB > vectorized
  (Pandas/NumPy/Polars) > explicit loops.
  - Any `for`/`while` loop MUST carry a `# justified: <reason>` comment on
    the loop line or within 6 lines above it.
  - Exempt without comment: `range()`, `enumerate()`, `zip()`, `.items()`,
    `.values()`, `.keys()`, constant list/tuple literals.
  - **Gate:** `python scripts/check_loops.py --src-dir src` must exit 0
    before any task closes. A git pre-commit hook also blocks unjustified
    loops.
- **Storage:** DuckDB local file is the working store; sync to Cloudflare R2
  **only** when processing is finished — never mid-pipeline.
- **Secrets:** never commit them. R2 creds come from env vars
  (`R2_ACCESS_KEY_ID`, `R2_ENDPOINT_URL`, `R2_SECRET_ACCESS_KEY`).
- **DuckDB is single-writer.** The live DB is served by an Arrow Flight
  service — see `docs/DATA_SERVICE_API.md` and `scripts/dml_client.py`
  before doing anything that writes data.
- Match existing code style: compact, few comments, no gratuitous try/except.
  Look at neighboring files before writing new code. Don't add dependencies
  without checking `requirements.txt` / asking.

## 5. Definition of done

A task is done only when there is **evidence against every acceptance
criterion** — never merely because code runs or tests pass:

- `python scripts/poll_tasks.py --verify <id>` → all pass, exit 0.
- `python scripts/check_loops.py --src-dir src` → exit 0 (required by every
  task's ACs).
- Relevant pytest suites pass; cite counts (e.g. "197 passed in 17.6s").
- Commit scope is clean: `git show --stat` touches only `output_files` +
  blackboard.
- EVENTS.log + STATE.md updated; commit(s) pushed per repo norm.

## 6. Git conventions

- Commit messages are prefixed with a role tag: `[A]` orchestrator,
  `[B]` executor, `[C]` challenger, `[D]` critic. Use **`[OC]`** for your
  commits so the audit trail can tell your work apart, e.g.
  `[OC] F99-T2 done` or `[OC] fix: guard LN on empty series`.
- Stage deliberately (`git add <files>`) — never `git add -A` yourself, and
  remember `poll_tasks.py` does it for you (see §3 warning).
- Don't rewrite history, force-push, or delete branches.

## 7. Windows gotchas (this repo has hit all of these)

- Under Git Bash, `2>nul` creates a literal file named `nul` that later
  breaks `git add -A`. Use `2>/dev/null`.
- Avoid heavy `python -c "..."` quoting (backticks and `>` produce stray
  files). Write helper scripts to `%TEMP%\*.py` instead.
- Check `git status` before finishing — clean up strays like `nul` or `=`.
- Repo path is `B:\projects\stock-ingestion`; prefer forward slashes in
  commands.

## 8. Completion notification (mandatory)

When a request/cycle is finished — all claimed tasks done or a plan ready
for review — notify via toast:

```
powershell -NoProfile -File scripts/notify_done.ps1 -Message "<what finished>"
```

Use the script, not a hand-rolled toast (a plain "PowerShell" AppID is
silently dropped on Windows 11). If it's missing, say so and move on —
notification failure never blocks completion.

## 9. Handoff — document what you did for Devin's awareness (mandatory)

The user switches between Opencode and Devin (the orchestrator). Devin was
**not in your session** — it reconstructs what happened solely from the
blackboard, git history, and docs. Leave a trail it can pick up cold:

- **EVENTS.log, as you go** — one `[OPENCODE]` line per meaningful action
  (claim, each commit, design decision, verification result, blocker), not a
  single summary at the end. Each line should say *what* and *why*.
- **STATE.md per task** — extend the `## <task-id>` section with: what
  changed, why, evidence (commands + outputs), commit SHAs.
- **End-of-session handoff block** — before you stop (or when asked),
  write/update a `## OPENCODE handoff (<date>)` section at the top of
  `devin_blackboard/STATE.md` containing:
  - Done: tasks/commits completed this session, one line each.
  - In flight: anything claimed or half-done — exact status and where it
    stopped.
  - Remaining: what's next, in order.
  - Open questions / blockers / surprises Devin needs to know.
  - Any deviations you made from the protocol, and why.
- **No silent `in_progress`** — if you stop mid-task, either finish it,
  `--blocked` it with a reason, or reset it to `todo` via `--clean-stale`
  semantics so nothing hangs on a dead lock.
- **Commits are part of the record** — `[OC]` tag + a message that explains
  the *why*, so `git log` alone tells the story.

Write it for a reader who knows the project but saw none of your session.

## 10. Repo map

```
src/                    # ingestion + processing source (DuckDB-first)
tests/                  # pytest suite (~2500 tests)
scripts/                # ops: poll_tasks.py, check_loops.py, dashboards,
                        #   run_flight_server.py, dml_client.py, notify_done.ps1
devin_blackboard/       # STATE.md, TASKS.json, EVENTS.log, locks/
docs/                   # DATA_SERVICE_API.md, MULTI_AGENT_WORKFLOW_PLAYBOOK.md,
                        #   INCIDENT_PLAYBOOK.md, tech specs, workflow_idea/role prompts
data/                   # local data files
incidents/              # incident folders (see docs/INCIDENT_PLAYBOOK.md)
```

## 11. Quick checklist for every session

1. Read STATE.md + tail of EVENTS.log + TASKS.json.
2. `git status` clean? Claim task (`--claim`) or propose one to the user.
3. Edit only `output_files`. SQL-first, `# justified:` on any loop.
4. Self-review the diff adversarially.
5. `--verify` all ACs pass; `check_loops.py` exit 0; pytest green.
6. `--done` with real evidence; append EVENTS.log; update STATE.md.
7. Write the handoff block in STATE.md (§9) — leave nothing undocumented.
8. Toast via `scripts/notify_done.ps1`.
