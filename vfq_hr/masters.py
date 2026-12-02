# Copyright (c) 2026, ERPion
# License: MIT
"""Organisation masters: Functions, Departments / Sub-Departments and Positions.

The lists live in setup/seed_data (function.json, department.json, position.json) and are seeded
insert-only on install, so HR can change the masters later from the desk.

sync_org_masters() makes the masters match those lists and moves existing records onto them.
It runs once as a patch (16.0.22). It can be run again after HR changes the seed files:

	bench --site <site> execute vfq_hr.masters.sync_org_masters

What it does, per company:
- Functions: creates the listed functions; a function that is not listed is removed from
  Sub Function fields (sub-functions are retired), then deleted, or disabled if records still
  use it.
- Departments: creates the Dept -> Sub-Dept tree (all under the Technology Directorate function),
  merges old departments that clearly match a listed one into it (every record follows), deletes
  old departments nobody uses and disables the ones still in use (kept on those records, hidden
  from selection).
- Positions: creates the listed positions; any other position already used on a record is added
  disabled, so existing records stay valid but it cannot be picked again.
"""

import json
import os
import re

import frappe
from frappe.model.rename_doc import rename_doc

SEED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "setup", "seed_data")

# Old department name -> listed department name (merged; every record that used the old one follows).
DEPARTMENT_REMAP = {
	"Technology-CRM": "CRM & Sales Domain",
	"Technology-Sales": "CRM & Sales Domain",
	"Design - Digital Services": "Design & Delivery",
}

# Fields that hold a Position Title.
POSITION_FIELDS = (
	("Workforce Plan Position", "role_classification"),
	("Job Requisition Role", "role_classification"),
	("Job Opening", "custom_role_classification"),
	("Job Applicant", "custom_role_classification"),
	("Employee", "custom_role_classification"),
	("CXO Hiring Approval Applicant", "custom_position_title"),
)


def _load(fname):
	with open(os.path.join(SEED_DIR, fname), encoding="utf-8") as f:
		return json.load(f)


def _norm(name):
	return re.sub(r"[\s\-_]+", "", (name or "").lower())


def sync_org_masters():
	summary = {"positions": sync_positions()}
	companies = frappe.get_all("Company", fields=["name", "abbr"])
	for c in companies:
		summary[c.name] = {"functions": sync_functions(c.name), "departments": sync_departments(c.name, c.abbr)}
	try:
		from frappe.utils.nestedset import rebuild_tree

		for dt in ("Department", "Function"):
			try:
				rebuild_tree(dt)
			except TypeError:
				rebuild_tree(dt, "parent_department" if dt == "Department" else "parent_function")
	except Exception:
		frappe.log_error(title="VFQ HR: rebuild org trees")
	frappe.db.commit()
	print("VFQ HR org masters:", json.dumps(summary, default=str))
	return summary


# ------------------------------------------------------------------ helpers
def _link_fields(options, name_like=None):
	"""(doctype, fieldname) of every Link field to `options` (standard and custom, not virtual)."""
	out = set()
	for row in frappe.get_all("DocField", filters={"fieldtype": "Link", "options": options}, fields=["parent", "fieldname"]):
		out.add((row.parent, row.fieldname))
	for row in frappe.get_all("Custom Field", filters={"fieldtype": "Link", "options": options}, fields=["dt", "fieldname"]):
		out.add((row.dt, row.fieldname))
	res = []
	for dt, fn in sorted(out):
		if name_like and name_like not in fn:
			continue
		if not frappe.db.exists("DocType", dt) or frappe.get_meta(dt).issingle or frappe.get_meta(dt).is_virtual:
			continue
		if not frappe.db.has_column(dt, fn):
			continue
		res.append((dt, fn))
	return res


def _delete_or_disable(doctype, name):
	"""Delete a master record nobody uses; disable it when records still link to it."""
	frappe.db.savepoint("vfq_master")
	try:
		frappe.delete_doc(doctype, name, ignore_permissions=True, force=False)
		return "deleted"
	except Exception:
		frappe.db.rollback(save_point="vfq_master")
		frappe.clear_messages()
		frappe.db.set_value(doctype, name, "disabled", 1, update_modified=False)
		return "disabled"


# ---------------------------------------------------------------- positions
def sync_positions():
	from vfq_hr.vfq_hr.doctype.position.position import ensure_designation

	listed = [r["position_name"] for r in _load("position.json")]
	created = enabled = legacy = 0
	for name in listed:
		if frappe.db.exists("Position", name):
			if frappe.db.get_value("Position", name, "disabled"):
				frappe.db.set_value("Position", name, "disabled", 0)
				enabled += 1
		else:
			frappe.get_doc({"doctype": "Position", "position_name": name}).insert(ignore_permissions=True)
			created += 1
	in_use = set()
	for dt, fn in POSITION_FIELDS:
		if frappe.db.exists("DocType", dt) and frappe.db.has_column(dt, fn):
			in_use.update(v for v in frappe.get_all(dt, filters={fn: ["is", "set"]}, pluck=fn, distinct=True) if v)
	for name in sorted(in_use - set(listed)):
		if frappe.db.exists("Position", name):
			continue
		frappe.get_doc({
			"doctype": "Position", "position_name": name, "disabled": 1,
			"description": "Used on records created before the Position master; kept for those records.",
		}).insert(ignore_permissions=True)
		ensure_designation(name)
		legacy += 1
	return {"created": created, "re_enabled": enabled, "legacy_disabled": legacy}


# ---------------------------------------------------------------- functions
def sync_functions(company):
	from vfq_hr.install import seed_functions

	listed = [r["function_name"] for r in _load("function.json")]
	result = {"seed": seed_functions(_load("function.json"), company), "removed": {}}
	for fn in listed:
		name = frappe.db.get_value("Function", {"function_name": fn, "company": company}, "name")
		if name:
			frappe.db.set_value("Function", name, {"disabled": 0, "is_group": 1, "parent_function": None}, update_modified=False)

	others = frappe.get_all("Function", filters={"company": company, "function_name": ["not in", listed]},
		fields=["name"], order_by="lft desc")
	if not others:
		return result
	sub_fields = _link_fields("Function", "sub_function")
	for f in others:
		for dt, fieldname in sub_fields:
			frappe.db.sql(f"update `tab{dt}` set `{fieldname}` = null where `{fieldname}` = %s", f.name)
		for child in frappe.get_all("Function", filters={"parent_function": f.name}, pluck="name"):
			frappe.db.set_value("Function", child, "parent_function", None, update_modified=False)
		result["removed"][f.name] = _delete_or_disable("Function", f.name)
	return result


# -------------------------------------------------------------- departments
def sync_departments(company, abbr):
	from vfq_hr.install import function_name_for

	rows = _load("department.json")
	full = lambda dn: f"{dn} - {abbr}"  # noqa: E731
	listed = {full(r["department_name"]): r for r in rows}
	function = None
	created = updated = 0

	# 1. the listed tree (departments first, then sub-departments)
	for r in sorted(rows, key=lambda r: 0 if r["is_group"] else 1):
		name = full(r["department_name"])
		parent = "All Departments" if r["parent"] == "All Departments" else full(r["parent"])
		function = function_name_for(r.get("custom_function"), company)
		values = {"parent_department": parent, "is_group": r["is_group"], "disabled": 0}
		if frappe.get_meta("Department").has_field("custom_function"):
			values["custom_function"] = function
		if frappe.get_meta("Department").has_field("custom_sub_function"):
			values["custom_sub_function"] = None
		if frappe.db.exists("Department", name):
			doc = frappe.get_doc("Department", name)
			if any((doc.get(k) or None) != (v or None) for k, v in values.items()):
				if doc.is_group and not r["is_group"] and frappe.db.exists("Department", {"parent_department": name}):
					values["is_group"] = 1  # keep children attached; the clean-up below empties it
				doc.update(values)
				doc.flags.ignore_permissions = True
				doc.save()
				updated += 1
		else:
			doc = frappe.get_doc({"doctype": "Department", "department_name": r["department_name"], "company": company, **values})
			doc.insert(ignore_permissions=True)
			created += 1

	# 2. merge old departments that clearly correspond to a listed one
	by_norm = {_norm(r["department_name"]): full(r["department_name"]) for r in rows}
	merged = {}
	old = frappe.get_all("Department", filters={"company": company, "name": ["not in", list(listed)]},
		fields=["name", "department_name", "is_group"], order_by="lft desc")
	for d in old:
		target = DEPARTMENT_REMAP.get(d.department_name)
		target = full(target) if target else by_norm.get(_norm(d.department_name))
		if not target or target == d.name or not frappe.db.exists("Department", target):
			continue
		if int(frappe.db.get_value("Department", target, "is_group") or 0) != int(d.is_group or 0):
			continue
		frappe.db.savepoint("vfq_master")
		try:
			rename_doc("Department", d.name, target, merge=True, force=True, ignore_permissions=True,
				show_alert=False, rebuild_search=False)
			merged[d.name] = target
		except Exception:
			frappe.db.rollback(save_point="vfq_master")
			frappe.clear_messages()
			frappe.log_error(title=f"VFQ HR: could not merge department {d.name} into {target}")

	# 3. everything else: delete if unused, otherwise disable (sub-departments first)
	removed = {}
	for d in frappe.get_all("Department", filters={"company": company, "name": ["not in", list(listed)]},
			fields=["name"], order_by="lft desc"):
		removed[d.name] = _delete_or_disable("Department", d.name)
	return {"created": created, "updated": updated, "merged": merged, "removed": removed}
