# VFQ HR build report

## 16.0.24 (3 Dec 2026): hiring flow fixes and access rules

**Masters** (patch `hiring_flow_16_0_24`, code in `vfq_hr/masters.py`)
- Fiscal year 2027 is created.
- Department, Function and department Cost Center IDs are the plain name, without " - General" and the company
  abbreviation (`vfq_hr/naming.py`). Every record follows. ERPNext's own root and default cost centers keep their IDs.
- One Cost Center and one Budget Line per main department. Other cost centers are deleted, or disabled while in use.
  The new budget lines hold a placeholder amount that never blocks spending; Finance enters the real amounts.

**Access** (`vfq_hr/access.py`)
- Employee records are changed by HR roles only, whatever the Role Permission Manager says (CXO roles keep the rights
  they are given there).
- Workforce Plans, Job Requisitions and Budgets are limited to the user's own function, except HR, Finance and CXO
  roles. A User Permission on Function adds a function.
- Employee Self Service users see only Job Applicants who will report to them.
- Approvers are no longer blocked by their own Employee User Permission (this stopped CEO approvals).

**Approvals and notifications**
- Approval timeline on the Workforce Plan, same as on the CXO Hiring Approval.
- Bells and emails for each approver of Workforce Plan, Job Requisition and CXO Hiring Approval. Notifications had no
  condition type, so v16 ignored their conditions; importing fixtures also never enables a notification on an existing
  site, so the patch does it. Workforce Plan emails no longer depend on a PDF attachment.

**Money** (`vfq_hr/budget.py`)
- Budget Per Headcount and the role line cost always agree. Approved plans are not changed.
- From CXO approval the plan reserves the Agreed Salary of the applicant; backing off restores the average.
- The CXO Hiring Approval shows how far the agreed salaries go over the plan's remaining budget.
- "Last Posted to Ledger" moves when Finance submits the accrual entry, not when the draft is created.
- Fetch Existing Cost uses the Position Title and falls back to current employees in the role.

**Job Applicant** (`vfq_hr/hiring.py`)
- Shortlist needs every detail the CXO approval and the Employee record use; a popup asks for what is missing.
- CTC breakdown is a table of Salary Components. Its total must equal the Agreed Salary before Onboard.
- Only the workflow changes the stage or creates the Employee. Connections show the plan, requisition and opening.

**Vendor** (`vfq_hr/vendor_change.py`)
- HR can add a missing vendor on a submitted Job Opening.
- Changing the vendor on an Employee shows the effect on holidays, leave and probation, and applies it from the chosen date.

**Other**: posting dates are editable by HR Manager only (`vfq_hr/posting_date.py`); the HR page has no empty gaps per
role; the One Pager shows "Page X of Y" when printed from the browser too.
Job Requisition has one Actions menu; Job Opening has a tighter layout and no Reopen button.

## 16.0.23 (3 Dec 2026): Branch removed

- The hidden Branch field on Job Applicant was mandatory from Shortlisted onwards and blocked the save. The field
  is removed (patch `remove_branch_from_job_applicant`) and no longer copied to the Employee.
- The standard Branch fields of Frappe HR (Employee, Job Offer, Payroll Entry, Salary Slip, ...) are hidden, and the
  Location (Branch) column is gone from the Job Opening register. Existing values stay in the database.

## 16.0.22 (2 Dec 2026): organisation masters (Function, Department, Position)

The lists live in `setup/seed_data` (`function.json`, `department.json`, `position.json`), are seeded
insert-only on install and can be changed later from HR > Organisation Masters.

- **Function**: Administrative Directorate, CBU, CEO Directorate, COO Directorate, COPS, EBU, Finance
  Directorate, Legal, Regulatory, Retail, Technology Directorate (per company).
- **Sub Function retired**: no longer mandatory and hidden everywhere (Workforce Plan, Job Requisition roles,
  Job Opening, Job Applicant, CXO approvals, Employee, Department). Department / Sub-Department carry the
  detail instead. Department is now shown on Employee and Job Opening.
- **Department / Sub-Department** (from "Dept & Sub Dept.pdf"): 10 departments with 37 sub-departments, all
  linked to Technology Directorate. A sub-department with the same name as its department is called
  "<name> - General" (e.g. "Rollout - General"), because department names must be unique per company.
- **Position**: new master (57 standard titles: Developer, Cloud Architect, Manager, ...). Every field titled
  Position Title now links to it: Workforce Plan positions, Job Requisition roles, Job Opening, Job Applicant,
  CXO Hiring Approval applicants and Employee. Each Position is mirrored to a Designation of the same name,
  and the hidden Designation fields follow Position Title, so Frappe HR keeps working. Reports show
  "Position Title" linked to Position.
- **Existing records**, by patch `org_masters_functions_departments_positions` (code in `vfq_hr/masters.py`):
  - Old departments that clearly match a listed one are merged into it, and every record follows. Matches
    are spelling variants such as "Network-RAN", and the renames Technology-CRM / Technology-Sales → CRM &
    Sales Domain and Design - Digital Services → Design & Delivery.
  - Other old departments are deleted when unused, or disabled when records still use them (kept on those
    records, hidden from selection).
  - Functions not in the list are removed from Sub Function fields, then deleted or disabled.
  - Positions already used on records but not in the list are added as disabled Positions. Existing records
    are unchanged.
  - Re-run after editing the seed files: `bench --site <site> execute vfq_hr.masters.sync_org_masters`.
    It also removes departments and functions that are not in the files.

## 16.0.21 (2 Dec 2026): COI declaration is an online form

The paper COI form (email attachment, signed copy returned by reply) is replaced by an online form at
`/coi` with the same layout and questions. Every answer is stored in the new **COI Declaration** doctype
(child tables for the relatives, related businesses, Ooredoo relatives, former colleagues and referrers).

- **Sending**: on activation (or Employee > COI > Send / Resend COI Form) a declaration is created with
  name, function/department and position taken from the Employee, and a personal link valid for **2 days**
  is emailed. The employee must be logged in as themselves to open it. Each resend issues a new 2-day link;
  saved draft answers are kept.
- **Employee**: Save as Draft any number of times; Submit needs every answer, the declaration tick and a
  drawn signature (date stamped automatically). After submitting, the declaration is locked and a PDF in the
  paper-form layout is filed on it (Home/COI). The employee can later start an updated declaration; the
  previous one becomes Superseded (history kept).
- **ESS**: a ToDo is assigned to the employee (closed on submit) and the Employee Self Service workspace has
  a "My COI Declaration" card (status, link, PDF download).
- **HR**: HR Manager can Send Back a submitted declaration for correction, with a reason that is emailed.
  An hourly job marks expired links, sets the Employee COI Status to Link Expired and alerts HR Ops.
- **Confidential**: only HR Manager, HR Ops, HR User, CHRO and Head of OD & Total Rewards can read COI
  Declarations (System Manager full). The employee never gets desk access; the /coi endpoints check that the
  logged-in user is the declaration's employee. The link token is stored only as a hash. The Employee COI
  fields moved to permission level 3 (HR roles only).
- **Linkage**: Employee gets COI Declaration and COI Link Expires On; COI Status adds Draft, Link Expired,
  Sent Back and Submitted. COI Form (PDF) and Submitted On are filled on submit.
- **Analytics**: reports "HR - COI - Declaration Register" (one row per declaration, every answer and the
  potential-conflict flag) and "HR - COI - Declared Relationships" (one row per declared person, with degree
  of relation); number cards COI Pending / Links Expired / Submitted / Potential Conflicts and the chart
  "COI Declarations by Status" on the HR Operations workspace. A potential conflict (YES to Q3 to Q6) is
  flagged only; no alert is sent.
- Old flow: server scripts "Employee - Send COI Form" and "Employee - Send COI on Activation" removed.
  Reply capture and Record Signed COI still work for employees sent the paper form before this version.
  Patch `coi_online_form_email_template` replaces the email template if it still has the old reply wording.
- Print format "COI Declaration" renders the same paper layout from the desk.

## 16.0.20 (2 Dec 2026): flow documents are submitted and locked at final approval

| Document | Submitted at | Still changeable after submit |
|---|---|---|
| Job Requisition (now submittable) | Approved | Status / Completed On / Time to Fill (set when its Job Opening closes). HR Manager can **Cancel** it (workflow action), which releases the budget commitment; blocked while a submitted Job Opening is linked |
| Job Opening (now submittable) | **Save & Share with vendor** (confidential openings: Submit) | Only closing: Status → Closed, Closes On / Closed On, Closing SLA. Only HR; a closed opening cannot be reopened (amend instead) |
| Probation Extension (now submittable) | Approved or Rejected | – |
| Mid-Year Review | Completed (was a draft before, so it never reached the Annual Review rollup) | – |
| Annual Performance Review | Finalized | – |
| Employee Exit (now submittable) | Approved or Rejected | Exit formalities (activities, notes, rehire eligible, signed acceptance) until **Exit Closed**; then locked |
| Leave Application | Rejected is now submitted too (Approved already was) | – |

Workforce Plan, CXO Hiring Approval and Probation Review were already submitted at final approval.

- A Job Opening needs a submitted Job Requisition, and a Job Applicant a submitted Job Opening.
- Submit / Cancel / Amend added for the roles that take the final step (e.g. Employee on Mid-Year Review
  for "Acknowledge", Reporting Manager on Employee Exit for "Reject").
- HRMS logic that only runs on draft saves (closing a Job Opening marks its requisition Filled) and the exit
  close logic (employee becomes Left, position released) now also run for the submitted documents.
- Patch `submit_finalised_flow_documents` gives existing records the docstatus of their workflow state.
- Job Applicant is not submittable: HR keeps updating it after onboarding (joining date etc.).

## 16.0.1 (26 Nov 2026): COI onboarding

- Official Email (VFQ) is mandatory to make any employee Active; its domain must contain the keyword in
  HR Settings (default "vodafone": .qa, .com, .in all allowed). Company Email is labelled "Official Email (VFQ)".
- The "Create VFQ email ID" request goes to the HR Ops - VFQ Email group when the employee record is created.
- On activation the COI form is emailed to the employee's official email (template "Employee COI Declaration",
  blank form attached). HR Ops get a Send / Resend COI Form button and a bell alert if sending fails.
- The signed copy returned by reply is filed on the employee and in File Manager "Home/COI" as
  `<Full Name>_<Employee ID>_COI_<trigger date>`; COI Status becomes Received.
- HR Ops email + bell on every new employee "To be activated", with a link and name, emails, vendor and dates.
- Folders, the COI email template, the blank COI form and HR Settings defaults are created on install and
  after every migrate only if missing, so HR's edits are never overwritten.
- Needs an Email Account with outgoing (send) and incoming (receive replies) enabled on the target site.


Generated from `testingappversion15.frappe.cloud` (Frappe 15.124 / ERPNext 15.124 / HRMS 15.64) on 25 Nov 2026,
checked against Frappe v16 / ERPNext v16 / HRMS v16 source (version-16 branches).

## Included

| Item | Count | How |
|---|---|---|
| Custom DocTypes | 27 | App DocTypes, module VFQ HR |
| Server Scripts (business rules) | 150 | Verbatim; 146 byte-identical, 4 with band lines removed. Compiled and run exactly like Server Scripts (RestrictedPython + Frappe policy) from app hooks |
| Doc event hooks | 16 doctypes | `doc_events` → `vfq_hr.runner.run_doc_event` (same event mapping and order as Frappe's server-script map) |
| Permission query rules | 17 doctypes | `permission_query_conditions` |
| API methods | 11 | Same short names via `override_whitelisted_methods` (forms keep calling e.g. `activate_employee`) |
| Scheduled jobs | 3 | 2 daily, 1 monthly |
| Client Scripts | 39 | `doctype_js` / `doctype_list_js`, same order as on the site |
| Reports | 22 | Standard Script Reports, module VFQ HR |
| Workspaces | 7 | HR, Masters, Reports, Self Service Portal, Employee Self Service, Manager Self Service, HR Self Service Console (app-owned) |
| Custom Fields | 324 | Site-made fields on flow doctypes only |
| Property Setters | 316 | Site-made, flow doctypes only |
| Role permissions | 480 rows / 61 doctypes | Flow doctypes and the masters they link to |
| Roles | 18 | CAO, CEO / Final Approver, CFO, CHRO, CSCO, CTO, Employee Self Service, Functional Head, HOD, HR Ops, HR Ops - VFQ Email, Head of OD & Total Rewards, Job Opening Vendor, Line Manager, Recruitment Specialist, Reporting Manager, Vendor Manager, Workforce Plan Creator |
| Workflows | 11 | With 27 states and 25 actions |
| Notifications | 86 | Enabled/disabled exactly as on the site (4 enabled) |
| Print formats / Web forms | 4 / 2 | |
| Dashboard / charts / number cards | 1 / 5 / 5 | Hiring Flow Dashboard |
| Seed masters (insert-only) | | Function tree, Exit Reason, KRA Category, Employment Type, Job Applicant Source, Designation, Leave Type, Leave Policy, Leave Policy Mapping, Interview Type/Round, Job Opening Template |

## Excluded by decision

- Salary bands / sub-bands: HR Band, HR Sub Band, HR Salary Band Table, JR Band Variance Log, 17 band fields,
  the "Reason for Variance" field, the band validation script, the Band Variance report, band columns in 7 reports
  (salary range columns relabelled "Salary Range Low/Mid/Max"). Performance-review bands are kept.
- AI Governance (hr_ai_agents app, AI roles, AI users, AI Governance workspace).
- HR Analytics app, Insights dashboards.
- Salon / POS / sales / stock customisations and dashboards from the demo.
- Disabled reports (HR Lifecycle, Replacement Cost Impact, folded into Traceability and JR Role Detail) and a personal test report.

## Adjusted for portability

- Notification `sender` cleared: the target site uses its own default outgoing Email Account.
- Interview Round seed data: interviewer users removed (they are site users).
- Five custom fields that sat after a removed band field are re-anchored to the same position.
- Saved field orders no longer list band fields.

## Navigation and upgrade safety

- v16: other apps' workspaces are restricted to System Manager through **Custom Workspace** (the v16 site-level
  override layer that app updates do not overwrite); other apps' desktop icons are restricted to System Manager.
- v15: the same pages as the source site are hidden / restricted to System Manager.
- Both are re-applied after every `bench migrate`, together with fixtures, so ERPNext / HRMS updates cannot change the flow.
- VFQ HR appears on the apps screen (`add_to_apps_screen`).

## Things to check on the first v16 install

1. HRMS v16 renamed two layout breaks (Job Applicant `section_break_16`, Job Opening `column_break_20`): one custom
   field on each form may sit at a different position. Adjust with Customize Form if needed.
2. v16.50 navigation: confirm the VFQ HR app tile, its sidebar, and that HR roles no longer see Frappe HR / ERPNext menus.
3. Run `vfq_hr.tools.parity.run` and `vfq_hr.tools.parity.smoke_reports`.

## Site data not carried by the app (set up on the target site)

Users, user permissions, employees, departments (`vfq_hr.install.create_departments`), holiday lists, leave allocations,
companies, cost centres, budgets, email accounts.
