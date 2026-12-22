# Changelog

Every patch to this repo appends an entry here. Newest first. One entry per commit:
what changed, which files, and the rule that made it change (so a future reader can
tell a decision from a preference).

Versions follow `vMAJOR.MINOR.PATCH`: MAJOR = a skill added or removed,
MINOR = a gate or workflow added, PATCH = text, path or generalisation fixes.

---

## v2.4.1 — 2026-12-22 — the rule itself, in the README

`CHANGELOG.md` was added in v2.4 but nothing told a contributor it existed, so the next patch
would silently skip it. README gained a **Changing this repo** section: every patch appends an
entry before commit, and the version bump rule (MAJOR = skill added/removed, MINOR = gate or
workflow, PATCH = text/path/generalisation).

---

## v2.4 — 2026-12-22 — `ats-application-coach-pro`: the delivery half

The three hunter skills already told the assistant to hand off to
`ats-application-coach-pro` (`related_skills`, "then draft the letter"), but the skill was
not shipped. A public reader following the handoff hit a dead reference and lost the whole
application-delivery path: tailoring, rendering, and the Gmail draft channel.

Added `skills/ats-application-coach-pro/` — 17 files, process only, no candidate data:

- `SKILL.md` — when to use, the three deliverables, non-negotiable quality standards
  (dual `.docx` export, exactly one page with **no character cap**, two-pass critique,
  strict claim check against the facts file), core content rules, the
  **work-rights gate** (BARred / Partial / Open-unknown, verbatim from the harvester's
  `visa_gate()` vocabulary so discovery and drafting agree), the workflow, the
  interpreter split, and the gotchas that cost real rounds.
- `references/email-channel-drafting.md` — HR email → Gmail draft: the five-block body,
  the four attachments, `format="full"` read-back with recursive `walk()`, set-equality
  assertion, dedupe-before-create, address discovery (Cloudflare `data-cfemail`,
  forwarders, `mailto:` harvest, mailbox verification), hard rules and pitfalls.
- `references/letter-generator-python.md` — per-job letter generator: spec JSON, gates,
  page fit, orphan lines, adverts that disqualify.
- `references/cover-letter-interest-statement.md`, `cover-letter-render-gate.md`,
  `page-fit-and-widows.md`, `spec-letter-fonts-and-tone.md`.
- `templates/single_role_gmail_draft.py` — dry run by default, `--go` creates the draft,
  stdlib `EmailMessage` fallback when the apply engine is absent, reuses an existing
  draft for the same `To`+`Subject`, never sends.
- `templates/cover_letter_render.py`, `templates/cv_render.py` — A4 monochrome
  single-column renderers. Content blocks are placeholders; edit them from
  `candidate-facts.md`.
- `scripts/` — `verify_cover_letter.py`, `check_forbidden_claims.py`,
  `last_line_words.py`, `docx_to_pdf.py`, `page_count.ps1`, `check_local_jargon.py`,
  and `references/local-jargon.json` (vocabulary file, sample entries).
- `scripts/check_indonesia_jargon.py` was **generalised, not copied**:
  `check_local_jargon.py` reads the vocabulary from `local-jargon.json`, so the same gate
  works for any home jurisdiction instead of hardcoding one country's tax acronyms.

Generalisation pass — everything that was a real name, path or account now reads as a
placeholder: `<NAME>`, `<CV_PDF>`, `<CERTIFICATE_PDF>`, `<LETTERS_DIR>`, `<SCRATCH>`,
`<WORD_PYTHON>`, `<SCRIPT_DIR>`, `<SKILLS_DIR>`. The gate scan over the whole tree returns
zero personal hits (only documented example domains such as `@gmail.com` remain in prose).

Also fixed while porting:

- **A `<…>` placeholder inside a filename literal crashes on Windows.** `"<FULL NAME> - X.docx"`
  is a legal Python string and an illegal path (`WinError 123`). Placeholder names in the
  renderers are plain words now, and the config block says why.
- **`check_local_jargon.py` must be runnable with no args.** A missing vocabulary file
  exits 2 with the path it looked for, instead of a `FileNotFoundError`.

README updated: five skills (was four), the delivery row added to the table, the
`local-jargon.json` setup step, and an "Application delivery" bullet under design
constraints stating that the draft is never sent and why the read-back must be
`format="full"` with set-equality.

Smoke-tested before commit: all 8 `.py` files compile; `check_local_jargon.py` exits 1 on
an unglossed `PSAK` and 0 on the glossed sentence; `single_role_gmail_draft.py` dry run
prints the four attachments and exits 0.

---

## v2.3 — 2026-12-22 — `62f811e`

Keyword visa gate + named-employer gate in `harvest_gate.py`.

- `visa_gate()` → `open` / `barred` / `silent`, pure regex vocabulary, no model. Red wins
  over green in the same advert; `silent` is never a pass. Vocabulary covers the phrasings
  a narrow regex misses (`eligibility to work in <country>`, `full working rights`,
  `unrestricted eligibility for employment`, `do not apply if you are not authorized to
  work`, `permanent residency within <country> is required`, `does not qualify for
  certificate of sponsorship`).
- `strip_board_policy()` runs before screening: board chrome ("we don't take CVs or sponsor
  visas") is not the employer's refusal.
- `has_named_employer()` — a hard BLOCKER. `name withheld`, `employer hidden`,
  `Private Advertiser`, `Confidential` cannot be applied to or matched against a reply. A
  named agency still passes: it is a real contact.
- Threshold is env-driven: `TRACKER_MIN_SCORE` (repo default 80).
- `harvest_gate_selftest.py` gained 12 visa cases (open / barred / silent).

Two mistakes worth remembering:

- **A regex tuned on one PR phrasing is not a gate.** `permanent residency within New
  Zealand is required` classified as `silent` because the PR vocabulary was missing; the
  selftest caught it only because the case was written from a real advert.
- **`(name withheld — AU client)` reads as named if you match on the first capitalised
  token.** Anchor the pattern on the whole status string.

## v2.2.3 — 2026-12-19 — `02e7010`

Replace the personal name in `LICENSE` and skill frontmatter with the maintainer
pseudonym. A public repo does not need the author's legal name to carry an MIT licence.

## v2.2.2 — 2026-12-19 — `3f5bc57`

Strip remaining personal paths and real row IDs from examples. Row IDs are worse than
paths: they survive in chat history and get pasted back into a live sheet.

## v2.2.1 — 2026-12-19 — `286e98c`

Generalise worked examples: no real employers, requisition IDs, markets or city names.
The examples must teach the shape of a row, not the author's actual pipeline.

## v2.2 — 2026-12-19 — `ac170d2`

- Bounded email ladder (max two follow-ups, drafts only).
- Sweep ledger — one SQLite table, `seen(url PK)`, so a URL is fetched once ever and the
  report is a funnel per source.
- Local mailbox cache → SQL instead of live API bursts.
- `safe_append.py` + `canonical_values.py`: append-only, read-back verified, status
  vocabulary validated against the column's existing values.
- Employer ATS recipes: keyless JSON endpoint shapes (Workday CxS, Oracle Recruiting
  Cloud, Eightfold, SuccessFactors, Greenhouse/Lever/Ashby/BambooHR).

## v2.0.2 — 2026-12-14 — `2b04b02`

Git-ignore `candidate-facts.md`, fix dead links, reattach orphan references, add a
`## Tool portability` section and the handoff block. The portability section exists
because two recipes use Hermes-only tools and a reader on another agent should not
discover that by failing.

## v2.0.1 — 2026-12-14 — `565599e`

Email apply channel, append-without-GO, credential failure modes, section cleanup.
Split the two credential failures apart: `ModuleNotFoundError: No module named 'google'`
is the wrong interpreter; `NOT_AUTHENTICATED` / `invalid_grant` is a token needing
re-consent. Only the second justifies falling back to a local `.xlsx`.

## v2.0 — 2026-12-15 — `5cf884f`

Added `job-tracker-sync` and `resume-ats-optimizer`; ported measured process lessons from
the upstream fork. Tracker rules that came out of real breakage: stable IDs, dedupe on two
keys, preserved status history, drift recovery.

## v1.0 — 2026-12-11 — `3ae4f38`

Initial `global-job-hunter-pro` and `local-job-hunter-pro`, generalised, with the
`candidate-facts.template.md` design rule: the skill files carry process, the user's file
carries data.
