# Copyright (c) 2026, ERPion
# License: MIT
"""Departments, functions and department cost centers are named without the company abbreviation.

ERPNext adds " - ABBR" to these IDs on creation and on rename; these hooks drop it again, unless
another record (e.g. of a second company) already has the plain name.
"""

import frappe

TITLE = {"Department": "department_name", "Cost Center": "cost_center_name", "Function": "function_name"}


def _applies(doc):
	# Only department cost centers: ERPNext looks up its own ones (e.g. "Main - ABBR") by name.
	return doc.doctype != "Cost Center" or bool(doc.get("custom_department"))


def _free(doctype, name, current=None):
	return name and (name == current or not frappe.db.exists(doctype, name))


def autoname(doc, method=None):
	title = (doc.get(TITLE[doc.doctype]) or "").strip()
	if _applies(doc) and _free(doc.doctype, title):
		doc.name = title


def before_rename(doc, method=None, old=None, new=None, merge=False):
	"""Keep exactly the name the user typed."""
	if not _applies(doc):
		return None
	if merge and frappe.db.exists(doc.doctype, new):
		return new
	abbr = frappe.get_cached_value("Company", doc.company, "abbr") if doc.get("company") else None
	plain = new[: -len(f" - {abbr}")] if abbr and new.endswith(f" - {abbr}") else new
	return plain if merge or _free(doc.doctype, plain, old) else None


def after_rename(doc, method=None, old=None, new=None, merge=False):
	if _applies(doc) and not merge:
		frappe.db.set_value(doc.doctype, new, TITLE[doc.doctype], new, update_modified=False)


def record_name(doctype, title, company):
	"""Name of the record with this title in a company, or None."""
	return frappe.db.get_value(doctype, {TITLE[doctype]: title, "company": company}, "name")
