---
name: ats-application-coach-pro
description: Use when tailoring a CV, cover letter or application email to a job posting. Renders the .docx/.pdf and refuses a claim the facts file forbids.
version: "3.0.0"
author: "job-hunter-skills"
license: "MIT"
metadata:
  hermes:
    tags: [career, cv, cover-letter, ats, docx, gmail-draft]
    related_skills: [resume-ats-optimizer, global-job-hunter-pro, local-job-hunter-pro, job-tracker-sync]
---

# ATS Application Coach Pro

Application tailoring and delivery: one CV plus one 1-page cover letter per job description, plus
the Gmail draft and the HR email body when the application goes out by email instead of a portal
form. ATS-safe, human-sounding, exported as `.docx` (+ PDF).

**This skill is general.** No candidate facts live in this file. Identity, contact, tenure,
employers, job titles, skills, credentials, forbidden claims and display preferences live in:

→ `references/candidate-facts.md`

Copy it once from `candidate-facts.template.md` at the repo root and fill it in here. This is the
**only** filled copy in the repo — the two hunter skills read this same path. Read it before drafting
or auditing. If the master CV changes, update that file — never restate candidate facts from memory.

## When to Use

- A job description is pasted and the user asks to tailor a CV, a cover letter, or produce `.docx`.
- A job row carries an HR/recruitment email and the application goes out as an email with
  attachments → **Gmail draft + email body**, never a send.
- The user asks to audit a CV or letter for ATS compatibility, keyword match or AI-sounding wording.
- The user asks for a LinkedIn profile built from the master CV.

## Three deliverables, one pipeline

| # | Deliverable | Artefact | Reference |
|---|---|---|---|
| 1 | Tailored CV | `<NAME>_CV_<Company> <Role>.docx` | `templates/cv_render.py` |
| 2 | Cover letter | `<NAME> - <Company> <Role>.docx` **and** `.pdf`, exactly 1 page | `references/letter-generator-python.md`, `templates/cover_letter_render.py` |
| 3 | Gmail draft + HR email body | one draft per role, attachments verified, **never sent** | `references/email-channel-drafting.md`, `templates/single_role_gmail_draft.py` |

A draft is not an application. Record the draft id and channel evidence in the tracker's
`Action Notes` and leave the status alone; flip it to `Applied` only when the user confirms they
pressed Send. **The Gmail channel never sends.**

## Non-Negotiable Quality Standards

1. **Dual `.docx` export by default.** Unless the user asks for chat-only, produce both files in the
   same turn. Filename stem follows the candidate name in `candidate-facts.md`, spaced, not
   underscored. A new file must sit in the existing series in `<LETTERS_DIR>` so the user skimming
   the folder sees one habit. `_Cover_Letter_` and `_CV_` infixes belong to drafts and campaigns, not
   to delivered files.

   **Single-artifact requests override the dual export.** "Write me a cover letter" means the letter
   only — do not attach an unrequested CV and do not ask. Deliver the letter, its verification
   counts, the JD→CV evidence map (`requirement → CV evidence → status`), and the risks that could
   sink the application.

2. **Cover letter: exactly 1 page. That page is the only length constraint — there is no character
   cap.** No 4,000-char limit exists; do not impose one, do not reject a letter for its char count,
   and do not shrink a good sentence to fit a budget no employer set. What is verified is the
   rendered page count in Word (`ComputeStatistics(2)`) plus a widows check on the tail lines.
   250–310 prose words is a reference range that has held one page in this house style — a starting
   point for drafting, not a pass/fail gate. A letter that renders to one page at 330 words and reads
   better than the 300-word version is compliant; deliver it and state the count. Never spill to
   page 2 and never go below 9.5 pt or 0.8 in side margins to buy space; cut words instead.
   - Count **prose paragraphs only** — opening, bullets, closing. Exclude date, recipient block,
     salutation, sign-off and name; including them inflates the count by ~70–110 words and makes a
     compliant letter look over budget.

3. **Brief, plain, factual.** No buzzwords, no hype, no inflated scope. Every bullet 1–2 lines.
   Tenure is the date-computed span from `candidate-facts.md` — recompute from the dates rather than
   trusting a stored number.

4. **Two-pass critique + AI-writing linter** (mandatory before delivery):
   - *Independent reviewer pass:* audit both drafts as a skeptical recruiter — plain readability,
     role alignment, location clarity, no keyword stuffing, factual accuracy. Revise weak spots.
   - *AI-writing linter:* strip cliches and robotic phrasing (`thrive`, `spearhead`, `leverage`,
     `delve`, `testament`, `game-changer`, `passionate`, `dynamic`, `immediate value`, `seamless`,
     `elevate`), em-dashes `—`/`–`, math symbols like `±`, and local-only jargon the target market
     will not recognise. Prefer plain text: `BI`, `AI`, `900+`. Also fail an opening with no
     company-specific interest sentence (`references/cover-letter-interest-statement.md`).

5. **Strict claim-check against the facts file.** Every number, tenure, project, tool, employer and
   credential must trace to `candidate-facts.md`. No invented metrics, titles, platforms,
   certifications or employers. When a posting demands something the candidate lacks, state the
   honest adjacent capability instead of implying experience that does not exist. **A certification
   is not a usage claim.** Holding a vendor certificate does not license writing that tool as an
   employer's platform — check the facts file for a "certified only, never used in production" flag
   before naming any tool inside a job's tool list.

## Core Content Rules

### 1. Location & availability clarity (3-second recruiter check)

If the target job sits in a different city or country than the candidate's location, do not leave it
ambiguous. Directly under the contact line add ONE plain line:

- `Open to relocate to [Target City/Country]`
- `Relocating to [Target City/Country] in [Month Year]`
- `Based in [Current City], relocating to [Target City/Country]`
- `Available to start in [Target City/Country] from [Month Year]`

Never invent a local address. Claim only the work rights the candidate actually has; where a posting
demands sponsorship, language or clearance the candidate lacks, flag it in the user's language
before drafting.

**Standing sponsorship clause — include it whenever the candidate needs a work permit.** In the
closing paragraph, after the relocation line: `I would require employer work permit sponsorship; I
already hold a valid passport and can begin visa processing immediately if required.` Append
`| Passport valid` to the availability line under the contact block. When the clause pushes prose
past the band, trim elsewhere — never drop the passport clause. Delete this block from
`candidate-facts.md` for candidates who already hold local work rights.

**Domestic roles are the exception: no sponsorship clause.** For a posting the candidate can take on
existing work rights, the sponsorship sentence is wrong and reads as a misfiled foreign application.
Use the availability line for the actual arrangement (`Available for a third-party contract
engagement`, `Available to start at short notice`) and drop `| Passport valid`.

### 2. Duties first, numbers second

Per role: 2–3 bullets on what the candidate did day to day in plain words, then 1–2 verified results
that prove impact. Delete percentages that do not clarify the work. No skill bars, rings, circular
graphics or repeated numbers. Save extra detail for the interview.

**Standing self-built-tooling wording.** When the candidate's own build is a differentiator the JD
screens for (automation, initiative, process improvement), never let it read as ordinary
spreadsheet work. Qualify every mention as a system the candidate built and runs: `a coded
Google Sheets and Apps Script system`, `automation I wrote to replace manual lookup work`, plus the
contrast that made it work (validation rules, merge logic, reporting scripts). Bare `spreadsheets`,
`Google Sheets` or `Excel files` as the sole description of the candidate's own build downgrades the
work to clerk-level data entry. Binds CV, letter, LinkedIn About, screener answers and interview
scripts alike. Drop the rule entirely if the candidate has no such build.

**Standing AI-literacy sentence (optional, facts-file driven).** If `candidate-facts.md` records
working AI use, each letter carries one sentence built claim → verified evidence → discipline limit:
*"I am also AI literate in a working sense: I use AI tools daily to build and debug the reporting I
run, with every figure auditable and signed off by a person."* Evidence must name only artefacts
the candidate actually built. Never "AI expert", never a claimed AI certification or ML model. Where
the posting mentions AI, BI, digitalisation or automation, echo its wording.

**The sentence is a fixed string, not a slot for JD tool keywords.** A posting listing
`Microsoft Excel` / `MYOB` / `Xero` gets that keyword echoed in the opening sentence or a bullet,
where the evidence is ordinary work. Bolting it into the AI sentence muddies what that sentence
claims and weakens both halves.

**An advert-named soft requirement outranks the AI sentence when the page is tight — swap, do not
stack.** When the JD asks for something the letter does not otherwise answer, that ask gets its own
sentence built from real evidence. Adding it under a full AI paragraph lands past the band, so
replace the AI sentence with it (or fold the AI claim into a shorter clause that still names the
artefact and the human sign-off) — two soft paragraphs dilute the one the recruiter scored. State
the trade in the reply in one line rather than dropping a standing line silently.

**A soft concern that is not a JD requirement rides in the AI paragraph as a closing clause, not as
its own slot.** An industry mismatch or a "helpful" platform costs a whole paragraph if written
separately. Append one plain clause instead. Hard requirements (a chartered credential, an absent
statutory jurisdiction) never get this treatment — they stay in the gap paragraph.

**An advert that invites under-qualified applicants softens the read, never the disclosure.** The
letter still states the missing credential plainly in the gap paragraph.

**Standing interest statement — every letter states strong, specific interest.** One sentence in the
opening paragraph: employer named, the advert's concrete thing quoted, tied to a verified capability.
No `excited`/`passionate`; fail any sentence that survives unchanged in another employer's letter:

→ `references/cover-letter-interest-statement.md`

### 3. HR-first language

First reader is a recruiter, not a domain expert. Spell out an abbreviation on first use
(`Employee Self-Service (ESS)`, `Business Intelligence (BI)`). Translate internal jargon into plain
language. Mirror the posting's exact wording for skills and tools so ATS and HR both recognise it.

**Local statutory terms are defects, not flavour.** Every outward text — CV, letter, Gmail body,
LinkedIn, screener answer, portfolio tag — is read by someone who has never seen the candidate's home
jurisdiction vocabulary. A bare local tax or standards acronym reads as an unknown black box and
costs credibility instead of adding it. Gloss it in plain English in the same sentence, or cut it.
Also get the equivalence claim right: **say the home standards converged with IFRS only if that is
literally true of that jurisdiction** — "adopted US GAAP" is a factual error in front of a member of
the target country's professional body.

**Gate, do not eyeball:** run `scripts/check_local_jargon.py <dir>` over the letter and CV folders —
exit 1 means an unexplained term survives. Its vocabulary lives in `references/local-jargon.json`
(term → regex → required plain-English gloss in the same sentence); replace the sample entries with
your own home jurisdiction's terms. `scripts/check_forbidden_claims.py <docx|pdf>` scans a rendered
file against the facts file's forbidden-claim list. Never gate scrape caches (quoted advert text and
`.eml` base64 give false hits).

### 4. Design and typography (anti-AI-slop)

1. **Monochrome only.** Black or dark charcoal text on white. No coloured headings, shaded boxes,
   skill bars, photos unless supplied, coloured divider lines.
2. **Minimalist header.** Full name (14 pt bold), a contact block, then the availability line. Never
   a tagline or subtitle under the name. City, phone, email and profile URLs rarely fit one 9 pt
   line — split into two lines rather than shrinking the font.
3. **No `Bold Label: Description` bullets.** Start each bullet with a plain active verb (Prepared,
   Managed, Built, Reconciled, Processed).
4. **No hyphenated compound breaking across a line.** `three-way matching` rendering as `three-` /
   `way matching` is a typographic defect. Reword so the compound sits inside one line, then
   re-render; do not rely on non-breaking hyphens the renderer does not write.
5. **No separate `KEY ACHIEVEMENTS` block.** Integrate results at the end of each role's bullets.
6. **Right-aligned tab stops** for location and dates.
7. **Single column, editorial type.** Zero tables, text boxes, multi-column grids, header/footer
   contact blocks, decorative rules, emoji. Skills as compact `Category: item, item` lines.

## Tailoring Principles

1. **Reframe title and positioning without lying.** Translate the verified background into the target
   employer's plain industry terminology while keeping historical job titles truthful. Calibrate by
   level: junior roles lead with hands-on execution and tool-building; senior roles lead with
   multi-project ownership, team supervision and stakeholder reporting.
2. **Radical pruning beats length.** Cut roles, routine tasks, internal codes and unrelated entries
   that do not prove capability for this vacancy. One sharp page built for one job.
3. **Treat the posting as a client brief.** Extract the top 3–5 operational priorities and exact ATS
   keywords; mirror them in `SUMMARY`, `SKILLS`, `EXPERIENCE`. **Rename the CV's SKILLS category labels
   to the JD's vocabulary when the posting sits outside the candidate's discipline** — the labels are
   the first ATS match, and the old ones score nothing for that brief.
4. **Remove hiring risk upfront.** Answer *Can they do the job? Can they start? Is location sorted?* —
   availability line, working-standard evidence, honest gap framing.
5. **Gap bridging stays honest.** When a posting wants a platform, industry or language the candidate
   lacks, name the adjacent real capability and the learning speed; never fabricate history.
6. **Name an adjacent-discipline mismatch in the first paragraph.** When the posting is a neighbouring
   discipline rather than the candidate's title, say the mismatch plainly before listing the overlap:
   "I am a <real title> by title, not a <advertised title>." Recruiters screen for the wrong title in
   seconds; pre-empting it buys the rest of the letter a fair read.
6b. **Same job, different name is the opposite move — assert equivalence, never a mismatch.** When the
   advertised title is the candidate's own daily work under another name, handle it in the opening:
   name the title, deny the gap with the duty evidence, then keep counting years in the shared core.
   Never write "I am not a <that title>" for a role the candidate actually performs.

   **A posting that offers two sites takes the willingness in the second sentence.** State acceptance
   of the less convenient one immediately after the role line, and repeat both cities in the
   availability line. Location flexibility is a hireability fact the recruiter needs before reading
   merits; leaving it to the closing paragraph reads as reluctance.
7. **Neighbouring disciplines are legitimate reframes when the shared mechanics are real.** Bridge on
   evidence, never on optimism, and never claim a framework, a certification or a programme the
   candidate did not author.
8. **Applying below your level is its own reframe.** When the posting is junior and the candidate is
   overqualified, make the misfit intentional instead of hiding the years: state the level gap, then
   give the real motive (`I am applying below my current title on purpose. I want to build a career in
   <country>, with a master's degree planned there, so what matters now is a real <role> job and a
   team to learn <local rules> from.`). A letter that silently overstates a junior role reads as a
   misfile; one that names the overqualification and the plan reads as a deliberate career move.
   Name the target country, not "abroad".
9. **Technical role = evidence letter, not credential letter.** Prove the candidate has already shipped
   the thing the JD asks for. Lead with a verifiable stack and one number per bullet; refuse to lean on
   degree or job title.
10. **Injecting a user-requested capability.** When the user asks to add a claim, do not paste the
    phrase in as praise. Build it from three parts: the claim in plain words, the verified evidence
    from `candidate-facts.md`, and a limit that shows discipline (auditable numbers, human sign-off).
    Keep the claim inside the professional range — "works with" not "expert in" unless the facts file
    says so.
11. **A missing professional qualification is an Essential gap, not a tool gap — it gets the gap
    paragraph.** When the Essential list demands a chartered credential the candidate does not hold,
    say so in the letter's own plain sentence next to the real credentials held, then name the absent
    platform and method in the same paragraph. Do not bury it, do not soften it into "currently
    pursuing", and do not let it sit only in chat. In the reply's risk section call it the **hard
    blocker** with an honest odds read (low shortlist probability unless the employer accepts a strong
    QBE candidate) and the one durable countermeasure — starting the local qualification route —
    rather than inventing a mitigation. Never claim part-qualification or an exam enrolment that does
    not exist.

    **When the Essential list reads `qualified or studying towards`, close both halves in one clause**
    — naming only the first half leaves the recruiter's second condition unanswered and the letter
    looks like it hopes the "studying towards" branch covers it.

    **A basic qualification that names a specific degree discipline is the same class of blocker as a
    chartered credential**: state the degree mismatch in the opening sentence beside the title
    mismatch, then let the shared mechanics carry the bullets, and report the degree requirement as
    the hard blocker in the risks section.
12. **A missing qualification does not automatically cancel a sponsorship verdict.** Run the arithmetic
    separately: an eligible licence plus full-time permanent plus a salary band that clears the
    country's threshold is a positive even when a credential gap sits above it. The credential blocks
    the shortlist, the salary test blocks the visa; report them as two separate risks and say which
    question goes to the recruiter.
13. **Every gap paragraph ends with a learning-speed clause, not just a gap list.** After naming the
    absent platform, jurisdiction or qualification, close with one sentence on transfer mechanics and
    expected ramp: `The mechanics underneath are the same cycle I run today, so I would expect a
    productive ramp in weeks, not months.` Never "eager to learn" — the claim rests on the shared
    mechanics, not on enthusiasm. Keep it to one sentence.
14. **Absence from the CV is not proof of absence — ask once before writing a gap.** The master CV is a
    curated one-pager, not a full inventory. When the JD names a duty the CV never mentions, put ONE
    plain question to the user before drafting the gap paragraph. If the answer is yes, write the
    letter in the scope words the user gave and record the claim in `candidate-facts.md` with its
    boundary line (what may be claimed, what stays off-limits) so the next letter reuses it instead
    of re-asking. If the answer is no or unclear, the limit stays disclosed. After a limit closes,
    re-trim the gap paragraph to the remaining limit.
15. **A pasted duty list is a coverage audit, not a draft order.** When the user pastes duties and asks
    "is this already in my CV?", produce a requirement-by-requirement table (`duty | CV evidence |
    status: present / partial / absent`) before writing anything, and state the coverage percentage.
    Two structural traps:
    - **Synonyms hide coverage.** The target industry's contracting vocabulary often maps onto local
      practice the candidate describes in other words. Grep the CV for the local terms too before
      scoring a row as missing, and explain the term in plain words with a worked example — the user
      cannot confirm experience in vocabulary they do not recognise.
    - **A skills-line keyword with no supporting bullet is a weak claim.** Flag it and ask for the one
      real instance; do not quietly keep it in SKILLS while the experience section cannot back it.
16. **A confirmed duty is confirmed only at the granularity the user gave.** Do not extrapolate its
    mechanics from the industry norm. Write the user's own words first, then put any mechanical detail
    they never stated as a question, and cut it when the answer is no. The same holds for who owns the
    downstream artefact: data supplier is not report author.

## Work-Rights Gate (hard stop, before any drafting)

Stop and notify before writing the letter when the posting demands existing work rights or cannot
sponsor. This gate duplicates the harvester's `visa_gate()` on purpose: discovery screens a batch,
drafting screens one ad at higher stakes.

Read the posting for these surfaces and grep them explicitly:

- `must be a <country> citizen or permanent resident`
- `full, unrestricted working rights`, `right to work in <country>`, `eligible to work`
- `we are unable to provide sponsorship`, `no sponsorship available`
- `valid work permit / visa holders` (permission, not a bar — read it precisely)
- clearance / residency requirements (defence, government, security-cleared roles)

Classify into exactly one verdict and state it to the user **before** producing a file:

| Verdict | Trigger | Action |
|---|---|---|
| **BARred** | Citizens/PR only, explicit no-sponsorship, or a clearance gate | Stop. Say it in the first line of the reply. Ask whether to still write the letter; write only on explicit go-ahead. |
| **Partial** | Ad bars citizens/PR but carves out an exception (`visa holders may be considered for casual or term contracts`) | Flag it, and check whether this vacancy sits inside the carve-out. If yes, say so as a real opening and write; if no, treat as BARred. |
| **Open / unknown** | Silent on work rights, or advertises sponsorship | Write the letter, keep the sponsorship + passport clause, and note the silence in the risks section. |

The gate is a stop, not a footnote. Notification comes **before** the draft, and the verdict is
repeated as the first line of the risks section in the delivered reply. Never bury an eligibility bar
below the letter's merits.

## Workflow

1. **Read the facts.** `references/candidate-facts.md` — identity, tenure (recompute from dates),
   credentials, forbidden claims. If it is still the template, stop and ask.
2. **Screen the ad.** Work-rights gate above, then the JD→CV coverage table. Quote the JD's own verbs.
3. **Fetch and cache the JD.** Save the advert text to a local file before drafting; the JD is what
   makes the gap list honest. Matching on the role title alone produces vague letters.
4. **Draft the CV** from the facts file, then the **letter** from `cv_content.json` bank bullets
   resolved by unique lowercase substring (`fail loudly on 0 or >1 hits`). Never type a bullet from
   memory.
5. **Gate before render:** word band, `provenance_check`, forbidden-claims scan, jargon scan.
6. **Render and verify:** `.docx` → PDF, then assert 1 page, text layer intact, no orphan last line
   (→ `references/cover-letter-render-gate.md`, `references/page-fit-and-widows.md`,
   `scripts/verify_cover_letter.py`, `scripts/last_line_words.py`).
7. **Email channel** (only when the row carries an HR address): build the body, dry run, `--go` to
   create the Gmail draft, read back with `format="full"`, assert attachment set equality, sweep
   `drafts().list()`. → `references/email-channel-drafting.md`
8. **Report:** three paths, page count, prose word count, the JD→CV evidence map, the risks. The letter
   text itself goes in the chat only when asked.

## Interpreter split

Two interpreters, never mixed:

| Stage | Interpreter | Why |
|---|---|---|
| Render letter / CV `.docx`, export PDF | the one with `python-docx` + Word COM (`<WORD_PYTHON>`) | those packages live there |
| Create Gmail draft | the agent venv `python` | `googleapiclient` + your token live there |

A single script that does both fails with `ModuleNotFoundError` on one side. Keep the render step in
its own file and the draft step in its own file, or import lazily inside `--go`. Never pip-install
into the Word interpreter to "fix" this — the split is the setup.

## Configuration

Nothing is hardcoded. Read these from the environment or edit the CONFIG block at the top of the
template:

| Variable | Meaning |
|---|---|
| `JOBHUNT_DIR` | holds `cv_content.json`, `experience_years.json` |
| `LETTERS_DIR` | delivered letters `.docx`/`.pdf` |
| `CV_PDF`, `CERTIFICATE_PDF` | the master CV and certificate, if any |
| `TRACKER_TOKEN` | OAuth token file for the Gmail/Sheets client |
| `SKILLS_DIR` | your agent's skills root (for the `docx` renderer) |
| `<WORD_PYTHON>` | interpreter with `python-docx` + `win32com` |

## Scripts

| Script | Purpose |
|---|---|
| `scripts/docx_to_pdf.py` | Word COM export; fresh Dispatch per document, retry loop, pre-remove the target PDF. Never set `app.Visible`. |
| `scripts/verify_cover_letter.py` | gate a rendered PDF: page count + required strings present in the text layer. Exit 1 on defect. |
| `scripts/check_forbidden_claims.py` | scan a rendered file for claims the facts file forbids. |
| `scripts/last_line_words.py` | flag orphan last lines (a paragraph ending on one word). |
| `scripts/page_count.ps1` | Word COM page count + PDF export, written to a file so bash does not eat the `$` sigils. |
| `scripts/check_local_jargon.py` | gate outward text for home-jurisdiction acronyms with no plain-English gloss; vocabulary in `references/local-jargon.json`. |
| `templates/single_role_gmail_draft.py` | single-role Gmail draft with a stdlib MIME fallback, dedupe-before-create, attachment read-back. |
| `templates/cover_letter_render.py` | the letter renderer used by `verify_cover_letter.py`. |
| `templates/cv_render.py` | the CV renderer — layout reference, edit the content block. |

## References

| File | Covers |
|---|---|
| `references/candidate-facts.md` | *(you fill this)* identity, tenure, credentials, forbidden claims |
| `references/email-channel-drafting.md` | HR email → Gmail draft: body shape, attachments, address discovery (Cloudflare `data-cfemail`, forwarders, `mailto:` harvest, mailbox verification), hard rules, pitfalls |
| `references/letter-generator-python.md` | per-job letter generator: spec JSON, gates, page fit, orphan lines, ads that disqualify |
| `references/cover-letter-interest-statement.md` | the one-sentence interest statement and its failure modes |
| `references/cover-letter-render-gate.md` | what to assert on the rendered PDF before shipping |
| `references/page-fit-and-widows.md` | page fit and widow control |
| `references/spec-letter-fonts-and-tone.md` | spec-rendered letters: font mismatch, spacer blocks, self-elevating prose, viewer-locked PDF rebuild |
| `references/local-jargon.json` | *(you fill this)* home-jurisdiction term → required gloss |

## Gotchas

- **`format="metadata"` carries no `parts` array.** A read-back without `format="full"` reports
  attachment filenames as an empty list, so a correct draft looks like it shipped with nothing
  attached. Walk the part tree recursively — a nested `multipart/mixed` hides an attachment from a
  flat `payload.parts` scan. Print each file's size: a 0-byte or few-KB letter means it was attached
  while still being written.
- **An attachment assertion must be set equality, not subset.** A subset check passes when the letter
  PDF is missing.
- **Check for an existing draft before creating one.** A re-run after a partial failure (create
  succeeded, read-back died) leaves a live draft; a second create puts two copies of the same
  application in Drafts. Match on `To` + `Subject` from a metadata read and reuse the id.
- **Never write a status value the sheet does not already use.** Read the column's distinct values
  first; a made-up `Draft Ready` breaks the filters and dashboard built on that column. Draft evidence
  goes in `Action Notes`; the status changes only to an existing value, on confirmation.
- **A terminal status the row already carries is preserved, not overwritten.** A row already
  `Withdrawn` or `Rejected` keeps that value while you append the new draft note.
- **Salary is quoted only with its source.** Government board and aggregator mirrors of the same
  posting routinely disagree. Never pick one silently and never average them: name the source beside
  the figure, or write a range, and tell the user the rates conflict.
- **Keep the JD task count in one constant shared by the letter and the email body.** The two are
  separate files with their own prose, so the count drifts: a letter claiming "seven of the nine"
  beside an email claiming "six of them" is checked by the recruiter in one line.
- **The salutation's name must come from a hiring source.** A director from a corporate registry or a
  founder line on the About page is not evidence of who reads applications. Use
  `Dear Hiring Manager,` unless the advert or the site's contact page publishes a named contact, and
  say in the summary which you used and why.
- **A JD task verb is not a bank bullet.** Mirroring the ad's verbs back reads as fluency you cannot
  defend at interview. Restate the JD duty as the bank fact that covers it and declare the rest as a
  gap.
- **Regenerating a letter for an employer you already wrote for: build from the bank again, do not
  edit the old docx.** In-place edits accumulate — a clause moved into the right paragraph survives in
  the left one too, and stale tenure wording rides along undetected.
- **Probe the claim bank before writing a bullet, not after the render.** Phrases the bank does not
  contain are the ones a reviewer will catch.
- **A multi-entry `patch` anchor inside a `BODY` list duplicates and corrupts.** Replacing a span that
  starts at one `("p", …)` entry and ends at another inserts the new text over both, so the gap
  paragraph ships twice and the surviving string literal loses its closing quote. Anchor ONE entry, or
  read the whole `BODY` block and rewrite it. After any patch to a letter script, re-read the region
  and grep the gap paragraph for a duplicate before rendering.
- **JD fetch walls.** Login-walled board viewjob URLs return a login page (~500 chars, no JD); URLs
  guessed from a slug 404. Fall back to the tracker's `Action Notes & Key Requirements` column and say
  in the letter that the full advert was not available. For government boards, do not fall back at
  all — a mirror of the same posting id exists.
- **An aggregator summary is a lossy copy of the advert.** Its missing "How to Apply" block and
  missing domain specifics are exactly what the gap paragraph and the tailoring need; recovering the
  mirror text after the letter is written means rewriting the whole letter.
- **A path containing `!` or spaces breaks both shell and Word COM.** `python "C:/…!/x.py"` fails with
  `can't open file` because the shell splits it, and Word COM cannot open a `!`-bearing file. `cd` into
  the script's directory and call the bare filename; copy any `!`-bearing file into a quote-free
  scratch name first.
