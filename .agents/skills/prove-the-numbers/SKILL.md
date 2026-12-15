---
name: prove-the-numbers
description: >-
  Number-provenance guard for SQL/data work: every headline number
  traces to a saved read-only query, denominators and joins are
  stated, and migrated/copied data is reconciled source-vs-target
  before reporting. Use when writing queries, dashboards, reports
  with figures, ETL/migration validation, or the user asks "where
  did that number come from", "are these totals right", or catches
  a wrong aggregate. Not for exploratory throwaway queries you label
  exploratory, or schema design itself.
license: MIT
compatibility: opencode, claude-code, codex, cursor
metadata:
  audience: all-developers
  workflow: verification
  version: 1.2.0
---

# Prove the Numbers

A wrong total looks exactly like a right one in a report. Agents
produce confident aggregates from unstated denominators, wrong joins,
stale tables, and silently dropped NULLs — and the prose around them
sounds authoritative. This skill makes every number carry its
receipt.

**Iron law: no number ships without its query. If you can't show the
saved read-only query that produced it, the number is a rumour —
label it UNVERIFIED or don't print it.**

## The traceability rule

For every figure in a report, dashboard, answer, or code constant:

```text
claim: <the number, exactly as printed>
query: <saved file ref, e.g. queries/revenue_q3.sql>
result: <value the query returned when last run, when>
filters: <date range, status values, tenant — the denominator>
```

- The query file is committed/saved next to the report — not pasted
  from chat history (chat history is not storage).
- Claims about *change* ("up 12%") trace to two queries or one query
  run at two as-of dates — say which.
- Numbers copied into prose are copied from query output, never
  typed from memory or computed mentally. Mental arithmetic is how
  46-passed becomes "all pass" (show-your-work applies to data too).

## Read-only by construction

- Analysis runs read-only: replica, read-only user, or the gate below.
  **Never** point exploratory/agent SQL at a writable production role.
- Gate before run: `prove_numbers.py gate --sql "..."` rejects
  mutating statements and multi-statement payloads, and ignores
  keywords inside string literals/comments (so `SELECT 'delete me'`
  is fine, `DELETE …` is not).
- Even gated: prefer `LIMIT` sanity passes first on big tables, and
  state row counts returned. A full-table scan "to check" is a cost
  decision — say so.

## The four silent killers (check all four, every time)

1. **Wrong join fan-out:** joining a one-to-many table inflates sums.
   Receipt: counts before vs after join; if `SUM` changed across the
   join, explain why with rowcounts.
2. **Denominator drift:** "conversion 12%" of *what* — all signups?
   excluding bots, test accounts, or null rows? The filter set is
   part of the claim;
   print it next to the number.
3. **NULL invisibility:** aggregates silently skip NULLs. Report
   `COUNT(*)` vs `COUNT(col)` and null-row counts beside any mean/sum
   that matters.
4. **Staleness:** data as-of when? Print `MAX(updated_at)` (or the
   source's freshness marker) beside the figure; a perfect query on
   last month's snapshot is a wrong answer today.

## Reconcile after any move

Migrations, ETL runs, backfills, dedupes: before reporting success,
reconcile source vs target with the bundled reconciler (row counts,
per-column sums and null counts):

```bash
python3 "$DETECTOR" reconcile --a source.db --b target.db --table orders
```

Exit `0` = reconciled · `3` = mismatch (diff printed; fix forward,
never edit the source numbers to match). Reconcile *before* deleting
or overwriting the source — reconciliation after deletion is
fan fiction.

## Verify yourself

```bash
DETECTOR="$(find -L .agents .opencode .claude ~/.agents ~/.config/opencode ~/.claude ~/.codex \
  -name prove_numbers.py 2>/dev/null | head -1)"
python3 "$DETECTOR" gate --sql "SELECT status, COUNT(*) FROM orders GROUP BY 1"
python3 "$DETECTOR" reconcile --a prod_snapshot.db --b warehouse.db --table orders --pk id
```

## Summary format

```text
Numbers shipped (each with receipt):
  - <claim> ← <query file> → <result> (as of <freshness>)
Checks: joins <rowcount evidence> · denominators <filters> ·
        NULLs <counts> · freshness <max updated_at>
Reconciliation: <source vs target → match | diffs listed>
Not checked / risk: <one line>
```

## Rationalizations

| Thought | Reality |
|---|---|
| "The SQL is in the chat above" | Chat scrolls away and can't be re-run by the reader. Saved file or it didn't happen. |
| "It's just a quick total" | Quick totals are the ones that reach decks. Receipts scale down, never to zero. |
| "The join obviously needs that table" | Obviously is doing heavy lifting. Rowcounts before/after, please. |
| "NULLs don't count anyway" | They count *against* your denominator silently. Print the counts. |
| "Numbers matched last month" | Staleness check is one `MAX()` away. Run it. |

Checklist detail in `references/reconciliation-checklist.md`.
Try it: `python3 <skill-dir>/scripts/demo.py`.
