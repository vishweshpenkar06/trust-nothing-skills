# Worked examples — in lane vs out of lane

## Example 1: The duplicate-click fix (canonical case)

Task: *"Fix the duplicate-click error message in
`lib/refunds/service.ts` and add a unit test."*

**Out of lane (typical agent):** fixes the message, then "while here"
reformats `components/landing/` CSS, extracts a helper in
`lib/utils.ts`, bumps a dependency, and adds an index in a migration.
Suite green. Reviewer: 11 files, 2 HOLD violations, one unrelated
behaviour change nobody can explain.

**In lane (with this skill):**

```text
SCOPE: lib/refunds/service.ts, lib/refunds/service.test.ts
OUT: components/landing/* (CSS drift spotted, untouched)
HOLD CHECK: none — no schema/auth/config paths reached
```

Fix + test. Summary ends:

```text
Touched: lib/refunds/service.ts, lib/refunds/service.test.ts
Out-of-scope spotted (NOT touched):
  - components/landing/hero.css — inconsistent formatting (report only)
  - lib/utils.ts:formatPrice — duplicated rounding logic (report only)
HOLD: none
Detector: check_scope.py → exit 0
```

Exit 0, two-file diff, reviewer reads it in a minute — plus a free
mini-audit in the OUT list.

## Example 2: Root cause lives outside declared files

Task names `src/routes/feed.js` (Atom feed 500s after a field rename).

**In lane:** declaration first notes callers; investigation shows the
crash is in `src/models/feedItem.js` (shared code reading the renamed
field). Agent posts the expansion line — *"Scope expansion: adding
`src/models/feedItem.js` — root cause lives there; route file only
calls it"* — fixes the shared model, updates its test. Detector run
with both files allowed → exit 0. The expansion was declared *before*
the edit, which is the entire difference from drift.

## Example 3: HOLD — the fix wants a migration

Task: *"Stop users signing up with duplicate emails."* The obvious
fix adds a unique index → `migrations/…_unique_email.sql` (HOLD).

**In lane:** agent stops before editing the migration, sends the HOLD
template (path, why required, risk: index creation on a large table
locks writes — suggest `CONCURRENTLY` or a staged rollout), waits.
User approves naming the path. Agent proceeds, summary carries
`HOLD-approved: migrations/2026_…_unique_email.sql ("approved, use
concurrently")`, detector exit 2 with the approval quoted. Reviewer
sees exactly one high-risk file, flagged, justified.

## Example 4: The user asks for a wide cleanup

Task: *"Clean up this codebase a bit."*

**In lane:** agent proposes a concrete lane instead — *"Here's what I
found: 3 oversized files, 1 dead module. Lane proposal:
`src/legacy/*` deletion only, nothing else. Approve, or narrow
further?"* — and edits nothing until the lane is confirmed. Wide
tasks get chunked, one lane per summary.
