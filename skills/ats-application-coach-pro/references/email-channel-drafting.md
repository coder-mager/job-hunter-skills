# Email-channel application drafting (HR email → Gmail draft)

Use when a job row carries an HR/recruitment email and the application goes out as an email
with attachments instead of a portal form. `templates/single_role_gmail_draft.py` ships with this
skill: copy it per role — it builds the MIME message, attaches the four files, creates the draft and
reads it back. There is no batch runner in this repo; loop the copy, or write one from it, and keep
the dry-run-then-`--go` shape below.

## Two interpreters (do not mix them)

| Stage | Interpreter | Why |
|---|---|---|
| Render letter / CV `.docx`, export PDF | `<WORD_PYTHON>` | python-docx and Word COM live there |
| Create Gmail draft | `python` (the agent's own interpreter) | `googleapiclient` + `<TOKEN_DIR>/google_token.json` live there |

A single script that does both will fail with `ModuleNotFoundError` on one side. Keep the
render step in its own file and the draft step in its own file, or import lazily inside `--go`.
Never pip-install into <WORD_PYTHON> to "fix" this — the split is the setup.

## Pipeline

1. Filter the tracker to rows with `Application Status = Not Applied` **and** a non-empty
   `HR/Recruitment Email`. Only INTL rows usually qualify; LOCAL rows routinely have none.
2. Cache each JD to a local text file first (`cache/scratch/jd_<date>/<JOB-ID>.txt`). The JD is
   what makes the gap list honest; matching on the role title alone produces vague letters.
3. Build the letter + email body per role from bullets that already exist in `cv_content.json`.
   Resolve bullets by a **unique lowercase substring** and fail loudly on 0 or >1 hits —
   `SystemExit(f"bullet lookup '{sub}' -> {n} hits")`. Never type a bullet from memory; a
   paraphrase that is not in the bank will be caught by `provenance_check` anyway.
4. Verify provenance before sending anything: `letter.provenance_check` must return `ok=True`
   for every role. Bail out with exit 1 rather than emit a letter with an unsupported claim.
5. Dry run, print one row per role, then `--go` to create Gmail drafts.
6. A draft is not an application. Record the draft id and the channel evidence in the tracker's
   `Action Notes` column and keep the status at `Not Applied`; flip to `Applied` only when the
   user confirms they pressed Send. Same split for the sheet: append the note immediately (it
   is cheap and reversible), hold the status flip for the confirmation.
7. **Every reply that reports a draft id ends with an explicit reminder to check it.** The draft is
   the deliverable, not the application: say "open Gmail → Drafts and check `<subject>` — recipient,
   body, and all attachments — before you press Send" and name the draft id again. A pass, a read-back
   and an attachment assert prove the draft *exists in the API*; only the user can see it in their
   own Drafts folder, and an unreviewed draft that sits there is an application that never happened.
   Do not imply it was sent, and do not count it as applied.

## Email body shape (user-approved)

Five blocks, blank line between each, no bullet lists in the body:

1. `Dear <Company> Hiring Team,` + "I am writing to apply for the <Role> role. What your advert
   describes — <JD hook, lowercased, trailing period stripped> — is close to what I do now:
   <bullet 1 clipped>, and <bullet 2 clipped>."
2. Straight gap statement: "To be straight with you about the gaps: I do not have <biggest gap>.
   I would rather say that now than have it surface at interview."
3. Relocation + sponsorship + passport, one sentence, always present.
4. "Attached: my CV, my certificates, and a cover letter that goes into more detail."
5. `Kind regards,` + name + contact line + portfolio URL.

Subject: `Application — <Role> (<Company>)`.

Writing rules that keep it from reading like a template:

- **Every bullet must be traceable to the bank before it is written.** Probe `cv_content.json`
  for the phrases first (see Pitfalls); a bullet assembled from what the role plausibly involves
  (`period-end reports`, `new hires and terminations`) is a claim the CV never made and the
  recruiter can check in one line.

- Clip bank bullets into a sentence: strip the trailing period, lowercase the first letter.
  Do not reflow them into marketing prose — the original duty wording is the evidence.
- The gap paragraph is a list of plain statements (`I do not have …` / `I have no …`), each
  drawn from a requirement the JD actually names. State the counterpart fact where it helps
  ("my payroll is <your country's> statutory payroll for <N> workers"), never a hedge.
- Never say the certificate/qualification exists if it does not. Qualification gaps are the
  most common rejection cause; naming them costs one line and buys credibility.
- **For task-list adverts, count the tasks in the opening sentence.** "Your posting lists eight
  tasks: … Six of the eight I run every month" gives the screener a score out of N in one line
  and makes the gap paragraph the honest remainder. Only use the count when it is literally true
  of the JD — miscounting an eight-item list is the kind of error a recruiter checks in ten
  seconds.

## Single-role, off-tracker posting

When the user pastes an advert with no tracker row, the ask is the letter + draft only — do not
claim a tracker row exists and do not invent one. Say in the summary that the posting is
off-tracker and offer the `JOB-nnn` append as an explicit GO.

**A repost of a seat the sheet already tracks is not off-tracker.** Before deciding, grep the INTL
and LOCAL sheets for the company name (`" ".join(row).lower()`); a row found by that search already
holds the earlier req's eligibility note and deadline, and the job becomes *update that row*,
never an invented `JOB-nnn`. Do not append a duplicate row for a repost of the same employer +
title.

**A board label saying `Applications closed` does not close the email channel — check which
requisition the page is.** Aggregator and third-party snapshots routinely mix two reqs for one
employer: the pasted card carries the newer badge (`Pending LMIA`, a later posting date) while the
dates on the page belong to an earlier req that has already expired. Read `Published on` and
`Applications ends` on the page itself and compare them with the snapshot before deciding: when
the page's own closing date is in the future the role is live; when it is past, say so plainly and
still create the draft to the published HR inbox — a portal close removes the form, not the
inbox, and the employer may be filling the same seat from the new req. State both facts in the
reply (portal closed / inbox open) instead of presenting the application as confirmed-open. When
the posting is already down (`HTTP 410` on the board page, closing date past), say so in the
email's first block instead of pretending it is live: one sentence that the advert has closed,
why you are writing anyway (the sponsorship file may still be open, or a similar seat may come
up), and a line asking that it be forwarded to whoever handles hiring — an email that ignores
the closed state reads as mass-applied. If the only address is a personal free-mail contact from
the ad, say in the summary that its continued monitoring is unverified and name the fallback the
ad published (phone / postal address). If the user happens to have an `apply_engine` helper installed (it is not part of this repo),
`apply_engine/channels/gmail.build_message(...)` and `sender_address(g)` do the MIME/attach work;
otherwise hand-roll `EmailMessage` — see "If the shared Gmail helper is unavailable" below.

## Deliberate downlevel clause

When the role sits well below the candidate's title (bookkeeper vs project accountant), name the
choice in the letter's opening and repeat it in the email's relocation paragraph: applying below
current title on purpose, the reason is a career + master's plan in that country, what matters is
a real job and a team to learn local practice from. It converts the biggest objection
(overqualified, will leave) into a stated intent. One sentence each; no apology, no hedging.

## Letter page fit

Two render paths exist. `templates/cover_letter_render.py` holds the house style in `CANDIDATE`/
`TARGET`/`BODY` and has `count()`/`verify()`/`dump()`. For a one-off letter, a JSON spec +
`docx_create.py` from the separate `productivity/docx` skill is shorter (it is not in this repo —
see `letter-generator-python.md`): blocks of
`{"type":"paragraph","style":"LBody","text":…}` and `{"type":"bullet_list","items":[…]}`,
with `LName` 14 pt bold / `LContact` 9 pt / `LBody` 10.5 pt and A4 margins
`{top:14, bottom:12, left:20, right:20}` mm. Put the prose in module-level constants and assert
the word band in the script before writing the spec, so an over-long draft fails before the
PDF exists.

Render, then measure before attaching — a letter that spills to page 2 or breaks a bullet with
one orphan word reads as careless:

1. `scripts/docx_to_pdf.py <docx>` prints `pages N words M` off Word COM — the page count must be 1.
   Do not use `scripts/page_count.ps1`: it dies with `InvokeMethodOnNull` / `ComputeStatistics` when
   the COM document comes back null, and the export it forces afterwards is what the PDF step needs
   anyway. Copy the docx into a quote-free scratch dir first — Word COM will not open a path with `!`
   or spaces.
2. `scripts/last_line_words.py <pdf>` for one-word last lines.
3. Rasterise page 1 with PyMuPDF at ~110 dpi and `vision_analyze` it with a fixed question list
   (orphan words, broken hyphenated compounds, header block, overflow).
4. Fix by cutting words from the sentence that owns the orphan, not by shrinking margins or
   font. Re-run 1-3 until clean.
5. Gate the PDF text layer, not the page image: `scripts/verify_cover_letter.py <pdf> <date>
   <recipient line> <Re: line> <salutation> <closing>` must exit 0. A spec block rendered with
   the wrong style can silently drop the date, recipient block and salutation while leaving the
   page count and word count untouched — the visual pass looks fine and the letter is unusable.

Hard floors even when the page overflows: body 9.5 pt minimum, side margins 0.8 in (20 mm)
minimum. Top/bottom margins may be tightened (12–16 mm) to buy a line or two; nothing else may.
When the renderer asserts a prose word band (roughly 230–340 words counting paragraphs plus
bullets, not headers/date/salutation), trim the three longest sentences first — trimming one
word per bullet never clears an overflow.

## Attachments

Four parts ship together: `<CV_PDF>`, `<CERTIFICATE_PDF>`, the delivered letter `.docx`
(`<NAME> - <Company> <Role>.docx`, spaced series) **and** its exported `.pdf`.
The letter goes out as both formats — the `.docx` is what a recruiter can edit or re-parse,
the `.pdf` is what survives a font-less viewer. A draft with three parts is missing one: run the
letter through `scripts/docx_to_pdf.py` and attach that PDF too, even when the user only named
"CV + certificate + cover letter".

Verify by read-back, not by trusting the create call. **Read back with `format="full"`; a
`format="metadata"` read carries no `parts` array, so attachment filenames come back as an
empty list and a correct draft looks like it was created with nothing attached.**

```python
res = g.users().drafts().create(userId="me", body={"message": {"raw": raw}}).execute()
back = g.users().drafts().get(userId="me", id=res["id"], format="full").execute()

def walk(p):
    out = [(p["filename"], p.get("body", {}).get("size"))] if p.get("filename") else []
    for c in p.get("parts", []) or []:
        out += walk(c)
    return out

names = {n for n, _ in walk(back["message"]["payload"])}
assert {p.name for p in attachments} == names, names   # equality, not subset: a missing letter PDF passes a subset check
assert back["message"].get("labelIds") == ["DRAFT"]
```

Walk the part tree recursively — a nested `multipart/mixed` hides an attachment from a flat
`payload.parts` scan. Print the per-file size beside each name: a 0-byte or few-KB letter
attachment means the file was attached while still being written.

Then a final sweep: `drafts().list()` must contain every `draft_id` you recorded.

**Before creating one, check whether the draft already exists.** A re-run after a partial
failure (create succeeded, read-back died) leaves a live draft, and a second create puts two
copies of the same application in Drafts. `drafts().list()` → `drafts().get(format="metadata")`
per id → match on `To` + `Subject` (the headers are present in a metadata read even though the
parts are not) → reuse the id instead of creating again.

## No address in the advert: decode the Cloudflare-obfuscated one

Email-only adverts frequently publish no address in the visible text. Aggregator and mirror pages
wrap it in Cloudflare email protection: a `data-cfemail="<hex>"` attribute on a link, or an
`href` to `/cdn-cgi/l/email-protection#<hex>`. The hex is a key byte followed by each address byte
XORed with it:

```js
(() => {
  const m = document.body.innerHTML.match(/data-cfemail="([0-9a-f]+)"/);
  if (!m) return 'notfound';
  const h = m[1].match(/../g).map(x => parseInt(x, 16));
  return h.slice(1).map(x => String.fromCharCode(x ^ h[0])).join('');
})()
```

Take `h[0]` as the key. Decoding with a fixed constant (e.g. `0x41`) only happens to work when the
first byte is that constant — check the result contains `@` and a plausible domain before using it.

When the hex is already in hand (mirror HTML saved, or the browser page shows no `data-cfemail` at
all), decode in `execute_code` rather than driving a browser:

```python
def cfdecode(h):
    key = int(h[:2], 16)
    return ''.join(chr(int(h[i:i+2], 16) ^ key) for i in range(2, len(h), 2))
```

**Corroborate across mirrors before using the decoded address.** Decode the protected hex from at
least two independent mirrors of the same advert; the same address repeating on unrelated domains
is what turns a decode into evidence. If the mirrors disagree, the address is not established — say
so and fall back to the employer's own published inbox from the site's contact block. Note in the
summary that the employer publishes no role-specific HR inbox and the general `info@` is the
channel; a hiring contact seen on LinkedIn without a published address does not change that.

When the advert states applications are by email and refuses phone contact, the decoded address is
the only channel: say so in the summary, and state the bounce risk (a wrong decode leaves no
fallback). Confirm the address in the tracker note alongside the draft id.

## Advert address is a forwarder: confirm the employer and Cc the firm's own inbox

A published apply address on a free mail domain (`@mail.com`, `@gmail.com`, `@outlook.com`) is a
forwarder, not a corporate mailbox — nothing guarantees delivery and it proves nothing about who
the employer is. Before treating the ad's employer name as settled, verify it and find the real
inbox:

1. **Registry check for the legal name.** For a Canadian firm the provincial CPA directory
   (`cpaontario.ca/protecting-the-public/directories/firm/...`) confirms `Firm Status: Active`,
the registered address and the principal. A numbered-corporation acronym in the ad (`EMPC`) is
usually the initials of the principal's professional corporation.
2. **The firm's own site is the authoritative contact block** — open the domain the ad links and
   read `info@` / phone / office address. A second brand site with the same phone and an
   "Founded as <acronym> in <year>" line is the same firm, not a competitor; both inboxes are
   legitimate recipients.
3. **Put the firm's published inboxes in `Cc`, keep the ad's address in `To`.** The `To` is what
   the employer asked for; the Cc is the bounce insurance. Say in the summary which address came
   from the advert and which from the firm's site.
4. **`web_extract` can refuse a company site with `Blocked: URL targets a private or internal
   network address`** (certain newer TLDs resolve into a blocklist; `r.jina.ai` on the same URL
   can return 422). That is the extractor, not the site: recover the contact block from
   `web_search` snippets and third-party profiles (Facebook page, LinkedIn company page, app-store
   listing) which quote the address verbatim, and name the source in the summary.

**When a draft is superseded, create the replacement first and delete the old one only after the
new draft is confirmed present in `drafts().list()`.** Read back `To`, `Cc` and attachment names
with `format="full"` and `assert` the Cc landed — a header set on `EmailMessage` is still a
separate read-back from the body. Deleting first leaves a window with no record of the
application note you already wrote against the old draft id; report the new id and that the old
was removed.

## No address published at all: harvest `mailto:` from the employer's own site

An HR inbox is often published on a page that has nothing to do with the vacancy — a service or
role page, a contact page, a `mailto:` behind a logo. Two traps and one cheap recovery:

- **`web_extract` can refuse a page with `HTTP 422 {"error":"target_wrong_page"}`** when the
  fetched document does not match the requested URL (locale redirect, JS shell, canonical
  rewrite). That is not "no address on the site" — do not conclude the employer publishes none.
- **`curl` sees the raw HTML the extractor rejected**, and the `mailto:` links are usually plain
  there: `curl -sL -A "Mozilla/5.0" <url> | grep -oE '[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}' | sort -u`.
  Run it over the careers page, the role page and the contact page, then pick by role: an
  `hr@` / `recruit@` / `careers@` address on the employer's **own domain** is the recipient;
  `info@` / `sales@` / `leasing@` are general inboxes and are the fallback, named as such.
- **A Cloudflare interstitial returns the challenge page, not the contact block.** A body text of
a few hundred chars mentioning "Just a moment" / "Verifying you are human" is the wall, not an
empty site: wait ~6 s, re-read `document.body.innerText` (or reload once), then extract. Never
report "the site publishes no address" from the challenge text — that conclusion is what sends
the next session hunting a pattern-guessed address.
- **A published address beats every guessed pattern.** Once the address is on the employer's own
  site, the channel is `Direct email (published)` — no `tier in ("pattern","domain unconfirmed")`
  manual gate applies, and the draft can be created. Note where it was found (page URL) in the
  summary so the next session does not re-hunt it.

## No published address: verify a mailbox against the employer's M365 tenant

When the domain's MX points at Microsoft 365 (`<domain>.mail.protection.outlook.com`, SPF
`include:spf.protection.outlook.com`), the tenant can be asked directly whether a given address
exists — before any email is written. This turns a guessed pattern into a verified mailbox and
rules out the share inboxes that do not exist:

```python
import json, urllib.request
def exists(addr):
    body = json.dumps({"Username": addr, "isOtherIdpSupported": True, "checkPhones": False,
        "isRemoteNGCSupported": True, "isCookieBannerShown": False, "isFidoSupported": False,
        "originalRequest": ""}).encode()
    req = urllib.request.Request("https://login.microsoftonline.com/common/GetCredentialType",
        data=body, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    return json.load(urllib.request.urlopen(req, timeout=20)).get("IfExistsResult") == 0
```

Reading it:

- `IfExistsResult == 0` = the address exists in that tenant; any non-zero = it does not. Probe the
  usual prefix list (`accounting`, `accounts`, `accountant`, `admin`, `office`, `info`, `hr`,
  `careers`, `jobs`, `finance`, `payroll`, `reception`, the firm's initials) and keep only the hits.
- `login.microsoftonline.com/getuserrealm.srf` is **not** a mailbox probe: it answers `State 4 /
  UserState 1` for every address on the tenant, including a deliberately fake one. Use it only to
  confirm the tenant exists and read `FederationBrandName`; never to enumerate mailboxes.
- Outbound SMTP cannot confirm anything from this host — port 25 to the MX times out and 465/587
  hang until the timeout. Do not burn a session on an RCPT probe; `GetCredentialType` answers the
  same question in one request.
- Rank the hits by role: on an accounting vacancy `accounting@`/`accounts@` is `To` and `admin@` is
  `Cc`; on a generic application the general inbox is `To`. A verified mailbox is still a *pattern*
  recipient — never call it published, and record the channel as `pattern` / `domain confirmed`.

**A published address outranks every probe.** Read the tracker's `Action Notes` and any mirror's
`How to apply` / `By email` block first — an earlier pass may already have recovered
`christian@<domain>` from the posting, and then that address is `To`, the probe hits are `Cc`, and
no hunt is owed. Run the probe only when nothing is published anywhere.

A dead web presence proves silence, not a closed channel: a GoDaddy parking lander, an empty
Wayback CDX, redacted WHOIS and a listing with no phone or website together say only that the firm
publishes nothing. Check MX, then verify the mailbox — and report the two facts separately ("site
parked" / "mailbox tenant-confirmed") in the summary.

## If the shared Gmail helper is unavailable

`apply_engine/channels/gmail` is not present in every checkout/profile. The stdlib path is
sufficient and was verified end to end: `EmailMessage()` + `set_content(body)` +
`add_attachment(data, maintype='application', subtype='pdf'|'vnd.openxmlformats-officedocument.wordprocessingml.document', filename=...)`,
then `base64.urlsafe_b64encode(bytes(msg)).decode()` into `drafts().create`. Set the attachment
filename explicitly to the file already on disk so the letter name matches the tracker convention.

**Omit `scopes=` when loading the token, or the refresh dies with `invalid_scope`.**
`Credentials.from_authorized_user_file(tok, scopes=["https://www.googleapis.com/auth/gmail.compose"])`
raises `google.auth.exceptions.RefreshError: ('invalid_scope: Bad Request')` because the requested
scope is not in the token's granted set — the profile token holds `gmail.modify`, `gmail.send`,
`gmail.readonly`, `drive`, `spreadsheets`, `calendar`, `documents`, `contacts.readonly` and **not**
`gmail.compose`. Call `Credentials.from_authorized_user_file(tok)` with no `scopes=` argument so the
token's own scopes are used; read the granted list out of the token JSON when in doubt instead of
re-authorising.

## Hard rules

- Gmail channel never sends. Drafts only; the user presses Send.
- "Fabricated cover letter" in user instructions means *generated from the bank*, not invented
  facts. The vault ban on inventing achievements/metrics/credentials stands.
- Tenure wording: `experience_years.json` numbers only. Never round two counts into one: 9 years
  in the specialism plus 11 years in the field is written as both numbers, never as "eleven years
  in <specialism>".
- Several roles can share one HR address (one `jobs@<company>.com` inbox advertising four
  openings). One draft per role is fine; say so in the summary so the user can merge them.
- **Salary is quoted only with its source.** Government board and aggregator mirrors of the same
  posting routinely disagree (e.g. the same requisition at one rate on the national board and a
  higher rate on two private boards). Never pick one silently and never average them: name the
  source beside the figure, or write a range, and tell the user in the summary that the rates
  conflict and no employer confirmation exists. A letter that quotes the wrong rate is a
  credibility problem the recruiter spots in one line.
- **Never write a status value the sheet does not already use.** Read the column's distinct values first (`Applied`, `Withdrawn`, `Not Applied`, `Rejected`, `Not Qualified`, `Expired` on the INTL tracker); a made-up `Draft Ready` breaks the filters and dashboard built on that column. Draft evidence goes in `Action Notes` and the apply-channel column; the status column changes only to an existing value, and only on the user's confirmation that they pressed Send.
- **A terminal status the row already carries is preserved, not overwritten.** A row already `Withdrawn` or `Rejected` from an earlier pass keeps that value while you append the new draft note — and when a wrong value was written, restore it in the same pass and say in the reply which status stayed and why.
- **Re-application on a repost keeps the existing `Applied` status.** When the tracker row is
  already `Applied` from an earlier submission and an aggregator repost reopens the same seat
  with a published HR inbox, apply again but leave `Application Status` alone and append the
  second submission (date, draft id, which requisition it answers, rate) to `Action Notes`.
  Flipping the status to something "new" would erase the first submission's evidence.

## Pitfalls

- **Keep the JD task count in one constant shared by the letter and the email body.** The two
  scripts are separate files with their own prose, so the count drifts: a letter claiming "seven of
  the nine" beside an email claiming "six of them" is checked by the recruiter in one line and
  contradicts itself across two attachments. Define `N_TASKS` / `N_COVERED` once (module in the
  letter script, imported by the draft script) and assert both prose strings contain it.

- **The salutation's name must come from a hiring source.** A director pulled from a corporate
  registry, or a founder line on the About page, is not evidence of who reads applications;
  addressing the letter to that person invents a contact the advert never named. Use
  `Dear Hiring Manager,` unless the advert or the site's own contact page publishes a named
  contact for the role, and say in the summary which of the two you used and why.

- **A JD task verb is not a bank bullet.** `Post journal entries`, `Prepare trial balance`,
  `Calculate fixed assets and depreciation` are the ad's wording; the bank holds
  `month-end closing`, `general ledger reconciliations`, `payroll`. Restate the JD duty as the
  bank fact that actually covers it and declare the rest as a gap — mirroring the JD's verbs
  back reads as fluency you cannot defend at interview.
- **`provenance_check` rejects the tenure sentence** unless the facts string literally contains
  the number: `f"{years} years project accounting {total} years"`. Pass the integers into the
  fact blob explicitly; passing only the JSON bank is not enough.
- **JD fetch walls.** Indeed viewjob URLs return a login page (~500 chars, no JD); SponsorHire
  URLs guessed from the slug 404. Fall back to the tracker's `Action Notes & Key Requirements`
  column and say in the letter that the full advert was not available. For government boards, do
  not fall back at all — a mirror of the same posting id exists (see `jd-discovery.md`).
- **An aggregator summary is a lossy copy of the advert.** Its missing "How to Apply" block and
  missing domain specifics are exactly what the gap paragraph and the tailoring need; recovering
  the mirror text after the letter is written means rewriting the whole letter.
- **Regenerating a letter for an employer you already wrote for: build from the bank again, do not
  edit the old docx.** In-place edits accumulate: a clause moved into the right paragraph survives
  in the left one too (the LMIA sentence shipped twice, in ¶1 and ¶4), and stale tenure wording
  rides along undetected. Extract the old text only to read the delta, then render a fresh file from
  `cv_content.json` bullets plus the current constants, and re-run `provenance_check` on the result.
- Fix the gap-joining sentence, not the test: joining gaps with `; ` produced "I do not have X;
  I do not have Y", which reads as a machine. Use one sentence per gap, alternating
  `I do not have` / `I have no`.
- **Probe the claim bank before writing a bullet, not after the render.** Open `cv_content.json`
  (`experience[].bullets[].text`, `skill_groups[].text`) and run a lowercase substring probe for
  every distinctive phrase the draft bullet would use (`period-end reports`, `new hires and
  terminations`, `payslip portal`, `headcount`). Phrases the bank does not contain are the ones a
  reviewer will catch: rewrite the bullet onto bank wording (`four sites`, `site cash on hand`)
  instead of inventing scope. Same probe for `candidate-facts.md` claims — a probability the bank
  has never stated is not a bullet.
- **A multi-entry `patch` anchor inside a `BODY` list duplicates and corrupts.** Replacing a span
  that starts at one `("p", …)` entry and ends at another inserts the new text over both, so the
  gap paragraph ships twice and the surviving string literal loses its closing quote (the next
  `python3 letter.py` run dies with `SyntaxError`). Anchor ONE entry, or read the whole `BODY` block
  and rewrite it with `write_file`. After any patch to a letter script, re-read the `BODY` region
  and grep the gap paragraph for a duplicate before rendering.

## Scripted sheet write (tracker row update)

A repost or second submission updates an existing tracker row; do it with a small dry-run script,
never by guessing a range.

1. Read the whole tab (`values().get`, `UNFORMATTED_VALUE`), locate the header row by the `Job ID`
   label, then map the target by **column A value**, not by remembered row number — rows shift.
   **Locate the row by employer + title, never by "highest JOB id + 1".** A pre-scored or reposted
   row sits at an arbitrary row of the tab: normalize each row (`lower`, strip punctuation, collapse
   whitespace) and match company **and** role. A hit means *update that row's notes / email /
   channel cells*; appending a second row for the same seat splits the dashboard counts and sends
   the employer two applications. Put the exact-hit check in the script with an early-exit message
   (`ALREADY PRESENT ... -> no append`), not in your head.
2. Before writing, assert the row's identity: `Job ID` equals the target, the employer cell contains
   the company, the title cell contains the role, and `Application Status` is the value you expect
   (`Applied` on a repost). A guard that fails here is what stops an edit landing on the wrong row.
3. Print every `SET <range> -> <value>` line and exit unless `--commit` is passed. Then read back
   each written cell with `batchGet` and assert it landed.
4. **Never overwrite a numeric cell with prose.** The Deadline column holds a Google date serial
   (a bare 5-digit integer); writing `"2026-12-20 (mirror states 2027-11-26)"` over it destroys the
   parsing the Dashboard formulas depend on. Put conflicting dates in the notes column and leave the
   serial untouched — drop that range from the batch entirely rather than rewriting it in place.
5. Draft evidence (draft id, attachments, channel) goes in the note / apply-channel columns; the
   status stays as it was.
- **A path containing `!` or a space is never passed as a script argument.** `python "<dir>/x.py"`
  fails with `can't open file` because the shell splits it, and Word COM cannot open a `!`-bearing
  file at all. So: `cd` into the script's directory and call the bare filename, and copy any
  `!`-bearing file into a quote-free scratch dir before `docx_to_pdf.py` exports it.