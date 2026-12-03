"""Fill an Employee's empty fields from the hiring flow (runs on every Employee save).

Only EMPTY fields are filled; anything HR has entered is never overwritten.

  Mobile (cell_number), passport number, agreed salary / CTC, joining date  <- Job Applicant
  Salary currency                                                           <- Job Applicant currency, else company currency
  Holiday list                                  <- vendor's holiday list, else HR Settings default / Qatar list
  Leave / expense / shift request approver      <- the reporting manager's login
  Scheduled confirmation date                   <- probation end date
  Preferred contact email                       <- "Company Email" once the official email is set
"""

import frappe
from frappe.utils import flt

QATAR_LIST = "Qatar Public Holidays 2026-2027"


def _set_if_empty(doc, field, value):
	if value in (None, "") or not doc.meta.has_field(field):
		return False
	current = doc.get(field)
	if current in (None, "") or (doc.meta.get_field(field).fieldtype in ("Currency", "Float", "Int") and not flt(current)):
		doc.set(field, value)
		return True
	return False


def defaults_for(doc):
	"""Values to fill for this employee (field -> value), without touching the document."""
	values = {}

	ja = None
	if doc.get("job_applicant") and frappe.db.exists("Job Applicant", doc.job_applicant):
		ja = frappe.db.get_value(
			"Job Applicant",
			doc.job_applicant,
			["phone_number", "currency", "custom_passport_number", "custom_agreed_salary", "custom_joining_date"],
			as_dict=True,
		)
	if ja:
		values["cell_number"] = ja.phone_number
		values["passport_number"] = ja.custom_passport_number
		values["custom_custom_passport_number"] = ja.custom_passport_number
		values["custom_agreed_salary"] = ja.custom_agreed_salary
		values["ctc"] = ja.custom_agreed_salary
		values["custom_joining_date"] = ja.custom_joining_date
		values["salary_currency"] = ja.currency

	if not values.get("salary_currency") and doc.get("company"):
		values["salary_currency"] = frappe.get_cached_value("Company", doc.company, "default_currency")

	hl = None
	if doc.get("custom_vendor"):
		hl = frappe.db.get_value("Supplier", doc.custom_vendor, "custom_holiday_list")
	if not hl and doc.get("company"):
		hl = frappe.get_cached_value("Company", doc.company, "default_holiday_list")
	if not hl and frappe.db.exists("Holiday List", QATAR_LIST):
		hl = QATAR_LIST
	if hl and frappe.db.exists("Holiday List", hl):
		values["holiday_list"] = hl

	if doc.get("reports_to") and doc.reports_to != doc.name:
		manager_user = frappe.db.get_value("Employee", doc.reports_to, "user_id")
		if manager_user:
			values["leave_approver"] = manager_user
			values["expense_approver"] = manager_user
			values["shift_request_approver"] = manager_user

	# "Offer Date" (scheduled_confirmation_date) = the day the CEO released the hire in the
	# CXO Hiring Approval. Probation end lives in custom_probation_end_date.
	if doc.get("custom_cxo_approval") and frappe.db.exists("CXO Hiring Approval", doc.custom_cxo_approval):
		approved_on = frappe.db.get_value("CXO Hiring Approval", doc.custom_cxo_approval, "ceo_approved_on")
		if approved_on:
			values["scheduled_confirmation_date"] = frappe.utils.getdate(approved_on)

	if doc.get("company_email") and not doc.get("prefered_contact_email"):
		values["prefered_contact_email"] = "Company Email"

	return {k: v for k, v in values.items() if v not in (None, "")}


def fill_employee_defaults(doc, method=None):
	if getattr(frappe.flags, "vfq_hr_disable_logic", False) or frappe.flags.in_install or frappe.flags.in_migrate:
		return
	for field, value in defaults_for(doc).items():
		_set_if_empty(doc, field, value)


@frappe.whitelist(methods=["POST"])
def backfill(dry_run=1, skip_pending=1):
	"""System Manager: fill the same empty fields on existing employees (no rules, no emails).

	skip_pending=1 leaves employees that are still "To be activated" untouched.
	Returns per-field counts.
	"""
	if "System Manager" not in frappe.get_roles():
		frappe.throw("Only a System Manager can run this.", frappe.PermissionError)
	dry_run, skip_pending = frappe.utils.cint(dry_run), frappe.utils.cint(skip_pending)
	counts, touched = {}, 0
	for name in frappe.get_all("Employee", pluck="name"):
		doc = frappe.get_doc("Employee", name)
		if skip_pending and doc.get("custom_activation_status") == "To be activated":
			continue
		changes = {}
		for field, value in defaults_for(doc).items():
			if _set_if_empty(doc, field, value):
				changes[field] = value
				counts[field] = counts.get(field, 0) + 1
		if changes:
			touched += 1
			if not dry_run:
				frappe.db.set_value("Employee", name, changes, update_modified=False)
	if not dry_run:
		frappe.db.commit()
	return {"employees": touched, "fields": counts, "dry_run": dry_run}


def sync_holiday_list_assignment(doc, method=None):
	"""Frappe HR v16 reads holidays only from Holiday List Assignment, not from the Employee's
	Holiday List field. Keep them in step: when the employee's holiday list is set or changed
	(by the vendor rule or by HR), submit an assignment for it.

	New employee: effective from the later of the joining date and the list's start.
	Changed list on an existing employee: effective from today.
	"""
	if getattr(frappe.flags, "vfq_hr_disable_logic", False) or frappe.flags.in_install or frappe.flags.in_migrate:
		return
	if not doc.get("holiday_list") or not frappe.db.exists("DocType", "Holiday List Assignment"):
		return
	current = frappe.get_all(
		"Holiday List Assignment",
		filters={"applicable_for": "Employee", "assigned_to": doc.name, "docstatus": 1},
		fields=["holiday_list", "from_date"],
		order_by="from_date desc",
		limit=1,
	)
	if current and current[0].holiday_list == doc.holiday_list:
		return
	list_start = frappe.db.get_value("Holiday List", doc.holiday_list, "from_date")
	if current:
		changes = doc.flags.get("vfq_vendor_changes") or {}
		from_date = str(changes.get("date") or frappe.utils.today())
	else:
		from_date = max(str(list_start or ""), str(doc.get("date_of_joining") or "")) or frappe.utils.today()
	try:
		hla = frappe.get_doc(
			{
				"doctype": "Holiday List Assignment",
				"applicable_for": "Employee",
				"assigned_to": doc.name,
				"holiday_list": doc.holiday_list,
				"from_date": from_date,
			}
		)
		hla.insert(ignore_permissions=True)
		hla.submit()
	except Exception:
		frappe.log_error(title=f"VFQ HR: holiday list assignment for {doc.name}")
