# Copyright (c) 2026, ERPion
# License: MIT
"""Rules for the VFQ HR flow documents once they are submitted.

Job Requisition, Job Opening, Probation Extension, Mid-Year Review, Annual Performance Review and
Employee Exit are submitted at their final approval, so they can no longer be edited (only fields
marked "Allow on Submit" can still change). These hooks keep the flow working on submitted records:

- HRMS runs Job Opening's closing logic (closing date, mark the requisition Filled) in validate /
  on_update, which Frappe skips for a submitted document. It is run here on update after submit.
- A submitted Job Opening may only be closed, and only by HR.
- A Job Opening needs a submitted Job Requisition, and a Job Applicant a submitted Job Opening.
- A closed (or rejected) exit cannot be changed any more.
"""

import frappe
from frappe import _

HR_ROLES = {"HR User", "HR Manager", "System Manager"}


def _is_admin():
	return frappe.session.user == "Administrator" or "System Manager" in frappe.get_roles()


def _is_hr():
	return frappe.session.user == "Administrator" or bool(HR_ROLES & set(frappe.get_roles()))


def _skip_rules():
	# Same switches as vfq_hr.runner (install / migrate / VFQ data migration), plus Data Import.
	f = frappe.flags
	return bool(f.in_install or f.in_migrate or f.in_import or getattr(f, "vfq_hr_disable_logic", False))


def _link_changed(doc, fieldname):
	return doc.get(fieldname) and (doc.is_new() or doc.has_value_changed(fieldname))


def _require_submitted(doctype, name, message):
	if frappe.db.get_value(doctype, name, "docstatus") != 1:
		frappe.throw(message, title=_("Not Submitted"))


# ------------------------------------------------------------------ Job Requisition
def job_requisition_before_cancel(doc, method=None):
	# Cancelling releases the budget commitment (job_requisition_release_commitment_on_cancellation).
	doc.status = "Cancelled"


def job_requisition_before_update_after_submit(doc, method=None):
	# HRMS sets Time to Fill in validate, which does not run for a submitted requisition.
	if hasattr(doc, "set_time_to_fill"):
		doc.set_time_to_fill()


# ---------------------------------------------------------------------- Job Opening
def job_opening_validate(doc, method=None):
	if _skip_rules():
		return
	if _link_changed(doc, "job_requisition"):
		_require_submitted(
			"Job Requisition",
			doc.job_requisition,
			_("Job Requisition {0} is not approved yet. A Job Opening can only be created for an approved (submitted) requisition.").format(
				frappe.bold(doc.job_requisition)
			),
		)


def job_opening_before_update_after_submit(doc, method=None):
	before = doc.get_doc_before_save()
	if before and before.custom_vendor != doc.custom_vendor and before.status == doc.status:
		return  # HR adding a missing vendor (vfq_hr/vendor_change.py)
	if not before or before.status == doc.status:
		return
	if not _skip_rules():
		if not doc.flags.ignore_permissions and not _is_hr():
			frappe.throw(_("Only HR can change a submitted Job Opening."), title=_("Not Permitted"))
		if before.status == "Closed":
			frappe.throw(
				_("This Job Opening is closed and cannot be reopened. Amend it to open the role again."),
				title=_("Job Opening Closed"),
			)
		if doc.status != "Closed":
			frappe.throw(
				_("A submitted Job Opening can only be closed. Its status cannot be changed to {0}.").format(
					frappe.bold(doc.status)
				),
				title=_("Job Opening Submitted"),
			)
	# HRMS closing logic (normally run in validate)
	if hasattr(doc, "update_closing_date"):
		doc.update_closing_date()
	if hasattr(doc, "validate_dates"):
		doc.validate_dates()


def job_opening_on_update_after_submit(doc, method=None):
	# HRMS marks the Job Requisition Filled in on_update, which does not run for a submitted opening.
	# A cancelled requisition cannot be saved, so only an active (submitted) one is updated.
	if not (doc.status == "Closed" and doc.job_requisition):
		return
	if frappe.db.get_value("Job Requisition", doc.job_requisition, "docstatus") != 1:
		return
	if hasattr(doc, "update_job_requisition_status"):
		doc.update_job_requisition_status()


# -------------------------------------------------------------------- Job Applicant
def job_applicant_validate(doc, method=None):
	if _skip_rules():
		return
	if _link_changed(doc, "job_title"):
		_require_submitted(
			"Job Opening",
			doc.job_title,
			_("Job Opening {0} is not submitted yet. Submit (or share with the vendor) the Job Opening before adding applicants to it.").format(
				frappe.bold(doc.job_title)
			),
		)


# -------------------------------------------------------------------- Employee Exit
def employee_exit_before_update_after_submit(doc, method=None):
	before = doc.get_doc_before_save()
	if not before or _is_admin() or _skip_rules():
		return
	state = before.get("workflow_state")
	if state in ("Exit Closed", "Rejected"):
		frappe.throw(
			_("This exit is {0} and can no longer be changed.").format(frappe.bold(_(state))),
			title=_("Exit Locked"),
		)
