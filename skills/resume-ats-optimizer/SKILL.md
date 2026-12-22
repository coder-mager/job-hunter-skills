---
name: resume-ats-optimizer
description: Use when a CV needs checking against one job description. Scores keyword coverage, flags parse-breaking format defects, separates hard blockers from the percentage.
version: "3.1.0"
author: "Wira (generalized for public reuse)"
license: "MIT"
metadata:
  hermes:
    tags: [career, cv, ats, keyword-coverage, resume]
    related_skills: [ats-application-coach-pro, job-tracker-sync]
---

# Resume ATS Optimizer

## When to Use This Skill

Use this skill when the user wants to:
- Optimize their resume for Applicant Tracking Systems (ATS)
- Check if their resume will pass automated screening
- Understand why their applications aren't getting responses
- Mentions keywords like: "ATS", "not getting interviews", "resume not working", "optimize resume", "keyword optimization"

Also use when the user provides a resume file and mentions they're applying to jobs.

## Core Capabilities

- Parse resume and test ATS compatibility
- Extract and analyze keywords against job descriptions
- Identify formatting issues that break ATS parsers
- Calculate match scores between resume and job postings
- Suggest keyword additions and placements
- Generate ATS-friendly formatting recommendations

## The honest framing

ATS does not "reject 75% of resumes" — that number is folklore with no published
source. What is verifiable: ATS parses structure and ranks by keyword match, so a resume
whose text does not parse, or that never names the requirement, is invisible to the search
that a recruiter runs. Say that instead of quoting a statistic.

Ranking is also employer-specific: the same resume scores differently in Workday,
Greenhouse, Lever and Taleo. Never present a match score as a pass/fail gate — it is a
coverage estimate against one job description.

## ATS Compatibility Checklist

### File Format
- ✅ Use .docx or .pdf (not .pages, .odt)
- ✅ PDF must be text-based, not scanned image
- ✅ File name: `FirstName_LastName_Resume.pdf`

### Font & Formatting
- ✅ Standard fonts: Arial, Calibri, Georgia, Times New Roman
- ✅ Font size: 10-12pt for body, 14-16pt for headers
- ✅ No text boxes, tables, or columns
- ✅ No headers/footers (put contact info in body)
- ✅ No images, graphics, or charts
- ✅ Consistent date formats (MM/YYYY)
- ✅ Standard bullet points (•, -, *)

### Section Headers
Use standard, recognizable headers:
- ✅ "Professional Experience" or "Work Experience" (not "Where I've Been")
- ✅ "Education" (not "Academic Background")
- ✅ "Skills" (not "Core Competencies")
- ✅ "Summary" or "Professional Summary"

### Contact Information
```
First Last
email@example.com | phone | LinkedIn: linkedin.com/in/handle
City, Country
```

NOT in header/footer, and avoid:
- ❌ Tables for contact info
- ❌ Special characters in email
- ❌ Multiple phone numbers
- ❌ Full mailing address (city/country is enough)

## Keyword Optimization Process

### Step 1: Extract Job Description Keywords

Identify three types of keywords:

**Hard Skills (Technical)** — languages, tools/platforms, certifications, methodologies.

**Soft Skills** — leadership, collaboration, stakeholder management.

**Industry Terms** — sector vocabulary, business metrics, domain acronyms.

### Step 2: Match Analysis

For each keyword in job description:
1. Check if exact phrase appears in resume
2. Check for synonyms or variations
3. Count frequency of mention
4. Note location (summary, experience, skills)

### Step 3: Calculate Match Score

```
Match Score = (Keywords Matched / Total Required Keywords) × 100
```

**Compute it, do not eyeball it:** `scripts/ats_coverage.py` does the counting, the format audit and
the blocker scan deterministically. Keyword matching is where a human report goes wrong — write
followed by "financial reporting" is a real hit, "account" inside "accounting" is a false one, and a
hyphenated `Power-BI` must count as `power bi`.

```bash
python scripts/ats_coverage.py --resume CV.pdf --jd jd.txt --keywords kw.txt   # human report
python scripts/ats_coverage.py --resume CV.docx --jd jd.txt --keywords kw.txt --json
python scripts/ats_coverage.py --selftest                                     # 10 cases
```

The keyword list is **an input you build from the JD, never extracted automatically**: an
auto-extracted list is nouns the JD mentions, so every "missing" keyword it reports is a guess and
the percentage is arithmetic on a guess. One term per line, `#` for comments.

Exit codes: `0` report produced, `2` unusable input — a missing file, a non-`.docx`/`.pdf` resume, a
PDF whose pages have no text layer (a scan scores as an empty resume), a `.docx` with almost no
body text (content sits in tables or boxes), or an empty keyword list (which would score every
resume 0% and every resume 100%). A script that reported `0%` in those cases would be inventing a
finding; it refuses instead.

The report also lists **format defects** the parser can see mechanically: tables, text boxes, text
in the header/footer, a multi-column section.

**This is a keyword-coverage score, not the job-fit score.** Coverage answers "would this JD's
search terms find my resume"; fit answers "is this a job I should apply to". The fit score (the
5-dimension rubric, col N in the tracker) belongs to `job-tracker-sync` and is computed by
`scripts/score_match.py`; never write this coverage number into a tracker row and never present
this one as a pass/fail gate. Report both when both are useful, each labelled.

Target 80%+ coverage for a strong match. Mandatory-licence keywords (`must be ACA/CPA/RN`, language
requirements) are blockers, not percentages — flag them separately and never let a high
average hide one.

### Step 4: Keyword Placement Strategy

**Priority 1: Professional Summary** — 5–8 most important keywords, used naturally in 3–4 sentences.

**Priority 2: Skills Section** — explicit list, grouped, exact phrasing from the JD.

**Priority 3: Experience Bullets** — achievements that contain the keyword; never force it.

**Density:** critical keywords 2–4 times, important 1–2 times. No stuffing, no invented synonyms.

## Hard rules (non-negotiable)

- **Never invent experience, tools, metrics, credentials or dates to satisfy a keyword.** If the
  requirement is missing, the output is a gap, not a fabricated bullet. Keyword optimization
  re-words what exists; it never adds what does not.
- **Never claim a system the candidate has not used.** Adjacent knowledge may be described as
  adjacent ("reporting in Excel and Google Sheets, ERP data extraction"), never renamed into the
  tool the JD asks for.
- **Quote before/after as real strings from the resume.** If you cannot locate the original line,
  say so and ask for the file instead of paraphrasing from memory.
- **Scores are relative to one JD.** State the JD source and date in the report header.

## Analysis Output Format

```markdown
# ATS COMPATIBILITY REPORT

Job: <title> @ <employer> — source: <URL> — <date>

## Overall Score: [X]/100

### File Format Check
- Format: [DOCX/PDF]
- Text extraction: [Success/Failed]
- File size: [X KB/MB]

### Formatting Issues
✅ No tables or columns detected
❌ Contact info in header (move to body)

### Keyword Analysis

**Critical Keywords (Must Have):**
✅ <keyword> — found 3x
❌ <keyword> — MISSING (mentioned 5x in JD)

**Match Score: 65%** — target 80%+

### Recommended Changes
1. Add missing keywords (with exact placement)
2. Fix formatting (specific element)
3. Strengthen existing keywords (before → after)

### Estimated New Match Score: 85%
```

## Common ATS Failure Patterns

1. **Creative formatting** — multi-column layouts, skill bars, text in boxes → single column, text-only.
2. **Unconventional section names** — "My Journey" → "Experience".
3. **Missing keywords** — paraphrase instead of the JD's exact term.
4. **Keyword stuffing** — "Python, Python programming, Python expert" → one entry, real usage in bullets.

## Industry-Specific Considerations

- **Tech** — languages, frameworks, portfolio links in Skills, certs.
- **Business/Finance** — software proficiency (Excel, ERP, BI), certifications, metrics vocabulary.
- **Healthcare** — licences mandatory, clinical systems, compliance keywords.
- **Marketing** — platforms, channels, measurable outcomes.

## Edge Cases

- **Career changers** — transferable skills, keywords from the TARGET industry, possibly two versions.
- **Recent graduates** — Education carries keywords; coursework, projects, internships count.
- **Executive** — ATS still applies; strategic scope, P&L size, team size.
- **Employment gaps** — years only if it helps; freelance/volunteer only if genuinely done.

## Implementation Checklist

1. Scan resume for ATS compatibility issues
2. Analyze JD for required keywords
3. Calculate current match score
4. Identify specific missing keywords
5. Suggest exact placements
6. Flag formatting problems
7. Provide before/after from the real file
8. Re-score after changes
9. Verify file format and naming
10. State plainly what remains a gap

## Success Metrics

- 80%+ keyword coverage for the target JD
- All sections parse (no lost text)
- Zero formatting errors
- Every claim traceable to a real line in the resume