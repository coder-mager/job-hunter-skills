"""Single-role email application -> Gmail draft (never sends).

Copy to a scratch dir, edit the CONFIG block, then:

    python single_role_gmail_draft.py         # dry run: prints to/subject/attachments
    python single_role_gmail_draft.py --go    # creates the draft, verifies, never sends

Run it with the interpreter that has `googleapiclient` plus your profile token.
The letter .docx/.pdf must already exist and be verified one-page before this runs.
"""
import argparse
import base64
import os
import sys
from email.message import EmailMessage
from pathlib import Path

# ---------------------------------------------------------------- edit per role
TO = "hr@employer.example"                 # a real, published address or a status string
COMPANY = "Employer Name"
TITLE = "Bookkeeper"

CANDIDATE = "Full Name"                   # no angle brackets: Windows rejects < > in filenames
HEADLINE = "Your current title"
CONTACT = "City, Country | phone | email"
LINKS = "linkedin URL | portfolio URL"

CV_PDF = Path(os.environ["CV_PDF"])
CERT_PDF = Path(os.environ["CERTIFICATE_PDF"])       # omit from ATT if you have none
LETTER = Path(os.environ["LETTERS_DIR"]) / f"{CANDIDATE} - {COMPANY} {TITLE}.docx"
LETTER_PDF = LETTER.with_suffix(".pdf")

ATT = [CV_PDF, CERT_PDF, LETTER, LETTER_PDF]

BODY = f"""Dear {COMPANY} Hiring Team,

<opening: role + where it was advertised + closing date, then the CV evidence that answers the
JD's own verbs, then the standing coded-system line.>

<gap paragraph: one sentence per absence, alternating 'I do not have' / 'I have no', ending on
one transfer-mechanics sentence (productive ramp in weeks, not months).>

I am based in <city>. I would need employer work permit sponsorship, I hold a valid passport, and
I can begin visa processing immediately. <deliberate downlevel sentence when the ad is below the
current title.>

Thank you for reading. I would welcome a conversation.

Kind regards,

{CANDIDATE}
{HEADLINE}
{CONTACT}
{LINKS}
"""
# ----------------------------------------------------------------------------

TOKEN = Path(os.environ.get("TRACKER_TOKEN", "~/.config/jobhunt/google_token.json")).expanduser()
SCOPES = ["https://www.googleapis.com/auth/gmail.modify"]


def build_message(to, company, title, body, attachments, me):
    m = EmailMessage()
    m["To"], m["From"] = to, me
    m["Subject"] = f"Application - {title} ({company})"
    m.set_content(body)
    for p in attachments:
        sub = "pdf" if p.suffix.lower() == ".pdf" else \
              "vnd.openxmlformats-officedocument.wordprocessingml.document"
        m.add_attachment(p.read_bytes(), maintype="application", subtype=sub, filename=p.name)
    return m


def sender_address(g):
    return g.users().getProfile(userId="me").execute()["emailAddress"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--go", action="store_true")
    a = ap.parse_args()

    for p in ATT:
        assert p.is_file(), f"missing {p}"

    if not a.go:
        print("DRY RUN")
        print("to:", TO)
        print("subject:", f"Application - {TITLE} ({COMPANY})")
        print("body words:", len(BODY.split()))
        print("attachments:", [p.name for p in ATT])
        return 0

    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build as gbuild

    g = gbuild("gmail", "v1", credentials=Credentials.from_authorized_user_file(
        str(TOKEN), scopes=SCOPES))
    me = sender_address(g)
    assert me, "no sender address"

    # Reuse an existing draft for the same To+Subject before creating another one:
    # a re-run after a partial failure otherwise leaves two copies in Drafts.
    subj = f"Application - {TITLE} ({COMPANY})"
    for d in g.users().drafts().list(userId="me", maxResults=100).execute().get("drafts", []):
        meta = g.users().drafts().get(userId="me", id=d["id"], format="metadata").execute()
        hdr = {h["name"]: h["value"]
               for h in meta["message"]["payload"].get("headers", [])}
        if hdr.get("Subject") == subj and hdr.get("To", "").lower() == TO.lower():
            print("reusing draft", d["id"], "-- already exists")
            return 0

    msg = build_message(TO, COMPANY, TITLE, BODY, ATT, me)
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    did = g.users().drafts().create(
        userId="me", body={"message": {"raw": raw}}).execute()["id"]

    # Read back with format="full" - a metadata read carries no parts array.
    back = g.users().drafts().get(userId="me", id=did, format="full").execute()

    def walk(p):
        out = [(p["filename"], p.get("body", {}).get("size"))] if p.get("filename") else []
        for c in p.get("parts", []) or []:
            out += walk(c)
        return out

    got = walk(back["message"]["payload"])
    names = {n for n, _ in got}
    # equality, not subset: a missing letter PDF passes a subset check
    assert {p.name for p in ATT} == names, f"attachment mismatch: {sorted(names)}"
    hdr = {h["name"]: h["value"] for h in back["message"]["payload"]["headers"]}
    print(f"DRAFT id={did}")
    print("from:", me)
    print("to:", hdr.get("To"))
    print("subject:", hdr.get("Subject"))
    print("labels:", back["message"].get("labelIds"))
    print("attachments:", got)
    print("nothing sent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
