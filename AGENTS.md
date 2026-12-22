# AGENTS.md

Instructions for any AI agent working **on this repo**. For installing and using the skills,
read `README.md`. For the why behind a change, read `CHANGELOG.md`.

## Hard rules

1. **No candidate data ever enters this repo.** The skill files hold process, never facts. A
   filled `references/candidate-facts.md`, `cv_content.json`, `experience_years.json`, a real
   token, an OAuth client secret, `.env`, an export `.csv`/`.xlsx` — all git-ignored, all
   forbidden in a commit. If one lands: `git rm --cached`, then treat it as public forever.
2. **No personal identifiers.** Names, phone numbers, emails, machine-specific paths
   (`C:\Python3xx\...`), profile directories, and one country's tax/statutory acronyms (unexplained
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

Run the checks the CI-less repo relies on:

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

# leak scan
grep -rilE "<your real name>|<your email>|<your employer>|C:\\\\Python3" . --exclude-dir=.git
```

Then diff the staged tree for the same patterns before pushing: `git diff --cached | grep -nE ...`.

## Adding a skill

- Directory: `skills/<name>/SKILL.md` with YAML frontmatter (`name`, `description`, `author`).
- Supporting material goes in `references/` (prose and vocabulary), `scripts/` (runnable, with a
  `--help`-level docstring and a self-check where the logic is non-trivial), `templates/`
  (placeholders only, no filled example).
- If the skill ships a script, say in `SKILL.md` which interpreter it needs and what the failure
  looks like when the wrong one is used.
- Bump MAJOR, add the changelog entry, and add the row to the skills table in `README.md`.
