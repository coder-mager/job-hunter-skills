# Changelog

All notable changes to this project are documented in this file. One entry per commit: what
changed, which files, and the rule that made it change — so a future reader can tell a decision
from a preference. The changelog is the only place the reasoning survives, so a commit without an
entry is an incomplete commit.

The format is based on [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html).

**Bump rule.** MAJOR = a skill is added or removed; MINOR = a gate or a workflow is added;
PATCH = text, path or generalisation fixes.

**Entry shape.** One `## [x.y.z] - YYYY-MM-DD` heading per release. Inside a release use only
`Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`, in that order, and omit any that
is empty. The commit hash and the one-line reason go on a line under the heading, never inside it.

**Reading notes.** Releases are in descending version order, which is the sequence that matters;
the date under each heading is the date of that version's commit. The two disagree once: `2.0.0`
(`5cf884f`) carries commit date 2026-12-15, later than its own patches `2.0.1` (`565599e`) and
`2.0.2` (`2b04b02`), both 2026-12-14 — commit dates are recorded as they are, version order is
kept. `1.1` and `2.1` were never released, so their absence is history, not a missing entry. The
release the commit subjects call `v2.4` is `2.4.0` here. This repo carries no git tags, so the
comparison links at the bottom resolve against commit hashes rather than version tags.

## [Unreleased]

_Nothing yet._

## [2.7.0] - 2026-12-23

_Commit on 2026-12-23 — give `resume-ats-optimizer` the script its prose was asking a human to do by eye._

The skill told the reader to compute `Keywords Matched / Total × 100` and audit the format. Both are
mechanical, and both are where a hand-written report quietly goes wrong: `financial reporting` counts
as a hit for `reporting`, `account` counts inside `accounting`, and a hyphenated `Power-BI` is missed
by a naive substring search. Coverage is now computed, and the audit is a real check.

### Added

- `skills/resume-ats-optimizer/scripts/ats_coverage.py` — word-boundary keyword coverage with hyphen
  and slash tolerance, `missing`/`thin` split, mechanical format defects (tables, text boxes, text in
  header/footer, multi-column sections), a text-layer check, and hard blockers (mandatory credential,
  citizenship/clearance, non-English fluency) reported separately from the percentage. `--json` for
  machine use, `--selftest` with 10 cases.
- The script refuses unusable input with exit `2` rather than a number: a missing file, a resume that
  is not `.docx`/`.pdf`, a PDF with no text layer (a scan would score as an empty resume), a `.docx`
  with almost no body text, or an empty keyword list (which scores every resume 0% and 100% at once).

### Changed

- `resume-ats-optimizer/SKILL.md` Step 3 — states that the score is computed by the script, that the
  keyword list is built from the JD and never auto-extracted (auto-extraction produces nouns, so every
  "missing" is a guess), and documents the exit codes and the format-defect list.
- `AGENTS.md` — ownership table now names the script as the owner of the coverage score and format
  audit; the pre-commit list runs its self-check.
- CI — runs `ats_coverage.py --selftest` with the other self-checks.
- `README.md` skills table — describes what the script actually does.

### Fixed

- `ats_coverage.py` imported `fitz`, which emits `FutureWarning` on PyMuPDF ≥ 1.24; it now prefers
  `pymupdf` and falls back to `fitz`, and the short-file failure no longer calls a `.docx` a scanned
  image.

## [2.6.1] - 2026-12-23

_Commit on 2026-12-23 — stop the five skills from describing the same artifact twice, and make every
gate in the render pipeline able to fail._

`score_match.py` existed in two skills with two different bodies, and the copy nothing referenced
carried a duplicate `"years"` key. A reader could follow either and get a different number. Meanwhile
three reference docs named helpers that live outside this repo as though they were local files, and
two gates reported success on output that was never checked. Found by asking which skill owns which
artifact, which is now written down.

### Added

- `AGENTS.md` `## Skill boundaries (one owner per artifact)` — a table naming the single owner of
  the tracker layout, the fit score, the coverage score, the visa gate, the facts file, the render
  pipeline and the Gmail draft path, plus the rule that a duplicate file name in two skills is a bug
  and a referenced-but-absent helper must say so in the same sentence.
- CI (`.github/workflows/checks.yml`, `.github/check_changelog.py`, `.github/check_leak.py`) —
  every script compiles, every JSON template parses, four selftests run, personal identifiers and
  machine paths are scanned, the changelog shape is validated, and the shipped templates must fail
  their placeholder gate.
- `templates/jobhunt/` (`provenance.py`, `bank.py`) and a self-check for `check_local_jargon.py`, so
  the fact-bank gates are exercised rather than asserted.

### Changed

- `job-tracker-sync/references/match-score-threshold.md` — the fit score is now named as the only
  fit score in the repo, with the 8-case self-check count corrected, and `resume-ats-optimizer` is
  explicitly the keyword-coverage score instead, which never writes col N.
- `resume-ats-optimizer/SKILL.md` — `Step 3` says coverage answers "would this JD's search terms
  find my resume", not "should I apply", and forbids writing the number into a tracker row.
- `global-job-hunter-pro` and `local-job-hunter-pro` — the tracking section starts by naming
  `job-tracker-sync` as the owner of tab layout, column letters, ID prefixes and routing, so the
  hunter prose cannot drift from the tracker prose.
- `ats-application-coach-pro/scripts/verify_cover_letter.py` — refuses a non-PDF input (exit 2),
  because a PDF library opened a `.docx` as a junk document and reported a false page count.
- `templates/cv_render.py` and `templates/cover_letter_render.py` — the placeholder gate now reads
  `<w:t>` text and fails the build (exit 1) instead of printing an always-empty list.
- `README.md` `## Prerequisites`, `requirements.txt`, OAuth steps (carried from `2.6.0` work, first
  documented here as one tutorial).

### Removed

- `skills/global-job-hunter-pro/scripts/score_match.py` — duplicate of the tracker's scorer, with
  `"years": 11` declared twice and no Markdown reference anywhere. The tracker copy is the one
  CI runs and the one the threshold doc names.
- Phantom references to `<SCRIPT_DIR>/draft_batch.py` and `apply_engine/channels/gmail` presented as
  if shipped here; both now say they are external, and `templates/single_role_gmail_draft.py` is
  named as the shipped path.

### Fixed

- `ats-application-coach-pro/references/email-channel-drafting.md` — step 7 requires every reply
  that reports a draft id to end with an explicit "open Gmail → Drafts and check `<subject>`"
  reminder, because a draft the user never opens is an application that never happened.
- `docx_create` references — name the `productivity/docx` skill as the source, so an agent stops
  hunting for a file that does not exist in this checkout.

## [2.6.0] - 2026-12-22

_Commit on 2026-12-22 — make the tutorial self-sufficient: prerequisites, dependency file, OAuth
setup, and a local-board list that does not describe one market._

Three gaps stopped a fresh reader: nothing said which Python or which packages the render path
needs, so `ModuleNotFoundError` looked like a broken skill; the credential section named a
`google_client_secret.json` without saying how to obtain one; and the local hunter's board list was
the author's own market spelled out, which both fingerprints the repo and leaves every other reader
with boards they cannot open.

### Added

- `requirements.txt` — split by capability, with a comment naming which step needs which package and
  noting that the screening/scoring/tracker scripts are stdlib only.
- README `## Prerequisites` — the install command, the two import probes that tell you which
  interpreter has what, and the rule that whichever answers `render stack OK` is `<WORD_PYTHON>`.
- README credential section now explains the OAuth Desktop-app setup and lists the two scopes
  actually needed (`spreadsheets`, `gmail.modify`), noting `gmail.send` is unnecessary because
  nothing is sent.

### Changed

- `local-job-hunter-pro` board list replaced with a **selection rule**: pick a nationwide board, a
  specialist board for your discipline, and your government's official portal, and write the list
  into the section once. Keeps one worked example of the shape per group.
- The tracker's public-sector tab placeholder and tab name are now `PUBLIC_SECTOR_GID` /
  `Public Sector & State-Owned` in README and `job-tracker-sync`. The old name was one country's
  civil-service exam, which is a jurisdiction fingerprint and means nothing to any other reader.

## [2.5.1] - 2026-12-22

_Commit on 2026-12-22 — document what a reader can ask for once the skills are installed, and
give agents a rules file._

The install section explained how to copy the files but not what the user gets; the capability
list lived only inside each `SKILL.md`, which a prospective reader has no reason to open. And the
repo's own constraints (no candidate data, changelog mandatory, conventional commits, gates must
be able to fail) were spread across README prose, so an agent asked to patch this repo could break
all four without reading that far.

### Added

- README `## What you can ask for after install` — a request-to-result table in the order an
  application moves (discovery, screening, scoring, sweeping, inbox sync, tailoring, Gmail draft,
  gap analysis, follow-ups), plus the never-list and a first-run checklist.
- `AGENTS.md` — hard rules for agents working on the repo: no candidate data, no personal
  identifiers or machine paths, changelog before commit, conventional subjects, gates that cannot
  fail must not report success, no fabrication, drafts only, nothing hardcoded to one machine. Plus
  the pre-commit check list and the shape of a new skill.

### Changed

- The portability note moved under the install section, where a reader decides whether their agent
  can run the steps, instead of sitting after the capability table.

## [2.5.0] - 2026-12-22

_Commit on 2026-12-22 — ship the fact bank the letter gate imports, and strip the author's setup
out of the files._

The `ats-application-coach-pro` references import `jobhunt.provenance.check` and read
`cv_content.json` / `experience_years.json`, but neither the module nor a template for the banks
was in the tree. A public reader following the skill hit `ModuleNotFoundError` and had no way to
know what a valid bank looks like; the only copies that existed were the author's own, which must
never ship. Same for the interpreter paths and the country-specific vocabulary: they described one
machine and one jurisdiction, and a wrong jurisdiction's vocabulary gates clean text while letting
real jargon through.

### Added

- `cv-content.template.json` — the claim bank shape: header, summary variants, role clusters,
  experience bullets with tags, skill-group lines, education, availability. Every field is a
  placeholder; the rule at the top is that a bullet goes in only if the master CV proves it.
- `experience-years.template.json` — the tenure bank, with the rule that two counts (specialism
  vs field) are written as they are and never blended.
- `skills/ats-application-coach-pro/templates/jobhunt/` — the package the letter generator
  imports: `provenance.py` (a numeric claim must exist in the bank, or the letter does not build),
  `bank.py` (bullets resolved by unique substring, tenure looked up by key, `SystemExit` on 0 or
  >1 hits), and `__init__.py` explaining where to copy it.
- `scripts/check_local_jargon_selftest.py` — four cases: empty vocabulary exits 2, unglossed term
  exits 1, glossed term exits 0, and repo docs are not scanned as outward text.
- `.gitignore` entries for `cv_content.json` and `experience_years.json`, so a filled bank cannot
  be added by `git add -A`.

### Changed

- `scripts/check_local_jargon.py` exits **2** when the vocabulary is empty instead of reporting a
  clean scan. An empty vocabulary gates nothing, so a 0 that reads like a pass is worse than an
  error. `CHANGELOG.md`, `README.md` and `LICENSE` are skipped: a gate that flags its own docs is
  unusable.
- `references/local-jargon.json` ships **empty** (`_empty_by_design`), with the entry shape
  documented. It previously carried three national tax/social-security acronyms, which is a
  jurisdiction fingerprint and not a general example.
- Interpreter paths generalised to `<WORD_PYTHON>`, the token path to `<TOKEN_DIR>/google_token.json`.
  References to the country-specific gate (`check_indonesia_jargon.py`, `indonesian-jargon.md`)
  pointed at files that no longer exist; they now name `check_local_jargon.py` and
  `local-jargon.json`.
- README install step now says how to build `JOBHUNT_DIR`: copy the two templates, copy
  `templates/jobhunt/` into it, or the letter step cannot import the gate.

### Fixed

- `bank.py` self-check counted 12 assertions while running 6, so a failure could not change the
  printed ratio. It now collects named cases and reports the count it actually ran.

## [2.4.2] - 2026-12-22

Commit on 2026-12-22 — repository housekeeping: one changelog format, one commit-message convention.
(A release cannot record its own commit hash without going stale on every amend, so this entry
names the date instead of the hash; the link range below starts at `c56a5b2`.)

One heading style per release had accumulated: `## v2.4.1 — 2026-12-22 — title` next to
`## v2.3 — 2026-12-22 — 62f811e` — commit hashes in some headings and not others, no
`[Unreleased]` section, no `Added` / `Fixed` grouping. A changelog whose shape changes every
entry stops being scannable, and a reader could not answer "what got fixed in this release"
without reading the whole release.

### Changed

- `CHANGELOG.md` restructured to Keep a Changelog 1.1.0: `[Unreleased]` first, one
  `## [x.y.z] - YYYY-MM-DD` heading per release, the fixed category list inside each release,
  commit hash on its own line under the heading, and comparison links at the bottom.
- All existing entries migrated to that shape. Wording of each entry is preserved; only the
  grouping changed. No historical fact was rewritten.
- `README.md` — **Changing this repo** now states the commit-message convention as well as the
  changelog rule: a conventional-commit subject (`feat:`, `fix:`, `docs:`, `refactor:`,
  `test:`, `chore:`), imperative mood, one line under 72 characters, no bare `update`/`fix`.
  The version number and the reason stay in the changelog body, not in the subject.

## [2.4.1] - 2026-12-22

Commit `c56a5b2` — the rule itself, in the README.

`CHANGELOG.md` was added in v2.4 but nothing told a contributor it existed, so the next patch
would silently skip it.

### Changed

- `README.md` gained a **Changing this repo** section: every patch appends an entry before
  commit, and the version bump rule (MAJOR = skill added/removed, MINOR = gate or workflow,
  PATCH = text/path/generalisation).

## [2.4.0] - 2026-12-22

Commit `4fc7005` — `ats-application-coach-pro`: the delivery half.

The three hunter skills already told the assistant to hand off to
`ats-application-coach-pro` (`related_skills`, "then draft the letter"), but the skill was not
shipped. A public reader following the handoff hit a dead reference and lost the whole
application-delivery path: tailoring, rendering, and the Gmail draft channel.

Smoke-tested before commit: all 8 `.py` files compile; `check_local_jargon.py` exits 1 on an
unglossed `XYZ` and 0 on the glossed sentence (see `scripts/check_local_jargon_selftest.py`); `single_role_gmail_draft.py` dry run prints the
four attachments and exits 0.

### Added

- `skills/ats-application-coach-pro/` — 17 files, process only, no candidate data:
  - `SKILL.md` — when to use, the three deliverables, non-negotiable quality standards (dual
    `.docx` export, exactly one page with **no character cap**, two-pass critique, strict claim
    check against the facts file), core content rules, the **work-rights gate** (BARred /
    Partial / Open-unknown, verbatim from the harvester's `visa_gate()` vocabulary so discovery
    and drafting agree), the workflow, the interpreter split, and the gotchas that cost real
    rounds.
  - `references/email-channel-drafting.md` — HR email → Gmail draft: the five-block body, the
    four attachments, `format="full"` read-back with recursive `walk()`, set-equality assertion,
    dedupe-before-create, address discovery (Cloudflare `data-cfemail`, forwarders, `mailto:`
    harvest, mailbox verification), hard rules and pitfalls.
  - `references/letter-generator-python.md` — per-job letter generator: spec JSON, gates, page
    fit, orphan lines, adverts that disqualify.
  - `references/cover-letter-interest-statement.md`, `cover-letter-render-gate.md`,
    `page-fit-and-widows.md`, `spec-letter-fonts-and-tone.md`.
  - `templates/single_role_gmail_draft.py` — dry run by default, `--go` creates the draft,
    stdlib `EmailMessage` fallback when the apply engine is absent, reuses an existing draft for
    the same `To`+`Subject`, never sends.
  - `templates/cover_letter_render.py`, `templates/cv_render.py` — A4 monochrome single-column
    renderers. Content blocks are placeholders; edit them from `candidate-facts.md`.
  - `scripts/` — `verify_cover_letter.py`, `check_forbidden_claims.py`, `last_line_words.py`,
    `docx_to_pdf.py`, `page_count.ps1`, `check_local_jargon.py`, and
    `references/local-jargon.json` (vocabulary file, sample entries).
- `scripts/check_local_jargon.py` (from the private predecessor's country-specific gate) was **generalised, not copied**:
  reads the vocabulary from `local-jargon.json`, so the same gate works for any home
  jurisdiction instead of hardcoding one country's tax acronyms.

### Changed

- Generalisation pass — everything that was a real name, path or account now reads as a
  placeholder: `<NAME>`, `<CV_PDF>`, `<CERTIFICATE_PDF>`, `<LETTERS_DIR>`, `<SCRATCH>`,
  `<WORD_PYTHON>`, `<SCRIPT_DIR>`, `<SKILLS_DIR>`. The gate scan over the whole tree returns zero
  personal hits (only documented example domains such as `@gmail.com` remain in prose).
- `README.md` — five skills (was four), the delivery row added to the table, the
  `local-jargon.json` setup step, and an "Application delivery" bullet under design constraints
  stating that the draft is never sent and why the read-back must be `format="full"` with
  set-equality.

### Fixed

- **A `<…>` placeholder inside a filename literal crashes on Windows.** `"<FULL NAME> - X.docx"`
  is a legal Python string and an illegal path (`WinError 123`). Placeholder names in the
  renderers are plain words now, and the config block says why.
- **`check_local_jargon.py` must be runnable with no args.** A missing vocabulary file exits 2
  with the path it looked for, instead of a `FileNotFoundError`.


## [2.3.0] - 2026-12-22

Commit `62f811e` — keyword visa gate + named-employer gate in `harvest_gate.py`.

### Added

- `visa_gate()` → `open` / `barred` / `silent`, pure regex vocabulary, no model. Red wins over
  green in the same advert; `silent` is never a pass. Vocabulary covers the phrasings a narrow
  regex misses (`eligibility to work in <country>`, `full working rights`, `unrestricted
  eligibility for employment`, `do not apply if you are not authorized to work`, `permanent
  residency within <country> is required`, `does not qualify for certificate of sponsorship`).
- `strip_board_policy()` runs before screening: board chrome ("we don't take CVs or sponsor
  visas") is not the employer's refusal.
- `has_named_employer()` — a hard BLOCKER. `name withheld`, `employer hidden`,
  `Private Advertiser`, `Confidential` cannot be applied to or matched against a reply. A named
  agency still passes: it is a real contact.
- Threshold is env-driven: `TRACKER_MIN_SCORE` (repo default 80).
- `harvest_gate_selftest.py` gained 12 visa cases (open / barred / silent).

Two mistakes worth remembering, both caught by the selftest and fixed here:

- **A regex tuned on one PR phrasing is not a gate.** `permanent residency within New Zealand is
  required` classified as `silent` because the PR vocabulary was missing; the selftest caught it
  only because the case was written from a real advert.
- **`(name withheld — AU client)` reads as named if you match on the first capitalised token.**
  Anchor the pattern on the whole status string.

## [2.2.3] - 2026-12-19

Commit `02e7010` — replace the personal name with the maintainer pseudonym.

### Changed

- `LICENSE` and skill frontmatter carry the pseudonym. A public repo does not need the author's
  legal name to carry an MIT licence.

## [2.2.2] - 2026-12-19

Commit `3f5bc57` — strip remaining personal paths and real row IDs from examples.

### Fixed

- Row IDs are worse than paths: they survive in chat history and get pasted back into a live
  sheet.

## [2.2.1] - 2026-12-19

Commit `286e98c` — generalise worked examples.

### Changed

- No real employers, requisition IDs, markets or city names. The examples must teach the shape of
  a row, not the author's actual pipeline.

## [2.2.0] - 2026-12-19

Commit `ac170d2` — bounded email ladder, sweep ledger, mailbox cache, safe append + canonical
values, ATS recipes.

### Added

- Bounded email ladder (max two follow-ups, drafts only).
- Sweep ledger — one SQLite table, `seen(url PK)`, so a URL is fetched once ever and the report is
  a funnel per source.
- Local mailbox cache → SQL instead of live API bursts.
- `safe_append.py` + `canonical_values.py`: append-only, read-back verified, status vocabulary
  validated against the column's existing values.
- Employer ATS recipes: keyless JSON endpoint shapes (Workday CxS, Oracle Recruiting Cloud,
  Eightfold, SuccessFactors, Greenhouse/Lever/Ashby/BambooHR).

## [2.0.2] - 2026-12-14

Commit `2b04b02` — git-ignore candidate-facts, dead links, orphan references, portability.

### Changed

- `## Tool portability` section and the handoff block. The portability section exists because two
  recipes use agent-specific tools and a reader on another agent should not discover that by
  failing.

### Fixed

- `candidate-facts.md` is git-ignored.
- Dead links and orphan references reattached.

## [2.0.1] - 2026-12-14

Commit `565599e` — email apply channel, append-without-GO, credential failure modes.

### Added

- Email apply channel.
- Append-without-GO behaviour.

### Changed

- The two credential failures are split apart: `ModuleNotFoundError: No module named 'google'` is
  the wrong interpreter; `NOT_AUTHENTICATED` / `invalid_grant` is a token needing re-consent. Only
  the second justifies falling back to a local `.xlsx`.
- Section cleanup.

## [2.0.0] - 2026-12-15

Commit `5cf884f` — tracker and ATS skills added.

### Added

- `job-tracker-sync` and `resume-ats-optimizer`, with measured process lessons ported from the
  ahead-of-upstream fork. Tracker rules that came out of real breakage: stable IDs, dedupe on two
  keys, preserved status history, drift recovery.

## [1.0.0] - 2026-12-11

Commit `3ae4f38` — initial skills.

### Added

- `global-job-hunter-pro` and `local-job-hunter-pro`, generalised, with the
  `candidate-facts.template.md` design rule: the skill files carry process, the user's file
  carries data.

[Unreleased]: ../../commits/main
[2.7.0]: ../../compare/219f5ec...HEAD
[2.6.1]: ../../compare/34fef4d...219f5ec
[2.6.0]: ../../compare/a3c342f...34fef4d
[2.5.1]: ../../compare/f498034...a3c342f
[2.5.0]: ../../compare/bd6143b...f498034
[2.4.2]: ../../compare/c56a5b2...bd6143b
[2.4.1]: ../../compare/4fc7005...c56a5b2
[2.4.0]: ../../compare/62f811e...4fc7005
[2.3.0]: ../../compare/02e7010...62f811e
[2.2.3]: ../../compare/3f5bc57...02e7010
[2.2.2]: ../../compare/286e98c...3f5bc57
[2.2.1]: ../../compare/ac170d2...286e98c
[2.2.0]: ../../compare/2b04b02...ac170d2
[2.0.2]: ../../compare/565599e...2b04b02
[2.0.1]: ../../compare/5cf884f...565599e
[2.0.0]: ../../compare/3ae4f38...5cf884f
[1.0.0]: ../../commit/3ae4f38