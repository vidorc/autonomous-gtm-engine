# VAERØX Growth OS — MVP

A local-first command centre for VAERØX prospecting, client projects, account research, evidence review and content drafts.

This is deliberately a separate module so the existing experimental scripts remain untouched.

## What this MVP does

- Tracks agency/startup prospects and client organisations.
- Tracks client projects and their ICP/geography/brief.
- Stores researched target accounts for each project.
- Stores contacts with their public source and verification state.
- Stores evidence-backed signals with source URLs, dates, excerpts and confidence.
- Exports only reviewed accounts with verified public contact details and verified evidence.
- Tracks sales activities and follow-up dates.
- Saves platform-specific content drafts.

## Local setup

From the repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r vaerox_os/requirements.txt
streamlit run vaerox_os/app.py
```

On Windows PowerShell, activate with:

```powershell
.venv\Scripts\Activate.ps1
```

The database is created at `vaerox_os/data/vaerox_os.db` by default. It is ignored by Git. To use another path, set `VAEROX_OS_DB`.

## First workflow: a client research project

1. Open **CRM** and add the client organisation.
2. Open **Projects** and create a project with the target ICP, geography and brief.
3. Open **Research Desk** and add target organisations.
4. Add the principal/director or other relevant contact. Record the public source URL and mark it publicly listed only when the source actually displays the detail.
5. Add one or more signals. Each signal must have a source URL. Keep the excerpt/date so a reviewer can verify it.
6. Mark the contact and evidence as verified only after opening the source and checking it.
7. Change the account's delivery status to **approved** only after the full record has been reviewed.
8. Open **Export** and download the approved records.

The import template is at `templates/research_import_template.csv`. The Research Desk supports batch CSV imports. Imported evidence and contacts stay unverified until you inspect their source URLs.

## Data quality rules

- Never guess email addresses or phone numbers.
- A domain with MX records is not proof that a named person owns an email address.
- Never invent LinkedIn profile URLs.
- Keep the original source URL and the date observed for every signal.
- Distinguish an observed fact from an interpretation.
- Keep unverified evidence out of client exports.
- Keep client data local; do not commit the SQLite database, credentials or customer-specific prospect lists to this public repository.
- The app does not send emails, DMs, connection requests or posts. Outreach and publishing remain manual/approved actions.

## Current scope

This is the operating core, not the full automation suite. Next modules should be added in this order:

1. CSV import and evidence extraction helpers.
2. A source-specific research runner for the first live client brief (see `templates/school_erp_project_brief.md`).
3. Draft generation through a local OpenAI-compatible LLM endpoint, with citations/evidence supplied as input.
4. Content repurposing from approved field notes.
5. Scheduled jobs and approved integrations.

Do not add broad scraping or automated sending before data quality, source permissions, suppression and review controls are in place.
