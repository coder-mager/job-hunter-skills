# AGENTS.md

Instructions for any AI agent working **on this repo**. For installing and using the skills,
read `README.md`. For the why behind a change, read `CHANGELOG.md`.

## Hard rules

1. **No candidate data ever enters this repo.** The skill files hold process, never facts. A
   filled `references/candidate-facts.md`, `cv_content.json`, `experience_years.json`, a real
   token, an OAuth client secret, `.env`, an export `.csv`/`.xlsx` — all git-ignored, all
   forbidden in a commit. If one lands: `git rm --cached`, then treat it as public forever.
2. **No personal identifiers.** Names, phone numbers, emails, machine-specific paths
   (a drive-letter interpreter path), profile directories, and one country's tax/statutory acronyms (unexplained
   jurisdiction vocabulary) do not belong in reference text. Use `<WORD_PYTHON>`, `<TOKEN_DIR>`,
   `<CV_PDF>`, `<CERTIFICATE_PDF>`, `<LETTERS_DIR>`, `<SKILLS_DIR>`, `<SPREADSHEET_ID>`.
   A gate that only works for one jurisdiction is a leak, not a feature.
3. **Every patch gets a changelog entry before it is committed.** Version bump per the header of
   `CHANGELOG.md`: adding/removing a skill = MAJOR, a new gate or workflow = MINOR, text/path/
   generalisation fixes = PATCH. The changelog is where the reasoning survives.
4. **Commit subjects are conventional, imperative, one line, under 72 chars:**
   `<type>(<scope>): <what changed>`. Types `feat`, `fix`, `docs`, `refactor`, `test`, `chore`.
   A bare `update`/`fix` is not a message; a version number does not go in the subject.
5. **Claim gates stay honest.** A check that cannot fail must not report success:
   an empty vocabulary exits 2, an ambiguous fact-bank lookup raises, a letter never attaches a
   file that was not written. Never widen a gate's inputs to make a failing case pass.
6. **No fabrication.** Never invent a listing, an HR address, a job ID, a CV bullet or a metric.
   A status string such as `Not published — apply via ATS` is a valid fill; a guess is not.
7. **Drafts only, never sends.** The Gmail path creates drafts and the user sends.
8. **Nothing hardcodes one machine.** Read paths, sheet IDs and tokens from the environment or the
   CONFIG block in the template.

## Before you commit

Run the checks CI runs:

```bash
# every script parses
git ls-files -co --exclude-standard "*.py" | while read f; do python -m py_compile "$f" || echo "FAIL $f"; done

# every JSON template parses
for f in *.json skills/*/references/*.json; do python -c "import json,sys;json.load(open(sys.argv[1],encoding='utf8'))" "$f"; done

# selftests must print an OK count, not a silent pass
cd skills/ats-application-coach-pro/templates && python -m jobhunt.provenance && python -m jobhunt.bank
cd ../../.. && python skills/ats-application-coach-pro/scripts/check_local_jargon_selftest.py
python skills/job-tracker-sync/scripts/harvest_gate_selftest.py
python skills/job-tracker-sync/scripts/score_match.py
python skills/job-tracker-sync/scripts/canonical_values.py
python skills/job-tracker-sync/scripts/safe_append.py --selfcheck
python skills/resume-ats-optimizer/scripts/ats_coverage.py --selftest
python scripts/chain_selftest.py

# leak scan — the patterns live in one file, .github/check_leak.py
python .github/check_leak.py --selftest
python .github/check_leak.py

# changelog shape + skill versions agree with the newest release
python .github/check_changelog.py
python .github/check_versions.py
```

CI runs the same list on every push and pull request (`.github/workflows/checks.yml`), so a gate
that stops working is a red X rather than something a reviewer has to remember.

## The chain (what calls what)

Five skills, one path. Each step produces an artifact the next step consumes, and the step that
owns the artifact is the step that writes it.

```
1 DISCOVER  job-tracker-sync/scripts/harvest_gate.py   → gated rows: PASS / CAUTION / BLOCKER / DEAD
            global-job-hunter-pro or local-job-hunter-pro supplies the raw sweep
2 SCORE     job-tracker-sync/scripts/score_match.py    → five axes, pct, col N + col V provenance
3 CHECK     resume-ats-optimizer/scripts/ats_coverage.py → coverage %, format defects, hard blockers
4 TAILOR    ats-application-coach-pro                  → CV .docx/.pdf, letter, Gmail draft
5 TRACK     job-tracker-sync/scripts/safe_append.py    → rows at the bottom, read back and verified
```

Nothing skips a step, and no step re-implements another's artifact.

- **Step 1 owns the verdict.** A row that has not been through `harvest_gate.py` is not a candidate,
  and its status in the tracker is `Not gated`, not `Not Applied`.
- **Step 2 owns the fit number; step 3 owns the coverage number.** They answer different questions
  and never write each other's column. A role can be 96% fit and 40% keyword coverage at once.
- **Step 4 does not decide whether to apply.** It receives a row that already passed 1–3.
- **Step 5 is the only writer.** Whoever computed a row hands it to `safe_append.py`, which resolves
  the header, numbers the ID and reads the write back. No skill writes cells directly.

`scripts/chain_selftest.py` runs an end-to-end synthetic row through all five steps without a
network call, a credential or a sheet. It is the check that the contracts between skills still hold
— every other test in this repo checks one skill in isolation.

## Skill boundaries (one owner per artifact)

Five skills ship here and three of them describe the same tracker. Overlapping prose is how two
files start disagreeing — `score_match.py` once existed in two skills with two different bodies.
Each artifact has exactly one owner; the other skills point at it instead of restating it.

| Artifact | Owner | Everyone else |
|---|---|---|
| Tracker tab layout, column letters, ID prefixes (`LOC-`/`JOB-`), routing rule | `job-tracker-sync` | link to `job-tracker-sync`, never restate a column letter |
| The job-fit score (5 dimensions, col N) | `job-tracker-sync` `scripts/score_match.py` | the hunters state the rubric in plain words; the number comes from the script |
| Keyword-coverage score (resume vs one JD) and the format audit | `resume-ats-optimizer` `scripts/ats_coverage.py` | never writes col N, never called a pass/fail gate |
| `visa_gate()` and the discovery gate | `job-tracker-sync` `scripts/harvest_gate.py` | the hunters and the coach call it; they do not reimplement the vocabulary |
| Candidate facts (`candidate-facts.md`) | `ats-application-coach-pro`, one filled copy only | the hunters read that path; no skill keeps a second copy |
| CV/letter render and the delivery gates | `ats-application-coach-pro` | — |
| Gmail draft creation | `ats-application-coach-pro` `templates/single_role_gmail_draft.py` | — |

**A duplicate file name in two skills is a bug, not a convenience.** If a script is needed by two
skills, keep one copy and make the second reference the first — two copies drift, and the copy that
nobody references is the one that silently keeps the old behaviour.

**Referenced-but-absent is a bug too.** A reference doc may describe a helper that lives outside
this repo (`docx_create.py` from `productivity/docx`, an `apply_engine` package) only if it says so
in the same sentence. A path that reads like a local file and is not one sends the agent hunting.

## Adding a skill

- Directory: `skills/<name>/SKILL.md` with YAML frontmatter (`name`, `description`, `author`).
- Supporting material goes in `references/` (prose and vocabulary), `scripts/` (runnable, with a
  `--help`-level docstring and a self-check where the logic is non-trivial), `templates/`
  (placeholders only, no filled example).
- If the skill ships a script, say in `SKILL.md` which interpreter it needs and what the failure
  looks like when the wrong one is used.
- Bump MAJOR, add the changelog entry, and add the row to the skills table in `README.md`.