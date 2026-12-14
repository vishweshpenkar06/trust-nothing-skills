# Replace-vs-patch examples

## 1. The cache that became three layers

Wrong: cart totals stale because cached. Patch path: invalidation
hooks + TTL flags + legacy bypass = 3 new concepts, bug still lurking
in invalidation ordering. Replace path: delete cache (measured fine),
one code path. Diff −64/+2. Lesson: if the "fix" needs the word
"legacy" in your new identifiers, you're patching.

## 2. Legitimate compat (published API)

A v1 HTTP endpoint with external clients: keep `/v1` route, add
`Deprecation` header + sunset date_comment `// sunset: 2026-12-01,
remove with v3`. Detector flags it (exit 2) — summary answers with
contract + date. The finding did its job: forced the justification
into the record.

## 3. Persisted-data migration (dated reader)

Old config files use `timeout_ms`; new canonical key `timeout`.
Reader: accept both, write only new, warn once. Comment carries
removal trigger: `// remove old-key reader after 2027-01-01 or when
telemetry shows <1% legacy reads`. Compat with an expiry is a
migration; compat without one is litter.

## 4. The wrapper tell

```python
def format_price(v):          # added
    # compatibility shim for old callers
    return legacy_format_price(v)   # the thing it "fixed"
```

One delegation, no new behaviour: delete the wrapper, repoint
callers (stay-in-lane scope), done.

## Detector limits

Heuristic word patterns: catches the vocabulary of shimming, not
every shim (a wrapper named `adapter_v2` with no keywords slips by)
and flags honest dated compat (by design — justify it). Human/agent
judgement in review remains the backstop.
