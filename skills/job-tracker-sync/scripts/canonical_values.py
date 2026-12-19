"""Canonical cell vocabularies for the Job Tracker (INTL/LOCAL).

Single source of truth for every free-text column that previously drifted.
Import CANON and call canon(field, value) before writing a cell.
Documented in references/columns.md — change both together.
"""

# country: ISO-ish abbreviation or common alias -> canonical name
COUNTRY = {
    "UK": "United Kingdom", "U.K.": "United Kingdom", "GB": "United Kingdom",
    "AU": "Australia", "AUS": "Australia",
    "CA": "Canada", "CAN": "Canada",
    "NZ": "New Zealand",
    "US": "United States", "USA": "United States",
    "UAE": "United Arab Emirates",
}

# work type: one token. Arrangement wins when the advert states it; otherwise the
# employment type. Never invent an arrangement.
WORK_TYPE = {
    "On-site": "Onsite", "on site": "Onsite", "On site": "Onsite",
    "Full time": "Full-time", "Full-Time": "Full-time", "Full Time": "Full-time",
    "Part time": "Part-time", "Part Time": "Part-time", "Part-Time": "Part-time",
    "Contractor": "Contract",
}

# source portal aliases -> one label per board family
SOURCE = {
    "sponsorhire.co.uk": "SponsorHire",
    "SponsorHire.co.uk": "SponsorHire",
    "SponsorHire (Adzuna)": "SponsorHire",
    "SponsorHire (Home Office register)": "SponsorHire",
    "SEEK AU": "SEEK Australia", "Seek AU": "SEEK Australia",
    "SEEK": "SEEK Australia", "Seek AU ": "SEEK Australia",
    "Seek NZ": "SEEK New Zealand",
    "482 Jobs Australia": "482jobs.com",
}

# apply channel aliases -> one label per route
CHANNEL = {
    "Direct ATS / board apply": "Employer ATS / careers site",
    "Official ATS / board apply": "Employer ATS / careers site",
    "Company ATS": "Employer ATS / careers site",
    "Native ATS": "Employer ATS / careers site",
    "Direct Apply (Portal)": "Employer ATS / careers site",
    "Official ATS": "Employer ATS / careers site",
    "SEEK": "Apply via SEEK", "SEEK apply": "Apply via SEEK",
    "Apply via SEEK Portal": "Apply via SEEK",
    "Apply via LinkedIn (employer/ATS)": "Apply via LinkedIn",
    "Employer site / Adzuna": "Apply via SponsorHire board",
}

# role cluster: numbered 5-track scheme is canonical
ROLE_CLUSTER = {
    "1. Project and Cost Accounting": "1. Project & Cost Accounting",
    "2. Payroll and HRIS Operations": "2. Payroll & HRIS Operations",
    "2. Payroll & HR Operations": "2. Payroll & HRIS Operations",
    "3. Finance Automation and BI": "3. Finance Automation & BI",
    "4. Treasury and Cash Control": "4. Treasury, Cash & Control",
    "4. Treasury, Cash and Control": "4. Treasury, Cash & Control",
}

# visa pathway: title-case the licence phrase
VISA = {
    "home office licensed sponsor": "Home Office licensed sponsor",
    "Home Office Licensed Sponsor": "Home Office licensed sponsor",
}

# canonical fillers for gaps — never infer a fact, state the absence
NOT_STATED = "Not stated"
HR_NOT_PUBLISHED = "Not published — apply via employer ATS"

FIELDS = {
    "country": COUNTRY, "work_type": WORK_TYPE, "source": SOURCE,
    "channel": CHANNEL, "role_cluster": ROLE_CLUSTER, "visa": VISA,
}


def canon(field, value):
    """Return the canonical form of `value` for `field` (unchanged when unmapped)."""
    v = "" if value is None else str(value).strip()
    return FIELDS[field].get(v, v)


# employmentType (schema.org) -> work type cell; arrangement unknown from JSON-LD
EMP_TYPE = {
    "FULL_TIME": "Full-time (arrangement not stated)",
    "PART_TIME": "Part-time (arrangement not stated)",
    "CONTRACTOR": "Contract (arrangement not stated)",
    "TEMPORARY": "Temporary (arrangement not stated)",
    "INTERN": "Internship (arrangement not stated)",
}


def emp_to_work_type(emp):
    if isinstance(emp, list):
        emp = emp[0] if emp else ""
    return EMP_TYPE.get(str(emp or "").strip(), "Full-time (arrangement not stated)")


if __name__ == "__main__":
    # runnable self-check
    assert canon("country", "UK") == "United Kingdom"
    assert canon("source", "sponsorhire.co.uk") == "SponsorHire"
    assert canon("source", "SponsorHire (Adzuna)") == "SponsorHire"
    assert canon("role_cluster", "3. Finance Automation and BI") == "3. Finance Automation & BI"
    assert canon("visa", "home office licensed sponsor") == "Home Office licensed sponsor"
    assert canon("work_type", "Full time") == "Full-time"
    assert canon("work_type", "Hybrid") == "Hybrid"
    assert canon("channel", "announcement") == "announcement"  # passthrough
    assert emp_to_work_type(["CONTRACTOR"]) == "Contract (arrangement not stated)"
    print("canonical_values self-check ok")
