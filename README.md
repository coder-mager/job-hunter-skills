# Job Hunter Skills

Five reusable AI-agent skills for job hunting, written to be dropped into any assistant
that supports Markdown skills (Hermes Agent, Claude Code, Cursor, Codex, Antigravity, ...):

| Skill | Scope |
|---|---|
| `skills/global-job-hunter-pro` | Overseas roles with visa sponsorship + Embassy / Diplomatic Mission (LES) vacancies. 30+ markets, EURES + national PES portals, sponsor-register verification, keyless sponsor-board scrapers. |
| `skills/local-job-hunter-pro` | Local market roles for any market you configure — the skill ships with one localized market as the worked example, editable — including remote-local, with a compensation floor held in the facts file. |
| `skills/job-tracker-sync` | The tracker layer both hunters write into: sheet layout, ID rules, dedupe, match scoring, status sync from Gmail, drift recovery. Includes runnable scripts. |
| `skills/resume-ats-optimizer` | CV-vs-JD keyword/format audit with an honest score model: `scripts/ats_coverage.py` computes coverage, flags missing/thin keywords, lists parse-breaking format defects and separates hard blockers from percentages. Never writes the tracker's fit score. |
| `skills/ats-application-coach-pro` | The delivery half: tailored `.docx` CV + 1-page cover letter, the gate battery before render, and the **Gmail draft** channel (HR email body, attachment read-back, dedupe) when a posting takes applications by email. Never sends. |

They share one design rule: **the skill files contain process, never candidate data.**
Every personal fact lives in `references/candidate-facts.md`, which you fill yourself.

## Why this exists

Most "AI job search" prompts produce invented listings and inflated claims. These skills encode
the opposite: grounded screening gates, direct-posting-URL rules, honest status vocabulary,
and an explicit forbidden-claims list so the assistant cannot overstate your CV.

## Prerequisites

Read-only use needs nothing: the skills are Markdown. Running the bundled scripts needs Python 3.9+
and, for the letter path, the packages in `requirements.txt`.

```bash
python -m pip install -r requirements.txt
```

`python-docx` + `pywin32` (Word COM, Windows-only) build and export the `.docx`; `pymupdf` reads the
resulting PDF to page-count it. The screening, scoring and tracker scripts are stdlib only, so a
reader who never renders a letter installs nothing.

Check what you actually have before blaming the skill — the usual failure is one interpreter with
`python-docx` and another with `googleapiclient`, so a pipeline mixing both dies on
`ModuleNotFoundError`:

```bash
python -c "import docx, win32com.client, pymupdf; print('render stack OK')"
python -c "import googleapiclient; print('gmail/sheets stack OK')"
```

Whatever path answers `render stack OK` is `<WORD_PYTHON>` in the skill references.

## Install

1. Copy the skill folders into your agent's skill directory.
   - Hermes Agent: `~/.hermes/skills/career/` (or `AppData/Local/hermes/profiles/<profile>/skills/career/` on Windows).
   - Antigravity: `~/.gemini/config/skills/` (global) or `<project>/.agents/skills/` (project scope).
   - Claude Code / other: wherever your agent reads Markdown skills from.
2. Copy `candidate-facts.template.md` once, into `ats-application-coach-pro/references/candidate-facts.md`.
   That is the **single** copy: every other skill reads it from there and none keeps a duplicate.
   (Two copies of the same identity block drift the first time you edit one — one file, one edit.)
   `ats-application-coach-pro` also needs:
   - `references/local-jargon.json` — replace the sample entries with your own home
     jurisdiction's statutory terms, or leave it empty and skip the `check_local_jargon.py` gate
     (an empty vocabulary exits 2: it gates nothing, so it does not pretend to pass).
   - a `JOBHUNT_DIR` folder holding `cv_content.json` and `experience_years.json` — start from
     `cv-content.template.json` and `experience-years.template.json` at the repo root, and copy
     `skills/ats-application-coach-pro/templates/jobhunt/` into it so the letter generator can
     `from jobhunt.provenance import check` and `from jobhunt.bank import Bank`.
3. Fill it in. Every `TODO` must go. This is the only file with your personal data.
4. Point the tracker skill at your own sheet ID, tab gids and token path (placeholders:
   `<SPREADSHEET_ID>`, `<LOCAL_GID>`, `<PUBLIC_SECTOR_GID>`, `<YOUR_TOKEN_DIR>`). The bundled
   `safe_append.py` reads them from `TRACKER_SHEET_ID` and `TRACKER_TOKEN` instead of hardcoding.
5. Run: *"Find me project accountant roles in the UK that offer visa sponsorship."* then
   *"Tailor my CV and letter for this one and draft the email to their HR."*

Both hunters refuse to search while the facts file is still a template — that is intentional.

**Portability honest note.** Written for Hermes Agent, and two recipes use Hermes-only tools
(preview pane, `google-workspace` for Sheets/Gmail). On Claude Code / Cursor / Codex the screening,
ranking and tracker logic still works, but you will do the browser and spreadsheet steps yourself —
both skills carry a `## Tool portability` section saying exactly that.

## What you can ask for after install

The skills are process, not a CLI: you talk to your agent. This is the capability list, in the
order an application actually moves. Everything below lands in a file or a sheet — a chat answer
alone is not a result.

| You say | What happens | What lands where |
|---|---|---|
| "Find <role> jobs in <country> that offer visa sponsorship" | Live search in a fixed priority order (employer ATS → official national portals → major boards), each candidate checked against the sponsorship gate | Rows in the tracker sheet: posting URL, employer, title, apply channel, score |
| "Find local <role> jobs, remote allowed, above <salary>" | Local gate: open, unexpired, employer named, at or above your floor | LOCAL tab rows |
| "Screen this ad: <URL>" | `visa_gate()` → `open` / `barred` / `silent`, plus sponsor-register check where the country has one | A verdict with the exact phrases that produced it |
| "Score these 20 against my CV" | 5-dimension rubric, 1.0–5.0, comparable across a batch | Score + band per row |
| "Sweep every source and report what each one returned" | One pass, SQLite ledger on `seen(url)`, so no URL is fetched twice ever | Funnel per source, and only new rows appended |
| "Scan my inbox for recruiter replies and update the tracker" | Reads mail, matches `(employer, title)`, proposes status changes | Proposed changes, written only after you confirm |
| "Tailor my CV and letter for this row" | Bullets lifted from the fact bank, letter gated (word band, page count, widows, forbidden claims, jargon) | `.docx` CV + 1-page letter `.docx` and `.pdf`, verified |
| "Draft the email to their HR" | Builds the body, attaches CV + letter + certificate, reads the draft back and asserts the attachment set | A **Gmail draft** — never sent |
| "What skills am I missing for this track?" | Recurring requirements across the postings you screened | Gap list → upskilling plan |
| "Draft a follow-up" | Capped at 2 per application | Draft only |

What it will never do, by design: invent a listing, invent an HR address, write a CV fact that
`candidate-facts.md` §6 forbids, or submit anything. Login-walled and bot-walled portals are handed
to you in a preview pane — you log in and submit, the agent records the outcome.

### The order the five skills run in

`DISCOVER → SCORE → CHECK → TAILOR → TRACK`. Each step produces the artifact the next one consumes,
and only one skill owns each artifact:

| Step | Does | Owned by |
|---|---|---|
| 1 Discover | fetches the posting, runs the sponsorship/open/employer gate | `job-tracker-sync/scripts/harvest_gate.py`, fed by either hunter |
| 2 Score | five-axis fit score → col N + the col V provenance string | `job-tracker-sync/scripts/score_match.py` |
| 3 Check | keyword coverage, format defects, hard blockers | `resume-ats-optimizer/scripts/ats_coverage.py` |
| 4 Tailor | CV `.docx`/`.pdf`, one-page letter, Gmail draft | `ats-application-coach-pro` |
| 5 Track | appends at the bottom of the tab and reads the write back | `job-tracker-sync/scripts/safe_append.py` |

Steps 2 and 3 answer different questions and never write each other's number: a role can be 96% fit
and 40% keyword coverage at the same time. `scripts/chain_selftest.py` exercises all five contracts
against one synthetic row with no network, no credential and no sheet — it is the check that the
skills still fit together, which the per-skill self-checks cannot see.

First-run checklist: `candidate-facts.md` filled (every `TODO` gone), `JOBHUNT_DIR` built with the
two bank templates plus `templates/jobhunt/`, tracker placeholders replaced, and an OAuth token
only if you want Sheets/Gmail. Until the facts file is filled, the hunters refuse to search.


## What each skill does

- **Discovery** — mandatory live search, priority order: employer ATS first, then official
  national employment-service portals, then major boards. Aggregators are never the apply link.
- **Screening** — hard gates before anything is recommended:
  - Global: at least one explicit sponsorship green flag in the JD, zero red flags
    (`no sponsorship`, `must have the right to work`, `citizenship required`, ...).
    Keywords alone decide: `harvest_gate.py` exposes `visa_gate()` → `open` / `barred` / `silent`,
    with the vocabulary that catches the phrasings a narrow regex misses (`eligibility to work in
    <country>`, `full working rights`, `unrestricted eligibility for employment`, `do not apply if you
    are not authorized to work`, `permanent residency within <country> is required`, `does not qualify
    for certificate of sponsorship`). Red wins over green in the same ad, `silent` is never a pass,
    and board policy chrome ("we don't take CVs or sponsor visas") is not the employer's refusal.
    Optional layer 2: check the country's official sponsor register (UK, NZ, AU, NL, IE, CA).
  - Local: open + unexpired + legitimate employer + at/above your compensation floor. An employer
    that is not named (`name withheld`, `employer hidden`, `Private Advertiser`, `Confidential`) is
    not a row — it cannot be applied to or matched against an inbox reply.
- **Ranking** — a 5-dimension 1.0–5.0 rubric, so a batch is comparable instead of a vibe.
- **Sweeping** — one entry point with a SQLite ledger (`seen(url PK)`): a URL is fetched once
  ever, a title prefilter runs on the slug before the fetch, and the report is a funnel per
  source. Regression-writing is append-only, verified by read-back.
- **Tracking** — writes to a spreadsheet (Google Sheets or local `.xlsx`) with de-duplication
  on two keys, stable IDs, and a preserved status history.
- **Status sync** — reads recruiter mail and proposes status changes; never writes without
  confirmation; never auto-marks an offer. Where a local mailbox mirror exists
  (`mailcache.py` → SQLite), inbox/sent scans become SQL instead of live API bursts.
- **Follow-ups** — drafts only, capped at 2 per application, never auto-sent.
- **Application delivery** — a tailored CV and a one-page letter rendered to `.docx` (+ PDF) and
  verified (page count, widows, banned-word scan, forbidden-claim scan, home-jargon gate). When the
  row carries an HR address the agent builds the email body and creates a **Gmail draft** with all
  four attachments — then reads the draft back with `format="full"` and asserts the attachment set
  is exactly equal, because a metadata read and a subset check both pass on a draft that is missing
  the letter. Nothing is ever sent.
- **Gap analysis** — recurring missing skills across postings → upskilling plan.
- **Employer ATS recipes** — keyless JSON endpoint shapes (Workday CxS, Oracle Recruiting Cloud,
  Eightfold, SuccessFactors, Greenhouse/Lever/Ashby/BambooHR) plus the hosts that refuse scripted
  access, so the cheapest-discovery step is a query rather than a scrape.

## Design constraints worth knowing

- **No fabricated listings.** The skill forbids reusing anything from chat history; every row
  must be a live, resolvable, individual posting URL.
- **No fabricated contacts.** No guessing HR emails or job IDs. A status string
  (`Not published — apply via ATS`) is a valid fill; a made-up address is not.
- **No unattended applications.** Portals that need login or hit a bot wall are handed to the
  human via a preview pane. The agent never types a password or clicks Submit. A published
  employer/HR address is a legitimate second channel — but the agent drafts only; the user sends.
- **A search that writes nothing is not finished.** When the user asks to find/refresh jobs, the
  shortlist must land in the tracker in the same turn (dedupe → append → read back → report).
  A chat-only table is the most common cause of rework.
- **No invented CV facts.** `candidate-facts.md` §6 (`Forbidden claims`) is binding.
- **Employer-neutral.** Nothing here assumes a country, seniority, industry, or job track.
  The role clusters are examples — rewrite them for your field.

## Customising for a non-finance career

The examples (project accounting, payroll, treasury...) are the original author's tracks.
Edit these sections and the skill still works:

- `## Target Role Clusters` — your 3–6 role families.
- `## Candidate Profile` search policy — language, seniority, employment type.
- `Local`'s `## Compensation Floor` — your number, or delete the section.

Everything else (gates, URL rules, tracker mechanics, follow-up cadence) is domain-neutral.

## Privacy

`candidate-facts.md` holds identity, contact details, employer history and salary floor.
**No filled copy is tracked in this repo.** There is exactly one filled copy, at
`skills/ats-application-coach-pro/references/candidate-facts.md`, and it is git-ignored: copy
`candidate-facts.template.md` there yourself and fill it in. The other four skills read that path.
Commit only the template. If you forked before this rule landed, run
`git rm --cached skills/*/references/candidate-facts.md` and treat any earlier commit as leaked:
an address, phone number or salary floor pushed to a public repo is public forever — rotate what
you can and rewrite history if the repo is yours.

## Files that require your own credentials

- Google Sheets writing / Gmail drafts: your own OAuth token. The repo ships no credential and no
  client secret. Create a Google Cloud project, enable the Sheets + Gmail APIs, make an OAuth
  **Desktop app** client, then run any of the bundled templates with an auth helper — it writes
  `google_token.json` next to your client secret, and both paths go in `<YOUR_TOKEN_DIR>`.
  Scopes needed: `spreadsheets`, `gmail.modify` (read + draft; `gmail.send` is not required because
  nothing is ever sent).
  Nothing ships authenticated. Two failure modes, different fixes: `ModuleNotFoundError: No module
  named 'google'` means the wrong interpreter (use one with `googleapiclient` installed), while
  `NOT_AUTHENTICATED` / `invalid_grant` means the token itself needs re-consent. Only fall back to a
  local `.xlsx` export when the token genuinely fails, and say which failure it was.
- An existing token file is not proof the write works — probe one tab-metadata read before the batch.
- No other credentials are needed. Never put a token in these files.

## Versioning

Two numbers exist and they are not the same thing, so this is how they relate:

| Number | Lives in | Means |
|---|---|---|
| **Repo release** `X.Y.Z` | `CHANGELOG.md` headings, git tags (`vX.Y.Z`) | the state of the whole repo at one commit. What you install. |
| **Skill version** `X.Y.Z` | `version:` in each `SKILL.md` frontmatter | the state of that one skill's contract. Never independent of the release. |

**Rule: every skill is bumped to the repo's release number when the repo is tagged.** The five skills
ship as one set — a mixed set (`hunter 3.0.0` + `tracker 1.10.0`) tells you nothing, because the
tracker is the skill the hunters hand rows to. One number, one tag, one installable state.

`CHANGELOG.md` is the authoritative history and follows Keep a Changelog. The per-skill `version:` is
a stamp, not a changelog: when you bump it, the entry you already owe in `CHANGELOG.md` is where the
reasoning goes. A release with no tag is a release nobody can install at that version — `check_changelog.py`
does not enforce the tag, so tag it when you push.

`resume-ats-optimizer` is the most recent example: it went from no `version:` field to `3.0.0` when it
gained `scripts/ats_coverage.py`.

## Changing this repo

Every patch appends an entry to `CHANGELOG.md` before it is committed: what changed, which
files, and the rule behind it. Version bump follows the header there — adding or removing a
skill is a MAJOR, a new gate or workflow is a MINOR, text/path/generalisation fixes are a
PATCH. The changelog is the only place the reasoning survives, so a commit without an entry
is an incomplete commit. The file follows Keep a Changelog 1.1.0: `[Unreleased]` on top, one
`## [x.y.z] - YYYY-MM-DD` heading per release, and `Added` / `Changed` / `Deprecated` /
`Removed` / `Fixed` / `Security` inside each release — omit a category that is empty.

### Commit messages

The subject line is conventional-commit style, imperative mood, one line, under 72 characters:

```
<type>(<optional scope>): <what changed, in plain words>
```

Types: `feat` (new skill, gate, script or capability), `fix` (a defect the user or a gate
saw), `docs` (README, CHANGELOG prose, references), `refactor` (same behaviour, cleaner
code), `test` (selftests and fixtures), `chore` (paths, ignore rules, housekeeping).

```
feat(harvest_gate): add a named-employer blocker to the pre-apply gate
fix(letter): stop the letter PDF from attaching while still unwritten
docs: standardise the changelog on Keep a Changelog
```

A bare `update` or `fix` is not a message: it names the effort, not the change, and it is the
one line a future `git log` reader has to work from. The version number and the reasoning stay
in the changelog body, not in the subject — a subject carrying `v2.4.2` duplicates what the
changelog already says and goes stale the moment the number moves.

Body: only when the *why* is not obvious from the subject. Wrap at 72, blank line after the
subject, and reference the changelog section rather than repeating it.

## License

MIT — see `LICENSE`. The process is free to reuse; your candidate data stays yours.
