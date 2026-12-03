# Copyright (c) 2026, ERPion
# License: MIT
"""Who may see and change what, beyond the role permissions.

- Employee records are changed by HR and CXO roles only (where their role permissions allow it).
  Everyone else is read-only, whatever is set in the Role Permission Manager. Flow automations
  (onboarding, exit, reviews) save with ignore_permissions and are not affected.
- Workforce Plans, their Job Requisitions and their Budget Lines are limited to the user's own
  function, except for HR, Finance and CXO roles. A User Permission on Function adds a function.
"""

import frappe
from frappe import _

HR_ROLES = {"HR Manager", "HR User", "HR Ops", "HR Ops - VFQ Email", "System Manager"}
CXO_ROLES = {"CAO", "CEO / Final Approver", "CFO", "CHRO", "CSCO", "CTO", "Head of OD & Total Rewards"}
EMPLOYEE_EDITORS = HR_ROLES | CXO_ROLES
ALL_FUNCTIONS = HR_ROLES | CXO_ROLES | {"Recruitment Specialist", "Accounts Manager", "Accounts User", "Auditor"}
WRITE_TYPES = {"write", "create", "delete", "submit", "cancel", "amend", "import"}


def _has(user, roles):
	return user == "Administrator" or bool(roles & set(frappe.get_roles(user)))


# ------------------------------------------------------------------ Employee
def employee_has_permission(doc, ptype=None, user=None, debug=False):
	return ptype not in WRITE_TYPES or _has(user or frappe.session.user, EMPLOYEE_EDITORS)


def lock_employee_role_permissions():
	"""Drop write rights on Employee that were given to other roles (so the form opens read-only)."""
	rights = ("write", "create", "delete", "import", "submit", "cancel", "amend")
	rights = [r for r in rights if frappe.get_meta("Custom DocPerm").has_field(r)]
	changed = False
	for p in frappe.get_all("Custom DocPerm", filters={"parent": "Employee"}, fields=["name", "role", *rights]):
		if p.role not in EMPLOYEE_EDITORS and any(p.get(r) for r in rights):
			frappe.db.set_value("Custom DocPerm", p.name, {r: 0 for r in rights}, update_modified=False)
			changed = True
	if changed:
		frappe.clear_cache(doctype="Employee")


# ------------------------------------------------------------------ own function
def own_functions(user=None):
	"""Functions this user belongs to; None means no limit."""
	user = user or frappe.session.user
	if _has(user, ALL_FUNCTIONS):
		return None
	found = set(frappe.get_all("User Permission", filters={"user": user, "allow": "Function"}, pluck="for_value"))
	for e in frappe.get_all("Employee", filters={"user_id": user, "status": "Active"}, fields=["custom_function", "department"]):
		fn = e.custom_function or (e.department and frappe.db.get_value("Department", e.department, "custom_function"))
		if fn:
			found.add(fn)
	return found


def _quoted(values):
	return ", ".join(frappe.db.escape(v) for v in sorted(values)) or "''"


def plan_condition(user=None):
	user = user or frappe.session.user
	fns = own_functions(user)
	if fns is None:
		return ""
	return (
		f"(`tabWorkforce Plan`.custom_function in ({_quoted(fns)}) or `tabWorkforce Plan`.owner = {frappe.db.escape(user)})"
	)


def _own_plans_sql(fns, user):
	return (
		"(select vfq_wp.name from `tabWorkforce Plan` vfq_wp "
		f"where vfq_wp.custom_function in ({_quoted(fns)}) or vfq_wp.owner = {frappe.db.escape(user)})"
	)


def requisition_condition(user=None):
	user = user or frappe.session.user
	fns = own_functions(user)
	if fns is None:
		return ""
	return (
		f"(`tabJob Requisition`.owner = {frappe.db.escape(user)} "
		f"or `tabJob Requisition`.custom_budget_plan in {_own_plans_sql(fns, user)})"
	)


def budget_condition(user=None):
	user = user or frappe.session.user
	fns = own_functions(user)
	if fns is None:
		return ""
	return (
		"(`tabBudget`.cost_center in (select vfq_cc.name from `tabCost Center` vfq_cc "
		"inner join `tabDepartment` vfq_d on vfq_d.name = vfq_cc.custom_department "
		f"where vfq_d.custom_function in ({_quoted(fns)})) "
		"or `tabBudget`.name in (select vfq_wp.budget_line from `tabWorkforce Plan` vfq_wp "
		f"where vfq_wp.custom_function in ({_quoted(fns)})))"
	)


def _in_list(doctype, name, condition):
	if not condition:
		return True
	return bool(frappe.db.sql(f"select 1 from `tab{doctype}` where name = %s and {condition} limit 1", name))  # nosemgrep


def plan_has_permission(doc, ptype=None, user=None, debug=False):
	user = user or frappe.session.user
	fns = own_functions(user)
	return fns is None or doc.is_new() or doc.owner == user or not doc.custom_function or doc.custom_function in fns


def requisition_has_permission(doc, ptype=None, user=None, debug=False):
	return doc.is_new() or _in_list("Job Requisition", doc.name, requisition_condition(user))


def budget_has_permission(doc, ptype=None, user=None, debug=False):
	return doc.is_new() or _in_list("Budget", doc.name, budget_condition(user))


# ------------------------------------------------------------------ Job Applicants
APPLICANT_READERS = HR_ROLES | CXO_ROLES | {"Recruitment Specialist", "Job Opening Vendor"}


def applicant_condition(user=None):
	"""Other users (Employee Self Service) see only the applicants who will report to them."""
	user = user or frappe.session.user
	if _has(user, APPLICANT_READERS):
		return ""
	mine = _quoted(frappe.get_all("Employee", filters={"user_id": user}, pluck="name"))
	return f"(`tabJob Applicant`.custom_reports_to in ({mine}) or `tabJob Applicant`.custom_hiring_manager in ({mine}))"


def applicant_has_permission(doc, ptype=None, user=None, debug=False):
	return doc.is_new() or _in_list("Job Applicant", doc.name, applicant_condition(user))


# ------------------------------------------------------------------ approvers to notify
PLAN_APPROVERS = {
	"Pending HOD Approval": "HOD",
	"Pending Functional Head Approval": "Functional Head",
	"Pending Head of OD and Total Rewards Approval": "Head of OD & Total Rewards",
	"Pending CAO Approval": "CAO",
	"Pending CEO Approval": "CEO / Final Approver",
}


def users_with_role(role):
	return frappe.db.sql_list(
		"""select distinct u.name from `tabUser` u inner join `tabHas Role` r on r.parent = u.name and r.parenttype = 'User'
		where r.role = %s and u.enabled = 1 and u.name not in ('Administrator', 'Guest')""",
		role,
	)


def set_plan_approvers(doc, method=None):
	"""Keep the people who must act next on the plan, so notifications reach exactly them."""
	role = PLAN_APPROVERS.get(doc.workflow_state)
	if not role:
		doc.custom_next_approvers = None
		return
	users = [u for u in users_with_role(role) if plan_has_permission(doc, "read", u)]
	if not users:
		users = users_with_role("HR Manager")
		frappe.msgprint(
			_("No active user with the role {0} belongs to function {1}, so nobody can approve this plan yet. HR Manager has been notified.").format(
				frappe.bold(role), frappe.bold(doc.custom_function)
			),
			title=_("No Approver Found"),
			indicator="orange",
		)
	doc.custom_next_approvers = ",".join([u for u in users if u != doc.owner] or users)


PLAN_STAGES = {
	"Pending HOD Approval": "hod",
	"Pending Functional Head Approval": "fh",
	"Pending Head of OD and Total Rewards Approval": "od",
	"Pending CAO Approval": "cao",
	"Pending CEO Approval": "ceo",
}


def record_plan_approval(doc, method=None):
	"""Who approved each stage and when, for the approval timeline. Starts over when the plan goes back to Draft."""
	before = doc.get_doc_before_save()
	old, new = (before.workflow_state if before else None), doc.workflow_state
	if old == new:
		return
	if new == "Draft":
		for k in PLAN_STAGES.values():
			doc.set(f"custom_{k}_approved_by", None)
			doc.set(f"custom_{k}_approved_on", None)
	elif old in PLAN_STAGES and new != "Rejected":
		doc.set(f"custom_{PLAN_STAGES[old]}_approved_by", frappe.session.user)
		doc.set(f"custom_{PLAN_STAGES[old]}_approved_on", frappe.utils.now_datetime())


def workforce_plan_validate(doc, method=None):
	if frappe.flags.in_install or frappe.flags.in_migrate:
		return
	record_plan_approval(doc)
	set_plan_approvers(doc)


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def cost_center_query(doctype, txt, searchfield, start, page_len, filters):
	"""Cost centers of the departments in the user's own function. A function without departments
	of its own can use any department cost center."""
	filters = frappe._dict(filters or {})
	cond = {"disabled": 0, "is_group": 0, "custom_department": ["is", "set"]}
	if filters.get("company"):
		cond["company"] = filters.company
	rows = frappe.get_all("Cost Center", filters=cond, fields=["name", "cost_center_name", "custom_department"], order_by="cost_center_name")
	fns = own_functions()
	if fns is not None:
		mine = set(frappe.get_all("Department", filters={"custom_function": ["in", list(fns) or [""]]}, pluck="name"))
		rows = [r for r in rows if r.custom_department in mine] or rows
	txt = (txt or "").lower()
	rows = [r for r in rows if txt in r.name.lower() or txt in r.cost_center_name.lower()]
	return [[r.name, r.cost_center_name] for r in rows[int(start or 0) : int(start or 0) + int(page_len or 20)]]


def check_department_function(department):
	"""Salary figures of a department are only for its own function."""
	fns = own_functions()
	fn = department and frappe.db.get_value("Department", department, "custom_function")
	if fns is not None and fn and fn not in fns:
		frappe.throw(_("You can only look up costs of your own function."), frappe.PermissionError)
