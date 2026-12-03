# Copyright (c) 2026, ERPion
# License: MIT
"""Posting Date is today unless HR Manager ticks "Edit Posting Date" and changes it."""

import frappe
from frappe import _
from frappe.utils import getdate, nowdate

FIELDS = {
	"Job Requisition": "posting_date",
	"Job Opening": "posted_on",
	"Leave Application": "posting_date",
	"Expense Claim": "posting_date",
	"Employee Advance": "posting_date",
	"Leave Encashment": "posting_date",
}
ROLES = {"HR Manager", "System Manager"}


def enforce(doc, method=None):
	f = frappe.flags
	if f.in_install or f.in_migrate or f.in_import or f.in_patch or getattr(f, "vfq_hr_disable_logic", False):
		return
	field = FIELDS[doc.doctype]
	allowed = frappe.session.user == "Administrator" or bool(ROLES & set(frappe.get_roles()))
	if allowed and doc.get("custom_edit_posting_date"):
		return
	if doc.is_new():
		if not doc.get(field) or getdate(doc.get(field)) != getdate(nowdate()):
			doc.set(field, frappe.utils.now_datetime() if doc.meta.get_field(field).fieldtype == "Datetime" else nowdate())
		if not allowed:
			doc.custom_edit_posting_date = 0
		return
	before = doc.get_doc_before_save()
	if before and before.get(field) and getdate(before.get(field)) != getdate(doc.get(field) or before.get(field)):
		frappe.throw(
			_("Only an HR Manager can change the {0}, after ticking Edit Posting Date.").format(
				frappe.bold(_(doc.meta.get_label(field)))
			),
			title=_("Posting Date Locked"),
		)
