# Copyright (c) 2026, ERPion
# License: MIT
"""Job Applicant checks along the hiring flow.

Shortlisted   every detail the CXO approval and the Employee record need, incl. Expected and Agreed Salary
Onboarded     salary components that add up to the Agreed Salary; only then is the Employee created

The form asks for whatever is missing in a popup when "Shortlist" / "Schedule Interview" is chosen
(applicant_checklist / save_applicant_details).
"""

import frappe
from frappe import _
from frappe.utils import flt, fmt_money

# Needed before an applicant can be Shortlisted (and so reach a CXO Hiring Approval).
SHORTLIST_FIELDS = (
	"applicant_name", "custom_last_name", "email_id", "phone_number", "custom_gender", "custom_date_of_birth",
	"custom_company", "custom_function", "custom_department", "custom_role_classification", "custom_reports_to",
	"custom_employment_type", "custom_hiring_type", "custom_current_company", "custom_current_notice_period",
	"custom_joining_date", "custom_expected_salary", "custom_agreed_salary",
)
INTERVIEW_FIELDS = ("custom_interview_date",)
ASK_FOR = {"Shortlist": SHORTLIST_FIELDS, "Schedule Interview": INTERVIEW_FIELDS}


def _skip():
	f = frappe.flags
	return bool(f.in_install or f.in_migrate or getattr(f, "vfq_hr_disable_logic", False))


def missing_fields(doc, fields=SHORTLIST_FIELDS):
	"""DocFields among `fields` that are empty (or 0 for amounts)."""
	out = []
	for fn in fields:
		df = doc.meta.get_field(fn)
		if not df:
			continue
		value = doc.get(fn)
		if (df.fieldtype == "Currency" and flt(value) <= 0) or value in (None, ""):
			out.append(df)
	return out


# ------------------------------------------------------------------ form popup
@frappe.whitelist()
def applicant_checklist(applicant: str, action: str):
	"""Fields still missing for a workflow action, ready to be asked for in a dialog."""
	doc = frappe.get_doc("Job Applicant", applicant)
	doc.check_permission("read")
	fields = []
	for df in missing_fields(doc, ASK_FOR.get(action, ())):
		f = {"fieldname": df.fieldname, "label": _(df.label), "fieldtype": df.fieldtype, "reqd": 1}
		f["options"] = "USD" if df.fieldtype == "Currency" else df.options
		fields.append(f)
	return {"fields": fields, "ctc_problem": ctc_problem(doc)}


@frappe.whitelist(methods=["POST"])
def save_applicant_details(applicant: str, action: str, values: str | dict):
	doc = frappe.get_doc("Job Applicant", applicant)
	doc.check_permission("write")
	values = frappe.parse_json(values) or {}
	for fn in ASK_FOR.get(action, ()):
		if values.get(fn) not in (None, ""):
			doc.set(fn, values[fn])
	doc.save()
	return doc.modified


# ------------------------------------------------------------------ CTC breakdown
def component_kind(component, cache=None):
	"""basic / allowance / benefits, or None for a deduction (not part of the cost to company)."""
	info = frappe.db.get_value("Salary Component", component, ["type", "is_flexible_benefit"], as_dict=True, cache=True) or {}
	if info.get("type") == "Deduction":
		return None
	if info.get("type") == "Employer Contribution" or info.get("is_flexible_benefit") or "benefit" in component.lower():
		return "benefits"
	return "basic" if component.lower().startswith("basic") else "allowance"


def set_ctc_totals(doc, method=None):
	"""Totals from the Salary Components table. The old Basic / Allowance / Benefits fields follow it (reports use them)."""
	sums = {"basic": 0.0, "allowance": 0.0, "benefits": 0.0}
	for row in doc.get("custom_ctc_components") or []:
		row.amount_monthly = flt(row.amount_yearly) / 12.0
		kind = component_kind(row.salary_component) if row.salary_component else None
		if kind:
			sums[kind] += flt(row.amount_yearly)
	for kind, amount in sums.items():
		doc.set(f"custom_ctc_{kind}", amount)
		doc.set(f"custom_ctc_{kind}_monthly", amount / 12.0)
	doc.custom_ctc_gross = sums["basic"] + sums["allowance"]
	doc.custom_ctc_total = doc.custom_ctc_gross + sums["benefits"]
	doc.custom_ctc_gross_monthly = doc.custom_ctc_gross / 12.0
	doc.custom_ctc_total_monthly = doc.custom_ctc_total / 12.0


def ctc_problem(doc):
	agreed, total = flt(doc.custom_agreed_salary), flt(doc.custom_ctc_total)
	if not agreed:
		return _("Enter the Agreed Salary.")
	if not total:
		return _("Fill in the Salary Components under CTC Breakdown.")
	if abs(total - agreed) > 0.5:
		return _("The Salary Components add up to {0}, but the Agreed Salary is {1}.").format(
			frappe.bold(fmt_money(total, currency="USD")), frappe.bold(fmt_money(agreed, currency="USD"))
		)


# ------------------------------------------------------------------ validation
def job_applicant_validate(doc, method=None):
	if _skip():
		return
	state = doc.custom_recruitment_status or "Open"
	before = doc.get_doc_before_save()
	old = before.custom_recruitment_status if before else None

	# The interview date belongs to the interview stage.
	if doc.is_new() and state == "Open":
		doc.custom_interview_date = None

	if state == "Shortlisted":
		missing = missing_fields(doc)
		if missing:
			frappe.throw(
				_("{0} cannot be Shortlisted until these details are filled in:").format(frappe.bold(doc.applicant_name))
				+ "<ul>" + "".join(f"<li>{_(df.label)}</li>" for df in missing) + "</ul>",
				title=_("Details Missing"),
			)
	elif state == "Onboarded" and old != "Onboarded":
		problem = ctc_problem(doc)
		if problem:
			frappe.throw(
				_("{0} cannot be onboarded yet.").format(frappe.bold(doc.applicant_name)) + " " + problem,
				title=_("CTC Breakdown Required"),
			)


def cxo_validate_applicants(doc, method=None):
	"""Every applicant must be complete before a batch is created or sent, so no approver gets stuck later."""
	if _skip():
		return
	before = doc.get_doc_before_save()
	old = before.workflow_state if before else "Draft"
	if (doc.workflow_state or "Draft") != "Draft" and old != "Draft":
		return
	problems = []
	for row in doc.get("applicants") or []:
		if not row.job_applicant:
			continue
		ja = frappe.get_doc("Job Applicant", row.job_applicant)
		missing = missing_fields(ja)
		if missing:
			link = frappe.utils.get_link_to_form("Job Applicant", ja.name, ja.applicant_name)
			problems.append(f"<li>{link}: {', '.join(_(df.label) for df in missing)}</li>")
	if problems:
		frappe.throw(
			_("Complete these applicants before raising the CXO Hiring Approval:") + "<ul>" + "".join(problems) + "</ul>",
			title=_("Applicant Details Missing"),
		)


def employee_before_insert(doc, method=None):
	"""An applicant becomes an Employee only through the workflow's Onboard action."""
	if _skip() or not doc.get("job_applicant"):
		return
	if frappe.db.get_value("Job Applicant", doc.job_applicant, "custom_recruitment_status") != "Onboarded":
		frappe.throw(
			_("The Employee record is created automatically when the applicant is Onboarded. It cannot be created from the Job Applicant."),
			title=_("Use the Workflow"),
		)


def dashboard(data=None):
	"""Job Applicant connections: the plan, requisition and opening behind it (shown only to users who may open them)."""
	return frappe._dict(
		fieldname="job_applicant",
		internal_links={
			"Workforce Plan": "custom_budget_plan",
			"Job Requisition": "custom_job_requisition",
			"Job Opening": "job_title",
		},
		transactions=[{"label": _("Hiring Flow"), "items": ["Workforce Plan", "Job Requisition", "Job Opening"]}],
	)
