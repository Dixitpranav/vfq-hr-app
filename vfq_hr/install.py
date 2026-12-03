# Copyright (c) 2026, ERPion
# License: MIT
"""Install and upgrade-protection steps for VFQ HR.

after_install: seed the flow's masters (insert-only, never overwrites), apply HR Settings,
               apply sidebar visibility.
after_migrate: re-apply sidebar visibility so ERPNext/Frappe HR updates never bring back
               hidden menus. (Fixtures re-apply fields, permissions, workflows, notifications
               and workspaces on every migrate.)
"""

import json
import os

import frappe

SEED_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "setup", "seed_data")

# Insert order matters (links between masters).
SEED_ORDER = [
	("Function", "function.json"),
	("Employment Type", "employment_type.json"),
	("Job Applicant Source", "job_applicant_source.json"),
	("Designation", "designation.json"),
	("Position", "position.json"),
	("Exit Reason", "exit_reason.json"),
	("KRA Category", "kra_category.json"),
	("Leave Type", "leave_type.json"),
	("Leave Policy", "leave_policy.json"),
	("Leave Policy Mapping", "leave_policy_mapping.json"),
	("Interview Type", "interview_type.json"),
	("Interview Round", "interview_round.json"),
	("Job Opening Template", "job_opening_template.json"),
]


def _load(fname):
	path = os.path.join(SEED_DIR, fname)
	if not os.path.exists(path):
		return None
	with open(path) as f:
		return json.load(f)


def after_install():
	from vfq_hr.branding import ensure_branding_fields

	ensure_branding_fields()
	result = seed_masters()
	apply_hr_settings()
	ensure_salary_components()
	ensure_default_app()
	ensure_coi_setup()
	apply_workspace_visibility()
	frappe.db.commit()
	print("VFQ HR installed. Seed summary:", json.dumps(result))


def after_migrate():
	from vfq_hr.access import lock_employee_role_permissions
	from vfq_hr.branding import clear_branding_cache, ensure_branding_fields

	ensure_branding_fields()
	clear_branding_cache()
	ensure_default_app()
	hide_retired_workspaces()
	ensure_hr_ops_access()
	disable_superseded_client_scripts()
	ensure_coi_setup()
	ensure_workspaces()
	apply_workspace_visibility()
	repair_employee_logins()
	lock_employee_role_permissions()
	backfill_hiring_fields()
	frappe.clear_cache()


def ensure_salary_components():
	"""Insert-only: the components used in the Job Applicant CTC breakdown."""
	types = (frappe.get_meta("Salary Component").get_field("type").options or "").split("\n")
	employer = "Employer Contribution" if "Employer Contribution" in types else "Earning"
	for name, abbr, kind in (("Basic", "B", "Earning"), ("Allowance", "ALW", "Earning"), ("Benefits", "BNF", employer)):
		if not frappe.db.exists("Salary Component", name):
			frappe.get_doc({"doctype": "Salary Component", "salary_component": name, "salary_component_abbr": abbr,
				"type": kind}).insert(ignore_permissions=True)


def backfill_hiring_fields():
	"""16.0.24: fill new fields on existing records (requisition of applicants, approval history of plans)."""
	from vfq_hr.access import PLAN_STAGES, PLAN_APPROVERS

	try:
		frappe.db.sql("""update `tabJob Applicant` ja inner join `tabJob Opening` jo on jo.name = ja.job_title
			set ja.custom_job_requisition = jo.job_requisition
			where ifnull(ja.custom_job_requisition, '') = '' and ifnull(jo.job_requisition, '') != ''""")
		order = [*PLAN_APPROVERS, "Approved"]
		for wp in frappe.get_all("Workforce Plan", filters={"workflow_state": ["in", order[1:]],
				"custom_hod_approved_on": ["is", "not set"]}, pluck="name"):
			# each workflow step leaves a comment with the state the plan moved to
			steps = frappe.get_all("Comment", filters={"reference_doctype": "Workforce Plan", "reference_name": wp,
				"comment_type": "Workflow"}, fields=["content", "owner", "creation"], order_by="creation asc")
			values = {}
			for s in steps:
				if s.content == "Draft":
					values = {}
				elif s.content in order[1:]:
					key = PLAN_STAGES[order[order.index(s.content) - 1]]
					values[f"custom_{key}_approved_by"], values[f"custom_{key}_approved_on"] = s.owner, s.creation
			if values:
				frappe.db.set_value("Workforce Plan", wp, values, update_modified=False)
	except Exception:
		frappe.log_error(title="VFQ HR: fill new hiring fields")


def repair_employee_logins():
	"""16.0.19: activated employees whose login had no roles get Employee / Employee Self Service,
	and Offer Dates that were filled with the probation end date are reset to the CEO approval date."""
	from vfq_hr.compat import grant_employee_roles

	try:
		for e in frappe.get_all("Employee", filters={"status": "Active", "user_id": ["is", "set"],
		                        "custom_activation_status": "Activated"}, fields=["user_id"]):
			grant_employee_roles(e.user_id)
		rows = frappe.db.sql("""select name, custom_cxo_approval from `tabEmployee`
			where scheduled_confirmation_date is not null
			and scheduled_confirmation_date = custom_probation_end_date""", as_dict=True)
		for r in rows:
			d = None
			if r.custom_cxo_approval:
				d = frappe.db.get_value("CXO Hiring Approval", r.custom_cxo_approval, "ceo_approved_on")
			frappe.db.set_value("Employee", r.name, "scheduled_confirmation_date",
			                    frappe.utils.getdate(d) if d else None, update_modified=False)
	except Exception:
		frappe.log_error(title="VFQ HR: repair employee logins / offer dates")


# ----------------------------------------------------------------- masters
def default_company():
	"""The company the flow's masters belong to on this site."""
	company = frappe.defaults.get_global_default("company")
	if not company or not frappe.db.exists("Company", company):
		company = frappe.db.get_value("Company", {}, "name", order_by="creation asc")
	return company


def _rounds_merged_into_types():
	"""Frappe HR v16 merged Interview Round into Interview Type (skills, rating, interviewers)."""
	return frappe.get_meta("Interview Type").has_field("expected_skill_set")


def seed_masters(company=None):
	"""Insert the flow's masters. Insert-only: existing records are never changed."""
	company = company or default_company()
	summary = {"company": company}
	for doctype, fname in SEED_ORDER:
		records = _load(fname) or []
		if doctype == "Function":
			summary[doctype] = seed_functions(records, company)
			continue
		if doctype == "Interview Type" and _rounds_merged_into_types():
			summary[doctype] = "merged with rounds (v16)"
			continue
		if doctype == "Interview Round" and _rounds_merged_into_types():
			summary[doctype] = seed_rounds_as_types(records)
			continue
		if not frappe.db.exists("DocType", doctype):
			summary[doctype] = "doctype missing"
			continue
		ok = skipped = failed = 0
		for rec in records:
			rec = dict(rec)
			name = rec.get("name")
			if name and frappe.db.exists(doctype, name):
				skipped += 1
				continue
			meta = frappe.get_meta(doctype)
			if company and meta.has_field("company"):
				rec["company"] = company
			# Optional links to records this site doesn't have (e.g. a test vendor) are left blank.
			for df in meta.get_link_fields():
				val = rec.get(df.fieldname)
				if val and not df.reqd and df.options != doctype and not frappe.db.exists(df.options, val):
					rec[df.fieldname] = None
			frappe.db.savepoint("vfq_seed")
			try:
				doc = frappe.get_doc(rec)
				docstatus = rec.get("docstatus") or 0
				doc.docstatus = 0
				doc.insert(ignore_permissions=True, set_name=name)
				if docstatus == 1:
					doc.submit()
				ok += 1
			except Exception:
				frappe.db.rollback(save_point="vfq_seed")
				failed += 1
				frappe.log_error(title=f"VFQ HR seed failed: {doctype} {name}")
		summary[doctype] = {"inserted": ok, "existing": skipped, "failed": failed}
	if company:
		summary["Department"] = create_departments(company)
	return summary


def function_name_for(base, company):
	"""Name of the Function `base` (e.g. "CBU") for a company, or None."""
	if not base:
		return None
	return frappe.db.get_value("Function", {"function_name": base, "company": company}, "name") or (
		base if frappe.db.exists("Function", base) else None
	)


def seed_functions(records, company):
	ok = skipped = failed = 0
	for rec in records:
		base = rec.get("function_name")
		if not base or not company or function_name_for(base, company):
			skipped += 1
			continue
		frappe.db.savepoint("vfq_seed")
		try:
			frappe.get_doc({
				"doctype": "Function",
				"function_name": base,
				"company": company,
				"parent_function": function_name_for(rec.get("parent_function"), company),
				"is_group": rec.get("is_group") or 0,
				"disabled": rec.get("disabled") or 0,
			}).insert(ignore_permissions=True)
			ok += 1
		except Exception:
			frappe.db.rollback(save_point="vfq_seed")
			failed += 1
			frappe.log_error(title=f"VFQ HR seed failed: Function {base}")
	return {"inserted": ok, "existing": skipped, "failed": failed}


def seed_rounds_as_types(records):
	"""v16: each interview round becomes an Interview Type carrying its expected skills."""
	ok = skipped = failed = 0
	for rec in records:
		title = rec.get("round_name") or rec.get("name")
		if not title or frappe.db.exists("Interview Type", title):
			skipped += 1
			continue
		frappe.db.savepoint("vfq_seed")
		try:
			skills = [{"skill": r.get("skill")} for r in (rec.get("expected_skill_set") or []) if r.get("skill")]
			for row in skills:
				if not frappe.db.exists("Skill", row["skill"]):
					frappe.get_doc({"doctype": "Skill", "skill_name": row["skill"]}).insert(ignore_permissions=True)
			frappe.get_doc({
				"doctype": "Interview Type",
				"interview_type_name": title,
				"description": rec.get("interview_type"),
				"designation": rec.get("designation") if frappe.db.exists("Designation", rec.get("designation") or "") else None,
				"expected_average_rating": rec.get("expected_average_rating"),
				"expected_skill_set": skills or [{"skill": _default_skill()}],
			}).insert(ignore_permissions=True)
			ok += 1
		except Exception:
			frappe.db.rollback(save_point="vfq_seed")
			failed += 1
			frappe.log_error(title=f"VFQ HR seed failed: Interview Type {title}")
	return {"inserted": ok, "existing": skipped, "failed": failed}


def _default_skill():
	if not frappe.db.exists("Skill", "General"):
		frappe.get_doc({"doctype": "Skill", "skill_name": "General"}).insert(ignore_permissions=True)
	return "General"


def create_departments(company):
	"""Create the flow's department structure for a company.

	bench --site <site> execute vfq_hr.install.create_departments --kwargs '{"company": "<Company name>"}'
	"""
	from vfq_hr.naming import record_name

	if not frappe.db.exists("Company", company):
		frappe.throw(f"Company {company} not found")
	created = 0
	for d in _load("department.json") or []:
		if record_name("Department", d["department_name"], company):
			continue
		parent = record_name("Department", d["parent"], company) or "All Departments"
		doc = frappe.get_doc({
			"doctype": "Department",
			"department_name": d["department_name"],
			"company": company,
			"parent_department": parent,
			"is_group": d.get("is_group") or 0,
		})
		for f in ("custom_function", "custom_sub_function"):
			fn = function_name_for(d.get(f), company)
			if fn and doc.meta.has_field(f):
				doc.set(f, fn)
		doc.insert(ignore_permissions=True)
		created += 1
	return {"created": created}


# --------------------------------------------------------------- COI setup
COI_TEMPLATE = "Employee COI Declaration"
COI_FORM_NAME = "VFQ COI Declaration Form (blank).docx"


def _ensure_folder(name, parent="Home"):
	path = f"{parent}/{name}"
	if not frappe.db.exists("File", path):
		frappe.get_doc({"doctype": "File", "file_name": name, "is_folder": 1, "folder": parent}).insert(ignore_permissions=True)
	return path


def ensure_coi_setup():
	"""Insert-only: folders, COI email template, blank COI form and HR Settings defaults.

	Never overwrites what HR has edited, so upgrades keep their changes.
	"""
	_ensure_folder("COI")
	templates_folder = _ensure_folder("COI Templates")

	if not frappe.db.exists("Email Template", COI_TEMPLATE):
		rec = _load("email_template_coi.json")
		if rec:
			frappe.get_doc(rec).insert(ignore_permissions=True)

	if not frappe.get_meta("HR Settings").has_field("custom_coi_form_template"):
		return
	values = {}
	if not frappe.db.get_single_value("HR Settings", "custom_coi_email_template"):
		values["custom_coi_email_template"] = COI_TEMPLATE
	if not frappe.db.get_single_value("HR Settings", "custom_coi_folder"):
		values["custom_coi_folder"] = "Home/COI"
	current_form = frappe.db.get_single_value("HR Settings", "custom_coi_form_template")
	if not current_form or not frappe.db.exists("File", {"file_url": current_form}):
		path = os.path.join(SEED_DIR, "coi_form_blank.docx")
		if os.path.exists(path):
			with open(path, "rb") as f:
				content = f.read()
			fdoc = frappe.get_doc({
				"doctype": "File",
				"file_name": COI_FORM_NAME,
				"folder": templates_folder,
				"is_private": 1,
				"content": content,
			})
			fdoc.insert(ignore_permissions=True)
			values["custom_coi_form_template"] = fdoc.file_url
	for key, value in values.items():
		frappe.db.set_single_value("HR Settings", key, value)


# ------------------------------------------------------------- HR Settings
def apply_hr_settings():
	data = _load("hr_settings.json") or {}
	if not data:
		return
	settings = frappe.get_single("HR Settings")
	for key, value in data.items():
		if key in ("name", "doctype", "docstatus", "idx") or isinstance(value, list):
			continue
		df = settings.meta.get_field(key)
		if not df:
			continue
		if df.fieldtype == "Link" and value and not frappe.db.exists(df.options, value):
			continue
		settings.set(key, value)
	settings.flags.ignore_mandatory = True
	settings.flags.ignore_permissions = True
	settings.save()


# ------------------------------------------------------- sidebar visibility
OWN_MODULE = "VFQ HR"
WORKSPACE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vfq_hr", "workspace")


RETIRED_WORKSPACES = ("Masters", "Reports")

HR_OPS_ROLES = ("HR Ops", "HR Ops - VFQ Email")
# Read access HR Ops need for onboarding and the leave allocation process.
HR_OPS_READ = ("Leave Policy Mapping", "Leave Type", "Holiday List", "Holiday List Assignment", "Leave Application",
               "Supplier", "Leave Ledger Entry", "Leave Policy Assignment", "Leave Allocation", "Leave Policy")
HR_OPS_REPORTS = ("Employee Leave Balance", "Employee Leave Balance Summary")


# Temporary site Client Scripts used while testing on the v16 site; the app now ships them.
SUPERSEDED_CLIENT_SCRIPTS = ("VFQ HR - Employee Activation Fixes", "VFQ HR - Record Signed COI",
                             "VFQ HR - Employee Exit Manager Name")


def disable_superseded_client_scripts():
	for name in SUPERSEDED_CLIENT_SCRIPTS:
		if frappe.db.get_value("Client Script", name, "enabled"):
			frappe.db.set_value("Client Script", name, "enabled", 0)


def ensure_hr_ops_access():
	"""Give HR Ops read access to the leave set-up and its reports. Only adds; never removes."""
	from frappe.permissions import add_permission, get_all_perms, update_permission_property

	for role in HR_OPS_ROLES:
		if not frappe.db.exists("Role", role):
			continue
		for dt in HR_OPS_READ:
			if not frappe.db.exists("DocType", dt):
				continue
			try:
				has = [p for p in get_all_perms(role) if p.parent == dt and not p.permlevel]
				if not has:
					add_permission(dt, role, 0)
				if not any(p.get("read") for p in has):
					update_permission_property(dt, role, 0, "read", 1)
			except Exception:
				frappe.log_error(title=f"VFQ HR: HR Ops read on {dt}")
	for report in HR_OPS_REPORTS:
		if not frappe.db.exists("Report", report):
			continue
		try:
			name = frappe.db.get_value("Custom Role", {"report": report})
			doc = frappe.get_doc("Custom Role", name) if name else frappe.get_doc(
				{"doctype": "Custom Role", "report": report,
				 "roles": [{"role": r.role} for r in frappe.get_doc("Report", report).roles]})
			have = {r.role for r in doc.roles}
			for role in HR_OPS_ROLES:
				if role not in have and frappe.db.exists("Role", role):
					doc.append("roles", {"role": role})
			doc.save(ignore_permissions=True)
		except Exception:
			frappe.log_error(title=f"VFQ HR: HR Ops access to report {report}")


def hide_retired_workspaces():
	"""v16: hide the old Masters / Reports workspaces (covered by HR Operations). Insert-only:
	a site that has already customised them keeps its choice."""
	if not frappe.db.exists("DocType", "Custom Workspace"):
		return
	for ws in RETIRED_WORKSPACES:
		if frappe.db.exists("Workspace", ws) and not frappe.db.exists("Custom Workspace", {"workspace": ws}):
			frappe.get_doc({"doctype": "Custom Workspace", "workspace": ws, "visibility": "Hidden"}).insert(ignore_permissions=True)


def ensure_default_app():
	"""Land users on VFQ HR after login. Only fills an empty setting; never overrides a choice."""
	if not frappe.get_meta("System Settings").has_field("default_app"):
		return
	if not frappe.db.get_single_value("System Settings", "default_app"):
		frappe.db.set_single_value("System Settings", "default_app", "vfq_hr")


def has_app_permission():
	"""VFQ HR tile on the apps screen: any logged-in desk user."""
	return frappe.session.user != "Guest"


def ensure_workspaces():
	"""Make sure the VFQ HR pages are the app's own records.

	On v15 Frappe HR also ships a page called "HR"; if an HR update ever replaces ours, re-import it.
	"""
	from frappe.modules.import_file import import_file_by_path

	if not os.path.isdir(WORKSPACE_DIR):
		return
	for folder in sorted(os.listdir(WORKSPACE_DIR)):
		path = os.path.join(WORKSPACE_DIR, folder, folder + ".json")
		if not os.path.exists(path):
			continue
		with open(path) as f:
			name = json.load(f)["name"]
		if frappe.db.get_value("Workspace", name, "module") != OWN_MODULE:
			import_file_by_path(path, force=True, ignore_version=True)


def _restrict_roles_direct(parent, parenttype, roles=("System Manager",)):
	current = frappe.get_all("Has Role", filters={"parent": parent, "parenttype": parenttype}, pluck="role")
	if sorted(current) == sorted(roles):
		return
	frappe.db.delete("Has Role", {"parent": parent, "parenttype": parenttype})
	for i, role in enumerate(roles, 1):
		frappe.get_doc({
			"doctype": "Has Role",
			"parent": parent,
			"parenttype": parenttype,
			"parentfield": "roles",
			"role": role,
			"idx": i,
		}).db_insert()


def apply_workspace_visibility():
	"""Only System Manager sees navigation outside VFQ HR (re-applied after every migrate)."""
	cfg = _load("workspace_visibility.json") or {}
	own = set(frappe.get_all("Workspace", filters={"module": OWN_MODULE}, pluck="name"))

	if frappe.db.exists("DocType", "Custom Workspace"):
		# v16: use the site-level override layer, which app updates never overwrite.
		from frappe.desk.doctype.custom_workspace.custom_workspace import upsert_settings_customization

		others = frappe.get_all("Workspace", filters={"public": 1}, pluck="name")
		for name in others:
			if name in own:
				continue
			try:
				upsert_settings_customization(name, roles=["System Manager"])
			except Exception:
				frappe.log_error(title=f"VFQ HR: could not restrict workspace {name}")
	else:
		# v15: hide the same pages as the source site and restrict the HR duplicates / Payroll.
		for name in cfg.get("hidden", []):
			if frappe.db.exists("Workspace", name) and name not in own:
				frappe.db.set_value("Workspace", name, "is_hidden", 1, update_modified=False)
		for name in cfg.get("system_manager_only", []):
			if frappe.db.exists("Workspace", name) and name not in own:
				_restrict_roles_direct(name, "Workspace")

	# v16 desktop grid: icons of other apps are System Manager only.
	if frappe.db.exists("DocType", "Desktop Icon") and frappe.get_meta("Desktop Icon").has_field("roles"):
		icons = frappe.get_all("Desktop Icon", filters=[["app", "is", "set"], ["app", "!=", "vfq_hr"]], pluck="name")
		for icon in icons:
			_restrict_roles_direct(icon, "Desktop Icon")
