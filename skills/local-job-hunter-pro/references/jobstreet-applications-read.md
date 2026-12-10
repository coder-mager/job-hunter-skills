# Reading Jobstreet/Seek Application History

How to open a user's Jobstreet account and read which jobs they have applied to (for syncing the status column of Job Tracker).

## Login flow (know before driving the browser)

- Jobstreet (id.jobstreet.com) authenticates via Seek's Auth0 login host `login.seek.com`. The sign-in page offers Google/Facebook/Apple SSO or an email sign-in code ("Email me a sign in code").
- The applications page `id.jobstreet.com/applications` returns **404 when not authenticated** (it is not a public page). Do not treat the 404 as a wrong URL; the fix is to log in first, then navigate to the "Job applications" link in the footer (ref: Job seekers → Job applications).
- Let the user log in themselves. Do not ask them to type a password to you. If they cannot use the agent's visible browser, offer the **email sign-in code** path: user gives their email, click "Email me a sign in code", user relays the code, agent enters it.
- **Email redaction pitfall:** the Hermes platform redacts private email addresses in chat (the user's email arrives as the literal string `[EMAIL_REDACTED]`). If the agent types an email from chat into the form, the field gets that literal placeholder (16 chars, no `@`), which fails form validation ("Invalid email address") and the sign-in code never sends. Do NOT attempt to drive the email field with an address taken from chat; the user must type it directly into the visible browser.
- **Cloudflare Turnstile:** the Seek login page embeds a "Verify you are human" Turnstile checkbox (iframe) that cannot be reliably auto-clicked/auto-passed. Combined with the redaction pitfall, the reliable path is manual login by the user in a visible browser; do not promise the agent can complete the email-code flow unattended.

## Browser prerequisite (real-profile lock)

The agent browser reuses the real Edge profile. If Edge is already open, the profile is locked and navigation fails with "edge is running and has its profile locked". Release it with:

```bash
taskkill /F /IM msedge.exe
```

(in git-bash on Windows use single-slash `/F`, not `//F` — the double-slash form is rejected by `taskkill`). Then retry navigation. This kills the user's tabs, so confirm before running.
- **Edge vs Chrome:** only the real Edge profile (the one `browser.use_real_profile: true` reads) carries a login the agent can read. Opening Chrome for the user to log in does not help — the session won't transfer. Do not launch a browser the agent can't read.

## Desktop preview pane fallback

The `desktop_preview` pane is the intended place for the user to log in manually. If it opens but `desktop_preview action=read` reports "No preview tab answered / bridge timed out", the desktop app version is older than the backend — fall back to the email sign-in code flow instead of insisting on the pane.
- **Root cause of a dead pane:** the bridge timeout is usually a symptom of a broken/incomplete Hermes update (source-update failing, `OpenAI SDK (missing)` in `hermes doctor`, old desktop app vs newer backend), not a config toggle. Diagnose with `hermes doctor` and finish the update (`hermes update`) before expecting the pane to work; the agent cannot flip a setting to fix a version mismatch.

## After login

Confirm session is live (page shows the user's account, not "Sign in"), then read the applications list. Summarize company + role + date applied + status for the spreadsheet update; do not fabricate applications.
