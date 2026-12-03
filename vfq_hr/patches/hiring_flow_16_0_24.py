"""16.0.24: fiscal year 2027, plain department / function names, department cost centers and budget
lines, and the salary components of applicants that already have a CTC breakdown."""

import json

import frappe

from vfq_hr.install import ensure_salary_components
from vfq_hr.masters import ensure_fiscal_year, sync_names_and_cost_centers


def execute():
	ensure_fiscal_year(2027)
	print("VFQ HR:", sync_names_and_cost_centers())
	ensure_salary_components()
	_move_ctc_breakdown()
	_enable_notifications()


def _move_ctc_breakdown():
	if not frappe.db.has_column("Job Applicant", "custom_ctc_basic"):
		return
	parts = (("Basic", "custom_ctc_basic"), ("Allowance", "custom_ctc_allowance"), ("Benefits", "custom_ctc_benefits"))
	for ja in frappe.get_all("Job Applicant", fields=["name", *[f for _c, f in parts]]):
		if frappe.db.exists("Job Applicant Salary Component", {"parent": ja.name}):
			continue
		for idx, (component, field) in enumerate([p for p in parts if ja.get(p[1])], 1):
			frappe.get_doc({
				"doctype": "Job Applicant Salary Component", "parent": ja.name, "parenttype": "Job Applicant",
				"parentfield": "custom_ctc_components", "idx": idx, "salary_component": component,
				"type": frappe.db.get_value("Salary Component", component, "type"), "currency": "USD",
				"amount_yearly": ja[field], "amount_monthly": ja[field] / 12,
			}).db_insert()


def _enable_notifications():
	"""Importing fixtures never changes "Enabled" on an existing Notification, so approvers were not notified."""
	with open(frappe.get_app_path("vfq_hr", "fixtures", "09_notification.json"), encoding="utf-8") as f:
		names = [n["name"] for n in json.load(f) if n.get("enabled")]
	for name in names:
		frappe.db.set_value("Notification", {"name": name, "enabled": 0}, "enabled", 1)
