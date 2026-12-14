# HOLD list & templates

## HOLD catalogue (default high-risk paths)

The detector ships with these built in; project specifics belong in
your declared `hold` notes. Paths matching any row need named approval
before editing — even inside an otherwise-declared scope glob.

| Category | Path patterns | Why it's HOLD |
|---|---|---|
| DB schema | `migrations/`, `*/migrations/*`, `*.sql` (DDL), `schema.prisma`, `schema.rb`, `models/` entity definitions | Irreversible, affects all environments, breaks running deploys |
| Auth | `**/auth/**`, `*session*`, `*permission*`, `*middleware*` (auth), token/password code | A "small fix" here is a security incident or a lockout |
| Secrets | `.env*`, `*.pem`, `*.key`, `*secret*`, `*credential*`, `secrets/` | Leakage and rotation costs; never edited casually |
| Deploy/CI | `.github/workflows/`, `.gitlab-ci.yml`, `Dockerfile*`, `*.tf`, `*.tfvars`, `k8s/`, `helm/` | Breaks everyone's pipeline or production |
| Dependencies | `package.json` scripts, `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `requirements*.txt`, `go.mod/sum`, `Cargo.toml/lock` | Supply-chain + reproducibility blast radius |
| Money/irreversible | `*payment*`, `*billing*`, `*refund*`, delete/purge code paths, `prod*` config | Financial/data loss, no undo |

Generated/lock files inside scope are still reported by the detector
(exit 2 at minimum) — generated churn hides real changes in review.

## Scope declaration template (fill before first edit)

```text
TASK: <one line, verbatim-ish from user>
SCOPE: <exact files/globs I will edit>
  e.g. lib/refunds/service.ts, lib/refunds/service.test.ts
MECHANICAL CONSEQUENCES: <callers/types/fixtures this change forces>
OUT (will NOT touch, will only report): <adjacent temptations>
HOLD CHECK: <any HOLD paths this could reach? name them or "none">
```

## HOLD approval request template (stop, send this, wait)

```text
HOLD: this fix needs to touch <path> — <category: DB migration>
Why required: <one or two lines: the task cannot complete without it because…>
What changes: <the concrete edit, e.g. "add nullable column email_verified_at">
Risk if wrong: <deploy break / data loss / lockout — be specific>
Alternatives without HOLD: <none / awkward-but-safe option>
Approve editing <path>? (Reply with the path to approve it explicitly.)
```

A general "go ahead" to the *task* does not approve the HOLD item.
Approval must name the path. After approval, summary line:
`HOLD-approved: <path> ("<user's words>")`.

## Scope-expansion one-liner (rule 3, mid-task)

```text
Scope expansion: adding <path> to SCOPE — <why mechanically required:
its caller/type/fixture breaks without it>. Continuing.
```

If you need more than one such line, stop and re-declare the whole
scope out loud instead of accumulating expansions silently.
