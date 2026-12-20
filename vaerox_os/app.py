from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from db import execute, init_db, query

st.set_page_config(page_title="VAERØX Growth OS", page_icon="V", layout="wide")
init_db()

ORG_TYPES = ["prospect", "agency_prospect", "startup_prospect", "client", "partner", "target_account"]
PROJECT_STATUSES = ["active", "paused", "completed", "cancelled"]
ACCOUNT_STATUSES = ["researching", "needs_review", "approved", "rejected", "delivered"]
VERIFICATION = ["pending", "verified", "rejected"]


def org_options(orgs: list[dict[str, Any]]) -> dict[str, int]:
    return {f"{o['name']} · {o.get('website') or 'no website'} · #{o['id']}": o["id"] for o in orgs}


def project_options(projects: list[dict[str, Any]]) -> dict[str, int]:
    return {f"{p['name']} · {p['client_name']} · #{p['id']}": p["id"] for p in projects}


def account_options(accounts: list[dict[str, Any]]) -> dict[str, int]:
    return {f"{a['name']} · {a.get('city') or ''}, {a.get('state') or ''} · #{a['project_account_id']}": a["project_account_id"] for a in accounts}


def metric(label: str, value: int) -> None:
    st.metric(label, value)


def load_projects() -> list[dict[str, Any]]:
    return query(
        """
        SELECT p.*, o.name AS client_name
        FROM projects p JOIN organizations o ON o.id = p.client_organization_id
        ORDER BY p.created_at DESC
        """
    )


def load_project_accounts(project_id: int) -> list[dict[str, Any]]:
    return query(
        """
        SELECT pa.id AS project_account_id, pa.delivery_status, pa.fit_status, pa.fit_notes,
               o.id AS organization_id, o.name, o.website, o.city, o.state, o.country, o.segment
        FROM project_accounts pa
        JOIN organizations o ON o.id = pa.organization_id
        WHERE pa.project_id = ?
        ORDER BY pa.created_at DESC
        """,
        (project_id,),
    )



def _cell(row: pd.Series, key: str) -> str | None:
    value = row.get(key)
    if value is None or pd.isna(value):
        return None
    cleaned = str(value).strip()
    return cleaned or None


def import_research_csv(project_id: int, frame: pd.DataFrame) -> dict[str, int]:
    """Import account/contact/evidence rows as unverified records; never auto-approve."""
    if "company_name" not in frame.columns:
        raise ValueError("CSV must contain a company_name column.")

    stats = {"accounts": 0, "contacts": 0, "evidence": 0, "skipped": 0}
    for _, row in frame.iterrows():
        name = _cell(row, "company_name")
        if not name:
            stats["skipped"] += 1
            continue

        website = _cell(row, "website")
        city = _cell(row, "city")
        state = _cell(row, "state")
        country = _cell(row, "country") or "India"
        segment = _cell(row, "segment")
        fit_notes = _cell(row, "fit_notes")

        existing = query(
            "SELECT id FROM organizations WHERE lower(website)=lower(?) LIMIT 1",
            (website,),
        ) if website else []
        if not existing:
            existing = query(
                """SELECT id FROM organizations
                   WHERE lower(name)=lower(?)
                     AND COALESCE(lower(city), '')=COALESCE(lower(?), '')
                   LIMIT 1""",
                (name, city),
            )

        if existing:
            organization_id = existing[0]["id"]
            execute(
                """UPDATE organizations
                   SET website=COALESCE(website, ?),
                       city=COALESCE(city, ?),
                       state=COALESCE(state, ?),
                       country=COALESCE(country, ?),
                       segment=COALESCE(segment, ?),
                       updated_at=CURRENT_TIMESTAMP
                   WHERE id=?""",
                (website, city, state, country, segment, organization_id),
            )
        else:
            organization_id = execute(
                """INSERT INTO organizations(name, website, org_type, segment, city, state, country)
                   VALUES (?, ?, 'target_account', ?, ?, ?, ?)""",
                (name, website, segment, city, state, country),
            )

        link = query(
            "SELECT id FROM project_accounts WHERE project_id=? AND organization_id=?",
            (project_id, organization_id),
        )
        if link:
            project_account_id = link[0]["id"]
            if fit_notes:
                execute(
                    """UPDATE project_accounts SET fit_notes=COALESCE(fit_notes, ?),
                       updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                    (fit_notes, project_account_id),
                )
        else:
            project_account_id = execute(
                "INSERT INTO project_accounts(project_id, organization_id, fit_notes) VALUES (?, ?, ?)",
                (project_id, organization_id, fit_notes),
            )
            stats["accounts"] += 1

        contact_name = _cell(row, "contact_name")
        contact_source = _cell(row, "contact_source_url")
        email = _cell(row, "public_email")
        phone = _cell(row, "public_phone")
        if contact_name and contact_source and (email or phone):
            known_contact = query(
                """SELECT id FROM contacts
                   WHERE organization_id=? AND lower(full_name)=lower(?)
                     AND COALESCE(email, '')=COALESCE(?, '')
                   LIMIT 1""",
                (organization_id, contact_name, email),
            )
            if not known_contact:
                execute(
                    """INSERT INTO contacts(organization_id, full_name, title, email, phone,
                       source_url, publicly_listed, verification_status)
                       VALUES (?, ?, ?, ?, ?, ?, 1, 'unverified')""",
                    (organization_id, contact_name, _cell(row, "contact_title"),
                     email, phone, contact_source),
                )
                stats["contacts"] += 1

        signal_summary = _cell(row, "signal_summary")
        signal_url = _cell(row, "signal_source_url")
        if signal_summary and signal_url:
            known_evidence = query(
                """SELECT id FROM evidence
                   WHERE project_account_id=? AND source_url=? AND summary=? LIMIT 1""",
                (project_account_id, signal_url, signal_summary),
            )
            if not known_evidence:
                execute(
                    """INSERT INTO evidence(project_account_id, signal_type, summary, source_url,
                       source_date, excerpt, confidence, verification_status)
                       VALUES (?, ?, ?, ?, ?, ?, 0.5, 'pending')""",
                    (project_account_id, _cell(row, "signal_type") or "Other",
                     signal_summary, signal_url, _cell(row, "signal_source_date"),
                     _cell(row, "evidence_excerpt")),
                )
                stats["evidence"] += 1

    return stats


def overview() -> None:
    st.title("VAERØX Growth OS")
    st.caption("One place for acquisition, client projects, evidence-backed research and content drafts.")
    cols = st.columns(5)
    counts = [
        ("Organisations", "SELECT COUNT(*) AS n FROM organizations"),
        ("Active projects", "SELECT COUNT(*) AS n FROM projects WHERE status='active'"),
        ("Research accounts", "SELECT COUNT(*) AS n FROM project_accounts"),
        ("Needs review", "SELECT COUNT(*) AS n FROM project_accounts WHERE delivery_status='needs_review'"),
        ("Follow-ups due", "SELECT COUNT(*) AS n FROM activities WHERE follow_up_at IS NOT NULL AND date(follow_up_at) <= date('now')"),
    ]
    for col, (label, sql) in zip(cols, counts):
        with col:
            metric(label, query(sql)[0]["n"])

    st.subheader("Next actions")
    due = query(
        """
        SELECT a.id, o.name AS organisation, a.channel, a.activity_type, a.summary,
               a.next_step, a.follow_up_at
        FROM activities a
        LEFT JOIN organizations o ON o.id = a.organization_id
        WHERE a.follow_up_at IS NOT NULL AND date(a.follow_up_at) <= date('now')
        ORDER BY a.follow_up_at ASC LIMIT 20
        """
    )
    if due:
        st.dataframe(pd.DataFrame(due), use_container_width=True, hide_index=True)
    else:
        st.info("No follow-ups are due. Add call notes and next steps in CRM.")

    st.subheader("Recent projects")
    projects = load_projects()
    if projects:
        st.dataframe(pd.DataFrame(projects)[["name", "client_name", "service_type", "geography", "status", "created_at"]], use_container_width=True, hide_index=True)
    else:
        st.info("Add your first client and project to get started.")


def crm_page() -> None:
    st.title("CRM")
    st.caption("Track prospects, clients, people and follow-ups. No automatic outreach is sent.")

    with st.expander("Add organisation", expanded=False):
        with st.form("add_org", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Organisation name *")
            website = c2.text_input("Website")
            org_type = c1.selectbox("Type", ORG_TYPES)
            segment = c2.text_input("Segment / niche")
            city = c1.text_input("City")
            state = c2.text_input("State / region")
            source_url = st.text_input("Public source URL")
            notes = st.text_area("Notes")
            submitted = st.form_submit_button("Save organisation")
            if submitted:
                if not name.strip():
                    st.error("Organisation name is required.")
                else:
                    try:
                        execute(
                            """INSERT INTO organizations(name, website, org_type, segment, city, state, source_url, notes)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                            (name.strip(), website.strip() or None, org_type, segment.strip() or None,
                             city.strip() or None, state.strip() or None, source_url.strip() or None, notes.strip() or None),
                        )
                        st.success("Organisation saved.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not save organisation: {exc}")

    orgs = query("SELECT * FROM organizations ORDER BY created_at DESC")
    if orgs:
        st.subheader("Organisations")
        st.dataframe(pd.DataFrame(orgs), use_container_width=True, hide_index=True)

    if orgs:
        choices = org_options(orgs)
        with st.expander("Add contact", expanded=False):
            with st.form("add_contact", clear_on_submit=True):
                org_label = st.selectbox("Organisation", list(choices))
                full_name = st.text_input("Full name *")
                title = st.text_input("Role / title")
                email = st.text_input("Email (only when publicly listed)")
                phone = st.text_input("Phone (only when publicly listed)")
                linkedin = st.text_input("LinkedIn profile URL")
                contact_source = st.text_input("Source URL showing this contact detail")
                publicly_listed = st.checkbox("I checked that the source publicly lists this detail")
                verified = st.checkbox("I personally verified the source and detail")
                notes = st.text_area("Contact notes")
                submitted = st.form_submit_button("Save contact")
                if submitted:
                    if not full_name.strip():
                        st.error("Full name is required.")
                    elif (email.strip() or phone.strip()) and not (publicly_listed and contact_source.strip()):
                        st.error("Provide the public source URL and confirm the detail is publicly listed.")
                    else:
                        execute(
                            """INSERT INTO contacts(organization_id, full_name, title, email, phone, linkedin_url,
                               source_url, publicly_listed, verification_status, notes)
                               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                            (choices[org_label], full_name.strip(), title.strip() or None, email.strip() or None,
                             phone.strip() or None, linkedin.strip() or None, contact_source.strip() or None,
                             int(publicly_listed), "verified" if verified else "unverified", notes.strip() or None),
                        )
                        st.success("Contact saved.")
                        st.rerun()

    contacts = query(
        """SELECT c.id, o.name AS organisation, c.full_name, c.title, c.email, c.phone,
                  c.linkedin_url, c.source_url, c.publicly_listed, c.verification_status
           FROM contacts c JOIN organizations o ON o.id = c.organization_id
           ORDER BY c.created_at DESC"""
    )
    if contacts:
        st.subheader("Contacts")
        st.dataframe(pd.DataFrame(contacts), use_container_width=True, hide_index=True)

    if orgs:
        with st.expander("Log interaction / follow-up", expanded=False):
            with st.form("log_activity", clear_on_submit=True):
                org_label = st.selectbox("Organisation", list(choices), key="activity_org")
                channel = st.selectbox("Channel", ["LinkedIn", "Email", "Call", "X", "Reddit", "Facebook", "Other"])
                activity_type = st.selectbox("Activity", ["first_contact", "reply", "call", "demo", "proposal", "delivery_update", "other"])
                summary = st.text_area("What happened? *")
                next_step = st.text_input("Next step")
                follow_up_raw = st.text_input("Follow-up date (YYYY-MM-DD, optional)")
                submitted = st.form_submit_button("Log interaction")
                if submitted:
                    if not summary.strip():
                        st.error("Add a short interaction summary.")
                        st.stop()
                    follow_up_value = None
                    if follow_up_raw.strip():
                        try:
                            follow_up_value = date.fromisoformat(follow_up_raw.strip()).isoformat()
                        except ValueError:
                            st.error("Use YYYY-MM-DD for the follow-up date.")
                            st.stop()
                        execute(
                            """INSERT INTO activities(organization_id, channel, activity_type, summary, next_step, follow_up_at)
                               VALUES (?, ?, ?, ?, ?, ?)""",
                            (choices[org_label], channel, activity_type, summary.strip(), next_step.strip() or None, follow_up_value),
                        )
                        st.success("Interaction logged.")
                        st.rerun()


def projects_page() -> None:
    st.title("Client projects")
    orgs = query("SELECT * FROM organizations WHERE org_type IN ('prospect', 'agency_prospect', 'startup_prospect', 'client', 'partner') ORDER BY name")
    if not orgs:
        st.info("Add the customer organisation in CRM first, then create its project.")
        return
    choices = org_options(orgs)
    with st.form("add_project", clear_on_submit=True):
        client_label = st.selectbox("Client", list(choices))
        name = st.text_input("Project name *")
        service_type = st.selectbox("Service", ["Account intelligence", "Outbound infrastructure", "GTM systems audit", "Other"])
        geography = st.text_input("Target geography")
        icp = st.text_area("Ideal customer profile")
        brief = st.text_area("Client brief / exact deliverables")
        submitted = st.form_submit_button("Create project")
        if submitted:
            if not name.strip():
                st.error("Project name is required.")
            else:
                execute(
                    """INSERT INTO projects(client_organization_id, name, service_type, geography, ideal_customer_profile, brief)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (choices[client_label], name.strip(), service_type, geography.strip() or None,
                     icp.strip() or None, brief.strip() or None),
                )
                st.success("Project created.")
                st.rerun()

    projects = load_projects()
    if projects:
        st.subheader("Projects")
        st.dataframe(pd.DataFrame(projects)[["id", "name", "client_name", "service_type", "geography", "status", "created_at"]], use_container_width=True, hide_index=True)


def research_page() -> None:
    st.title("Research Desk")
    st.caption("Every account needs a real source. Unverified records stay out of client exports.")
    projects = load_projects()
    if not projects:
        st.info("Create a client project first.")
        return

    pchoices = project_options(projects)
    project_label = st.selectbox("Project", list(pchoices))
    project_id = pchoices[project_label]

    with st.expander("Bulk import accounts + contacts + evidence from CSV", expanded=False):
        st.caption("Use vaerox_os/templates/research_import_template.csv. Imported contacts and evidence remain unverified until you review their source URLs.")
        uploaded = st.file_uploader("Choose research CSV", type=["csv"], key=f"research_csv_{project_id}")
        if uploaded and st.button("Import rows", key=f"import_research_{project_id}"):
            try:
                frame = pd.read_csv(uploaded)
                stats = import_research_csv(project_id, frame)
                st.success(
                    f"Imported {stats['accounts']} new accounts, {stats['contacts']} contacts and "
                    f"{stats['evidence']} evidence records. Skipped {stats['skipped']} blank rows. "
                    "Nothing was auto-verified or approved."
                )
                st.rerun()
            except Exception as exc:
                st.error(f"CSV import failed: {exc}")

    with st.expander("Add target account", expanded=True):
        with st.form("add_target_account", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("School / company name *")
            website = c2.text_input("Official website")
            city = c1.text_input("City")
            state = c2.text_input("State")
            country = c1.text_input("Country", value="India")
            segment = c2.text_input("Board / type / segment")
            source_url = st.text_input("Official website or discovery source URL")
            fit_notes = st.text_area("Why does this account fit?")
            submitted = st.form_submit_button("Add target account")
            if submitted:
                if not name.strip():
                    st.error("Account name is required.")
                else:
                    try:
                        org_id = execute(
                            """INSERT INTO organizations(name, website, org_type, segment, city, state, country, source_url)
                               VALUES (?, ?, 'target_account', ?, ?, ?, ?, ?)""",
                            (name.strip(), website.strip() or None, segment.strip() or None,
                             city.strip() or None, state.strip() or None, country.strip() or "India",
                             source_url.strip() or None),
                        )
                        execute(
                            """INSERT INTO project_accounts(project_id, organization_id, fit_notes)
                               VALUES (?, ?, ?)""",
                            (project_id, org_id, fit_notes.strip() or None),
                        )
                        st.success("Target account added.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Could not add account. Check for duplicates: {exc}")

    accounts = load_project_accounts(project_id)
    if not accounts:
        st.info("No target accounts for this project yet.")
        return

    achoices = account_options(accounts)
    st.subheader(f"Accounts ({len(accounts)})")
    st.dataframe(pd.DataFrame(accounts)[["project_account_id", "name", "website", "city", "state", "segment", "delivery_status", "fit_notes"]], use_container_width=True, hide_index=True)

    with st.expander("Add / verify contact", expanded=False):
        with st.form("add_project_contact", clear_on_submit=True):
            account_label = st.selectbox("Target account", list(achoices))
            full_name = st.text_input("Principal / director / decision-maker name *")
            title = st.text_input("Role")
            email = st.text_input("Official public email")
            phone = st.text_input("Official public phone")
            linkedin = st.text_input("LinkedIn profile URL (optional)")
            source_url = st.text_input("Exact source URL showing the person or contact details *")
            publicly_listed = st.checkbox("The source page/document publicly lists these details")
            verified = st.checkbox("I opened the source and verified the name and contact details")
            submitted = st.form_submit_button("Save contact")
            if submitted:
                if not full_name.strip() or not source_url.strip():
                    st.error("Name and source URL are required.")
                elif (email.strip() or phone.strip()) and not publicly_listed:
                    st.error("Confirm the contact details are publicly listed.")
                else:
                    account = next(a for a in accounts if a["project_account_id"] == achoices[account_label])
                    execute(
                        """INSERT INTO contacts(organization_id, full_name, title, email, phone, linkedin_url,
                           source_url, publicly_listed, verification_status)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (account["organization_id"], full_name.strip(), title.strip() or None,
                         email.strip() or None, phone.strip() or None, linkedin.strip() or None,
                         source_url.strip(), int(publicly_listed), "verified" if verified else "unverified"),
                    )
                    st.success("Contact saved.")
                    st.rerun()

    with st.expander("Add evidence / buying signal", expanded=False):
        with st.form("add_evidence", clear_on_submit=True):
            account_label = st.selectbox("Target account", list(achoices), key="evidence_account")
            signal_type = st.selectbox("Signal type", ["Admissions / enrolment activity", "Fee structure / admissions PDF", "Relevant hiring", "Technology / website friction", "Expansion / new campus", "New leadership", "Other"])
            summary = st.text_input("What exactly did you observe? *")
            source_url = st.text_input("Source URL *")
            source_date = st.text_input("Source date (YYYY-MM-DD if known)")
            excerpt = st.text_area("Short evidence excerpt / what the source shows")
            confidence = st.slider("Confidence", 0.0, 1.0, 0.7, 0.05)
            verified = st.checkbox("I opened the source and verified this evidence")
            reviewer_notes = st.text_input("Reviewer notes")
            submitted = st.form_submit_button("Save evidence")
            if submitted:
                if not summary.strip() or not source_url.strip():
                    st.error("A factual summary and source URL are required.")
                else:
                    execute(
                        """INSERT INTO evidence(project_account_id, signal_type, summary, source_url, source_date,
                           excerpt, confidence, verification_status, reviewer_notes)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (achoices[account_label], signal_type, summary.strip(), source_url.strip(),
                         source_date.strip() or None, excerpt.strip() or None, confidence,
                         "verified" if verified else "pending", reviewer_notes.strip() or None),
                    )
                    st.success("Evidence saved.")
                    st.rerun()

    st.subheader("Review and approve")
    for account in accounts:
        with st.expander(f"{account['name']} · {account['delivery_status']}"):
            contacts_for_account = query(
                "SELECT * FROM contacts WHERE organization_id=? ORDER BY created_at DESC",
                (account["organization_id"],),
            )
            evidence_for_account = query(
                "SELECT * FROM evidence WHERE project_account_id=? ORDER BY captured_at DESC",
                (account["project_account_id"],),
            )
            st.write("**Contacts**")
            if contacts_for_account:
                st.dataframe(pd.DataFrame(contacts_for_account), use_container_width=True, hide_index=True)
            else:
                st.caption("No contact added.")
            st.write("**Evidence**")
            if evidence_for_account:
                st.dataframe(pd.DataFrame(evidence_for_account), use_container_width=True, hide_index=True)
            else:
                st.caption("No evidence added.")

            if contacts_for_account:
                st.write("**Verify public contact details**")
                for contact in contacts_for_account:
                    st.caption(
                        f"{contact['full_name']} · {contact.get('title') or 'role not set'} · "
                        f"{contact.get('email') or contact.get('phone') or 'no public contact supplied'}"
                    )
                    st.write(f"Source: {contact.get('source_url') or 'not supplied'}")
                    if contact["verification_status"] != "verified":
                        checked = st.checkbox(
                            "I opened the source and confirmed the name and contact details are publicly listed",
                            key=f"verify_contact_check_{contact['id']}",
                        )
                        if st.button("Verify contact", key=f"verify_contact_{contact['id']}"):
                            if not checked or not contact.get("source_url") or not (contact.get("email") or contact.get("phone")):
                                st.error("A public source and a publicly listed phone or email are required.")
                            else:
                                execute(
                                    """UPDATE contacts SET publicly_listed=1, verification_status='verified',
                                       updated_at=CURRENT_TIMESTAMP WHERE id=?""",
                                    (contact["id"],),
                                )
                                st.success("Contact verified.")
                                st.rerun()

            if evidence_for_account:
                st.write("**Verify evidence**")
                for item in evidence_for_account:
                    st.caption(f"{item['signal_type']}: {item['summary']}")
                    st.write(f"Source: {item['source_url']}")
                    if item["verification_status"] == "pending":
                        checked = st.checkbox(
                            "I opened the source and confirmed it supports this observation",
                            key=f"verify_evidence_check_{item['id']}",
                        )
                        if st.button("Verify evidence", key=f"verify_evidence_{item['id']}"):
                            if not checked:
                                st.error("Open and check the source before verifying.")
                            else:
                                execute(
                                    """UPDATE evidence SET verification_status='verified',
                                       captured_at=CURRENT_TIMESTAMP WHERE id=?""",
                                    (item["id"],),
                                )
                                st.success("Evidence verified.")
                                st.rerun()
                        if st.button("Reject evidence", key=f"reject_evidence_{item['id']}"):
                            execute(
                                "UPDATE evidence SET verification_status='rejected' WHERE id=?",
                                (item["id"],),
                            )
                            st.rerun()

            status = st.selectbox(
                "Delivery status",
                ACCOUNT_STATUSES,
                index=ACCOUNT_STATUSES.index(account["delivery_status"]) if account["delivery_status"] in ACCOUNT_STATUSES else 0,
                key=f"status_{account['project_account_id']}",
            )
            if st.button("Update status", key=f"update_{account['project_account_id']}"):
                execute(
                    "UPDATE project_accounts SET delivery_status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                    (status, account["project_account_id"]),
                )
                st.success("Status updated.")
                st.rerun()


def content_page() -> None:
    st.title("Content Factory")
    st.caption("Store source ideas and platform-specific drafts. Generation and publishing integrations come next.")
    platforms = ["LinkedIn", "X", "Facebook group", "Reddit"]
    with st.form("save_content", clear_on_submit=True):
        platform = st.selectbox("Platform", platforms)
        content_type = st.selectbox("Type", ["post", "comment", "reply", "thread"])
        source_note = st.text_area("Raw observation / source material")
        draft = st.text_area("Draft *", height=220)
        status = st.selectbox("Status", ["draft", "approved", "scheduled", "published"])
        scheduled_at = st.text_input("Scheduled time (optional)")
        published_url = st.text_input("Published URL (optional)")
        submitted = st.form_submit_button("Save content")
        if submitted:
            if not draft.strip():
                st.error("Draft cannot be empty.")
            else:
                execute(
                    """INSERT INTO content_drafts(platform, content_type, source_note, draft, status, scheduled_at, published_url)
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (platform, content_type, source_note.strip() or None, draft.strip(), status,
                     scheduled_at.strip() or None, published_url.strip() or None),
                )
                st.success("Draft saved.")
                st.rerun()

    drafts = query("SELECT * FROM content_drafts ORDER BY created_at DESC LIMIT 100")
    if drafts:
        st.subheader("Recent drafts")
        st.dataframe(pd.DataFrame(drafts), use_container_width=True, hide_index=True)


def export_page() -> None:
    st.title("Client export")
    st.caption("Only approved accounts with verified public contact details and at least one verified evidence source are included.")
    projects = load_projects()
    if not projects:
        st.info("Create a project first.")
        return
    pchoices = project_options(projects)
    project_label = st.selectbox("Project to export", list(pchoices))
    project_id = pchoices[project_label]

    rows = query(
        """
        SELECT o.name AS company_name, o.website, o.city, o.state, o.country, o.segment,
               c.full_name AS contact_name, c.title AS contact_title, c.email AS public_email,
               c.phone AS public_phone, c.source_url AS contact_source_url,
               e.signal_type, e.summary AS signal_summary, e.source_url AS signal_source_url,
               e.source_date AS signal_source_date, e.excerpt AS evidence_excerpt,
               pa.fit_notes
        FROM project_accounts pa
        JOIN organizations o ON o.id = pa.organization_id
        JOIN contacts c ON c.organization_id = o.id
        JOIN evidence e ON e.project_account_id = pa.id
        WHERE pa.project_id = ?
          AND pa.delivery_status IN ('approved', 'delivered')
          AND c.publicly_listed = 1
          AND c.verification_status = 'verified'
          AND e.verification_status = 'verified'
          AND (c.email IS NOT NULL OR c.phone IS NOT NULL)
          AND c.source_url IS NOT NULL AND e.source_url IS NOT NULL
        ORDER BY o.name
        """,
        (project_id,),
    )
    st.metric("Export-ready rows", len(rows))
    if rows:
        df = pd.DataFrame(rows).drop_duplicates()
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            "Download verified CSV",
            data=df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"vaerox_project_{project_id}_verified.csv",
            mime="text/csv",
        )
    else:
        st.warning("Nothing is export-ready yet. Verify the public contact source and at least one evidence source, then approve the account.")


page = st.sidebar.radio(
    "Workspace",
    ["Overview", "CRM", "Projects", "Research Desk", "Content Factory", "Export"],
)
if page == "Overview":
    overview()
elif page == "CRM":
    crm_page()
elif page == "Projects":
    projects_page()
elif page == "Research Desk":
    research_page()
elif page == "Content Factory":
    content_page()
elif page == "Export":
    export_page()
