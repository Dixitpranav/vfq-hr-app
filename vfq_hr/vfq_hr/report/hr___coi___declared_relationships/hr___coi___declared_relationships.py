# Copyright (c) 2026, ERPion
# License: MIT
"""One row per relationship declared in a COI Declaration (questions 3 to 7)."""

import frappe
from frappe import _

from vfq_hr.coi import DOCTYPE, TABLES

SECTIONS = {
	"vodafone_relatives": "Q3 Relative at Vodafone / subsidiary / vendor / partner",
	"related_businesses": "Q4 Business serving Vodafone",
	"ooredoo_relatives": "Q5 Relative at Ooredoo",
	"former_colleagues": "Q6 Former colleague",
	"referred_by": "Q7 Referred by",
}


def execute(filters=None):
	f = frappe._dict(filters or {})
	return columns(), data(f)


def columns():
	def c(fieldname, label, fieldtype="Data", width=140, options=None):
		col = {"fieldname": fieldname, "label": _(label), "fieldtype": fieldtype, "width": width}
		if options:
			col["options"] = options
		return col

	return [
		c("declaration", "COI Declaration", "Link", 150, DOCTYPE),
		c("employee", "Employee", "Link", 120, "Employee"),
		c("employee_name", "Employee Name", width=170),
		c("department", "Department", "Link", 160, "Department"),
		c("status", "Status", width=100),
		c("section", "Question", width=260),
		c("person_name", "Name", width=170),
		c("relation_type", "Type of Relation", width=130),
		c("relation_degree", "Degree", width=110),
		c("org_department", "Department / Function", width=170),
		c("position_title", "Position Title", width=150),
		c("company_name", "Company Name", width=150),
		c("service_provided", "Service Provided", width=170),
		c("email_address", "Email Address", width=180),
	]


def data(f):
	filters = []
	for key in ("company", "department", "employee", "status"):
		if f.get(key):
			filters.append([key, "=", f.get(key)])
	if not f.get("include_superseded") and f.get("status") != "Superseded":
		filters.append(["status", "!=", "Superseded"])
	parents = {
		p.name: p
		for p in frappe.get_list(
			DOCTYPE,
			filters=filters,
			fields=["name", "employee", "employee_name", "department", "status"],
			limit_page_length=0,
		)
	}
	if not parents:
		return []

	out = []
	for table, (_q, child, cols, _req) in TABLES.items():
		if f.get("section") and f.get("section") != table:
			continue
		meta_fields = {df.fieldname for df in frappe.get_meta(child).fields}
		fields = ["parent", "idx"] + [c for c in cols] + (["relation_degree"] if "relation_degree" in meta_fields else [])
		for r in frappe.get_all(
			child,
			filters={"parent": ["in", list(parents)], "parenttype": DOCTYPE, "parentfield": table},
			fields=fields,
			order_by="parent desc, idx asc",
		):
			p = parents[r.parent]
			if f.get("relation_degree") and r.get("relation_degree") != f.get("relation_degree"):
				continue
			out.append({
				"declaration": p.name,
				"employee": p.employee,
				"employee_name": p.employee_name,
				"department": p.department,
				"status": p.status,
				"section": _(SECTIONS[table]),
				"person_name": r.get("relative_name") or r.get("colleague_name") or r.get("employee_name"),
				"relation_type": r.get("relation_type"),
				"relation_degree": r.get("relation_degree"),
				"org_department": r.get("department") or r.get("function_department"),
				"position_title": r.get("position_title"),
				"company_name": r.get("company_name"),
				"service_provided": r.get("service_provided"),
				"email_address": r.get("email_address"),
			})
	return out
