# Copyright (c) 2026, ERPion
# License: MIT
"""16.0.20: the flow documents are now submitted at their final approval (see vfq_hr/submission.py).

Records that already passed that point were saved as drafts (docstatus 0) and stayed editable.
This patch gives them the docstatus their workflow state now carries, together with their child
rows, so they are locked like new ones. Only docstatus (and the workflow state of cancelled
requisitions) is changed; no controller code runs and `modified` is kept.
"""

import frappe

CHUNK = 500


def execute():
	# Job Requisition: Approved -> submitted; approved but cancelled (status) -> cancelled.
	if _has("Job Requisition", "workflow_state"):
		cancelled = _names("Job Requisition", {"docstatus": 0, "workflow_state": "Approved", "status": "Cancelled"})
		_set_docstatus("Job Requisition", cancelled, 2)
		for chunk in _chunks(cancelled):
			frappe.db.set_value(
				"Job Requisition", {"name": ("in", chunk)}, "workflow_state", "Cancelled", update_modified=False
			)
		_submit("Job Requisition", {"workflow_state": "Approved"})

	# Job Opening: everything already shared with the vendor, closed, confidential (internal hiring)
	# or with applicants is in use and gets submitted. Plain "Open" drafts stay drafts until shared.
	if frappe.db.table_exists("Job Opening"):
		names = set(_names("Job Opening", {"docstatus": 0, "status": ("!=", "Open")}))
		if _has("Job Opening", "custom_confidential_hiring"):
			names.update(_names("Job Opening", {"docstatus": 0, "custom_confidential_hiring": 1}))
		with_applicants = frappe.get_all("Job Applicant", filters={"job_title": ("is", "set")}, pluck="job_title", distinct=True)
		if with_applicants:
			names.update(_names("Job Opening", {"docstatus": 0, "name": ("in", with_applicants)}))
		_set_docstatus("Job Opening", sorted(names), 1)

	_submit("Mid-Year Review", {"workflow_state": "Completed"})
	_submit("Annual Performance Review", {"workflow_state": "Finalized"})
	_submit("Probation Extension", {"workflow_state": ("in", ["Approved", "Rejected"])})
	_submit("Employee Exit", {"workflow_state": ("in", ["Approved", "Rejected", "Exit Closed"])})
	# Rejected leave applications (status is already Rejected; no ledger or attendance is involved).
	_submit("Leave Application", {"workflow_state": "Rejected", "status": "Rejected"})


def _has(doctype, column):
	return frappe.db.table_exists(doctype) and frappe.db.has_column(doctype, column)


def _names(doctype, filters):
	return frappe.get_all(doctype, filters=filters, pluck="name")


def _submit(doctype, filters):
	if not _has(doctype, "workflow_state"):
		return
	_set_docstatus(doctype, _names(doctype, dict(filters, docstatus=0)), 1)


def _chunks(names):
	for i in range(0, len(names), CHUNK):
		yield names[i : i + CHUNK]


def _set_docstatus(doctype, names, docstatus):
	if not names:
		return
	child_doctypes = [df.options for df in frappe.get_meta(doctype).get_table_fields()]
	for chunk in _chunks(list(names)):
		frappe.db.set_value(doctype, {"name": ("in", chunk)}, "docstatus", docstatus, update_modified=False)
		for child in child_doctypes:
			if frappe.db.table_exists(child):
				frappe.db.set_value(
					child,
					{"parenttype": doctype, "parent": ("in", chunk)},
					"docstatus",
					docstatus,
					update_modified=False,
				)
