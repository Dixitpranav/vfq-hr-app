# Copyright (c) 2026, ERPion
# License: MIT
"""16.0.23: Branch is not used. Removing it from the fixtures does not delete it from a site."""

import frappe


def execute():
	if frappe.db.exists("Custom Field", "Job Applicant-custom_branch"):
		frappe.delete_doc("Custom Field", "Job Applicant-custom_branch", ignore_permissions=True, force=True)
	frappe.clear_cache(doctype="Job Applicant")
