# AI Build Guide (OpenCode, multiple models)

This project will be built by multiple AI models through OpenCode. This guide makes that safe and consistent.

## Core principle
**The repo is the source of truth, not the chat.** Every model must read repo state before acting and leave state in files/tests/traceability.

## Before any model starts a task
1. Read `AGENTS.md`.
2. Read `docs/DECISIONS.md` and `docs/BUILD-PLAN.md`.
3. Read the relevant rows in `docs/TRACEABILITY.md`.
4. Inspect existing code for the module (`apps/<module>/`, `templates/<module>/`, `tests/`).
5. Run `python manage.py check` (and relevant tests) to know baseline.

## Task sizing (important for model handoffs)
Give each model ONE slice, not "build the whole project".
Good slice examples:
- "Implement M1 registration + login + logout with tests (UC-01,02; M1-SR01,02)."
- "Add document upload validation and encrypted storage for M4 (UC-17; M4-SRxx)."
- "Add IDOR tests for locker/document access."

Bad slice: "Build all modules" / "finish the app".

## Standard handoff prompt template
Use this when asking a model to work:

```text
Read AGENTS.md, docs/DECISIONS.md, docs/BUILD-PLAN.md, docs/TRACEABILITY.md.
Task: <one slice>.
Scope: <files/modules allowed>.
Requirements: <UC/FR/SR/MC IDs>.
Constraints: do not break existing behavior; keep UI web-first modern (dark default, light supported); enforce object-level authz.
Done when: code + tests pass + traceability updated.
First inspect relevant code, then implement, then run checks/tests, then report.
```

## After each slice (must)
- `python manage.py check`
- `pytest` (at least affected tests)
- Update `docs/TRACEABILITY.md` (status, files, test, notes)
- Summarize: what changed, what was tested, risks/assumptions

## Handling model differences
- Different models may style code differently — follow existing project patterns over personal preference.
- If a model suggests changing locked stack/structure, stop and follow `docs/DECISIONS.md`.
- If a model generates insecure code (no authz, raw SQL, unsafe upload, disabled CSRF) — reject and fix.
- Prefer Django built-ins; be suspicious of unnecessary dependencies.

## Context to preserve across sessions/models
Keep these updated so the next model has context:
- `docs/TRACEABILITY.md` — what is done/missing
- `docs/DECISIONS.md` — locked choices
- `docs/BUILD-PLAN.md` — phase status (mark phases done)
- commit messages — what/why

## Security review prompt (use periodically)
```text
Review apps/<module> for IDOR/object-level authz, CSRF, upload validation, token/link expiry, secret leakage, and missing audit logs.
Map findings to D2 misuse cases / D1 SRs. Fix confirmed issues and add tests.
```

## D1 update rule
D1 may change. When it does:
- update `docs/TRACEABILITY.md` rows first
- only then change code/tests
- do not silently drift from requirements
