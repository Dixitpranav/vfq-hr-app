# Copyright (c) 2026, ERPion
# License: MIT
"""One row per COI Declaration with every answer, the table counts and the potential-conflict flag."""

from collections import Counter

import frappe
from frappe import _

from vfq_hr.coi import DOCTYPE, TABLES


def execute(filters=None):
	f = frappe._dict(filters or {})
	return columns(), data(f)


def columns():
	def c(fieldname, label, fieldtype="Data", width=120, options=None):
		col = {"fieldname": fieldname, "label": _(label), "fieldtype": fieldtype, "width": width}
		if options:
			col["options"] = options
		return col

	return [
		c("name", "COI Declaration", "Link", 150, DOCTYPE),
		c("employee", "Employee", "Link", 120, "Employee"),
		c("employee_name", "Employee Name", width=170),
		c("company", "Company", "Link", 120, "Company"),
		c("department", "Department", "Link", 160, "Department"),
		c("offered_position", "Position", width=160),
		c("status", "Status", width=100),
		c("potential_conflict", "Potential Conflict", "Check", 90),
		c("conflict_reasons", "Conflict Reasons", width=260),
		c("spouse_in_qatar", "Q1 Spouse in Qatar", width=90),
		c("spouse_planning_to_bring", "Q1 Bringing Spouse", width=90),
		c("has_children", "Q2 Children", width=90),
		c("bring_children", "Q2 Bringing Children", width=90),
		c("has_vodafone_relatives", "Q3 Vodafone Relatives", width=90),
		c("vodafone_relatives_count", "Q3 Rows", "Int", 70),
		c("has_related_business", "Q4 Related Business", width=90),
		c("related_businesses_count", "Q4 Rows", "Int", 70),
		c("has_ooredoo_relatives", "Q5 Ooredoo Relatives", width=90),
		c("ooredoo_relatives_count", "Q5 Rows", "Int", 70),
		c("has_former_colleagues", "Q6 Former Colleagues", width=90),
		c("former_colleagues_count", "Q6 Rows", "Int", 70),
		c("job_awareness", "Q7 How Aware of Job", width=200),
		c("referred_by_count", "Q7 Referrers", "Int", 80),
		c("first_sent_on", "First Sent On", "Datetime", 150),
		c("send_count", "Times Sent", "Int", 80),
		c("link_expired", "Link Expired", "Check", 80),
		c("submitted_on", "Submitted On", "Datetime", 150),
		c("previous_declaration", "Previous Declaration", "Link", 150, DOCTYPE),
	]


def data(f):
	filters = []
	for key in ("company", "department", "employee", "status"):
		if f.get(key):
			filters.append([key, "=", f.get(key)])
	if f.get("potential_conflict"):
		filters.append(["potential_conflict", "=", 1])
	if not f.get("include_superseded") and f.get("status") != "Superseded":
		filters.append(["status", "!=", "Superseded"])
	if f.get("from_date"):
		filters.append(["submitted_on", ">=", f.get("from_date")])
	if f.get("to_date"):
		filters.append(["submitted_on", "<=", f.get("to_date") + " 23:59:59"])

	fields = [col["fieldname"] for col in columns() if not col["fieldname"].endswith("_count")]
	rows = frappe.get_list(DOCTYPE, filters=filters, fields=fields, order_by="creation desc", limit_page_length=0)
	if not rows:
		return []

	names = [r.name for r in rows]
	counts = Counter()
	for table, (_q, child, _cols, _req) in TABLES.items():
		for parent in frappe.get_all(
			child,
			filters={"parent": ["in", names], "parenttype": DOCTYPE, "parentfield": table},
			pluck="parent",
		):
			counts[(parent, table)] += 1
	for r in rows:
		for table in TABLES:
			r[f"{table}_count"] = counts.get((r.name, table), 0)
	return rows
