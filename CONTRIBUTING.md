# Contributing a skill to this pack

Every skill here ships the same way. If yours lacks any piece, it
isn't ready — the pack validator and CI will say so.

## Structure (copy an existing skill folder)

```text
.agents/skills/<your-skill>/
├── SKILL.md            # name == folder; description with triggers + boundaries;
│                       # body <500 lines; summary format; rationalizations table
├── scripts/
│   ├── <detector>.py   # stdlib-only, deterministic, exit-code documented
│   └── demo.py         # 60-second runnable demo on a throwaway temp dir
├── references/         # templates / catalogues the body links to
├── evals/README.md     # 4-8 paired pressure scenarios with fail signals
└── tests/
    └── test_<detector>.py   # stdlib unittest, runnable as `python3 <file>`
```

## The bar

1. **Real pain, evidenced.** Name the complaint (issue/thread/post)
   your skill answers. Invented pains produce unused skills.
2. **Not already covered.** Search the pack + skills.sh/GitHub for the
   job; if a popular skill owns it, differentiate or don't submit.
   Check name collisions too.
3. **Prose for judgement, code for checks.** Anything deterministic
   (diff patterns, counts, hashes) belongs in a script with exit
   codes, not in adjectives. Anything judgement (intent, contracts)
   stays prose with an explicit decision procedure.
4. **Honest limits.** Every detector documents what it cannot catch
   (see each skill's references). No fake completeness.
5. **Demo or it didn't happen.** `demo.py` must run in a temp dir,
   touch nothing real, and print expected-vs-actual exits.

## Before opening a PR

```bash
python3 scripts/validate_skills.py --run-tests   # must ALL PASS
python3 .agents/skills/<your-skill>/scripts/demo.py
```

Then: README table row, CHANGELOG entry (your skill, version 1.0.0),
global symlink not required for reviewers (they restart their agent).

## Style

- SKILL.md bodies are imperative and short (ponytail-length is the
  target, not the ceiling); details go to `references/`.
- Descriptions front-load trigger keywords and include "Not for…"
  boundaries — routing quality is the #1 skill defect in the wild.
- No network calls in detectors (vet-the-skill is the only skill
  whose *job* is scanning; even it stays offline).
- No AI co-author trailers in commits.
