# Copyright (c) 2026, ERPion
# License: MIT
"""Changing an employee's vendor: what follows from it, and applying it.

The Employee form shows preview() in a popup; after HR accepts, the save runs apply_vendor_change().
Holiday list, leave policy and (while on probation) the probation end date follow the new vendor from
the change date. Leave already taken stays on record under the old policy.
"""

import frappe
from frappe import _
from frappe.utils import add_days, add_months, cint, date_diff, flt, formatdate, getdate, nowdate

from vfq_hr.employee_defaults import QATAR_LIST

VENDOR_EDITORS = {"HR Manager", "HR User", "System Manager"}


# ------------------------------------------------------------------ rules
def holiday_list_for(vendor, company):
	hl = frappe.db.get_value("Supplier", vendor, "custom_holiday_list") if vendor else None
	hl = hl or frappe.get_cached_value("Company", company, "default_holiday_list") or QATAR_LIST
	return hl if frappe.db.exists("Holiday List", hl) else None


def leave_policy_for(emp, vendor):
	"""Best matching Leave Policy Mapping (same scoring as the automatic leave assignment)."""
	facts = {
		"vendor": vendor,
		"vendor_country": frappe.db.get_value("Supplier", vendor, "country") if vendor else None,
		"company": emp.company,
		"work_country": emp.get("custom_work_country") or frappe.db.get_value("Company", emp.company, "country"),
		"gender": emp.gender,
		"employment_type": emp.employment_type,
	}
	best = None
	for m in frappe.get_all("Leave Policy Mapping", filters={"enabled": 1}, fields=["leave_policy", "priority", *facts]):
		keys = [k for k in facts if m.get(k)]
		if all(m.get(k) == facts[k] for k in keys):
			score = cint(m.priority) * 10 + len(keys)
			if best is None or score > best[0]:
				best = (score, m.leave_policy)
	return best[1] if best else None


def current_assignment(employee, date):
	rows = frappe.get_all("Leave Policy Assignment", filters={"employee": employee, "docstatus": 1,
		"effective_from": ["<=", date], "effective_to": [">=", date]},
		fields=["name", "leave_policy", "effective_from", "effective_to"], order_by="effective_from desc", limit=1)
	return rows[0] if rows else None


def _changes(emp, vendor, date):
	date = getdate(date or nowdate())
	out = {"date": date}
	hl = holiday_list_for(vendor, emp.company)
	if hl and hl != emp.holiday_list:
		out["holiday_list"] = hl
	policy, cur = leave_policy_for(emp, vendor), current_assignment(emp.name, date)
	if cur and policy and policy != cur.leave_policy:
		out["leave"] = {"policy": policy, "current": cur}
	months = cint(frappe.db.get_value("Supplier", vendor, "custom_probation_period_months")) if vendor else 0
	if (months and emp.get("custom_confirmation_status") == "Probation" and emp.date_of_joining
			and not cint(emp.get("custom_probation_extension_count")) and months != cint(emp.get("custom_probation_months"))):
		out["probation"] = {"months": months, "end": add_months(getdate(emp.date_of_joining), months)}
	return out


@frappe.whitelist()
def preview(employee: str, vendor: str | None = None, date: str | None = None):
	"""Rows for the popup: what changes, from what, to what."""
	emp = frappe.get_doc("Employee", employee)
	emp.check_permission("write")
	c = _changes(emp, vendor, date)
	rows = [{"label": _("Vendor"), "old": emp.custom_vendor, "new": vendor}]
	if c.get("holiday_list"):
		rows.append({"label": _("Holiday List"), "old": emp.holiday_list, "new": c["holiday_list"]})
	if c.get("leave"):
		cur = c["leave"]["current"]
		title = lambda p: frappe.db.get_value("Leave Policy", p, "title") or p  # noqa: E731
		rows.append({"label": _("Leave Policy"), "old": title(cur.leave_policy), "new": title(c["leave"]["policy"]),
			"note": _("New balance is pro-rated from {0} to {1}. Leave already taken stays on record.").format(
				formatdate(c["date"]), formatdate(cur.effective_to))})
		later = frappe.db.count("Leave Application", {"employee": employee, "docstatus": 1, "to_date": [">=", c["date"]]})
		if later:
			rows.append({"label": _("Approved Leave"), "old": "", "new": _("{0} after the change date").format(later),
				"note": _("It will be deducted from the new balance. Please check it.")})
	if c.get("probation"):
		rows.append({"label": _("Probation End Date"), "old": emp.custom_probation_end_date and formatdate(emp.custom_probation_end_date),
			"new": formatdate(c["probation"]["end"])})
	return rows


# ------------------------------------------------------------------ applying
def _vendor_changed(doc):
	before = doc.get_doc_before_save()
	return before and (before.custom_vendor or None) != (doc.custom_vendor or None)


def _off():
	f = frappe.flags
	return f.in_install or f.in_migrate or getattr(f, "vfq_hr_disable_logic", False)


def employee_validate(doc, method=None):
	if _off() or not _vendor_changed(doc):
		return
	c = _changes(doc, doc.custom_vendor, doc.custom_vendor_effective_date)
	doc.flags.vfq_vendor_changes = c
	doc.custom_vendor_effective_date = c["date"]
	if c.get("holiday_list"):
		doc.holiday_list = c["holiday_list"]
	if c.get("probation"):
		doc.custom_probation_months = c["probation"]["months"]
		doc.custom_probation_end_date = c["probation"]["end"]


def apply_vendor_change(doc, method=None):
	c = doc.flags.pop("vfq_vendor_changes", None)
	if not c:
		return
	done = [_("Vendor changed to {0} from {1}.").format(doc.custom_vendor or "-", formatdate(c["date"]))]
	if c.get("holiday_list"):
		done.append(_("Holiday list: {0}.").format(c["holiday_list"]))
	if c.get("leave"):
		_switch_leave_policy(doc, c["leave"]["current"], c["leave"]["policy"], c["date"])
		done.append(_("Leave policy: {0}.").format(c["leave"]["policy"]))
	if c.get("probation"):
		done.append(_("Probation ends {0}.").format(formatdate(c["probation"]["end"])))
	doc.add_comment("Info", " ".join(done))


def _switch_leave_policy(emp, cur, policy, date):
	"""End the running policy the day before `date` and start the new one for the rest of the period."""
	start, end, last = getdate(cur.effective_from), getdate(cur.effective_to), add_days(date, -1)
	allocations = frappe.get_all("Leave Allocation", filters={"leave_policy_assignment": cur.name, "docstatus": 1}, pluck="name")
	if date <= start:
		for name in allocations:
			frappe.get_doc("Leave Allocation", name).cancel()
		old = frappe.get_doc("Leave Policy Assignment", cur.name)
		if old.docstatus == 1:
			old.reload()
			old.flags.ignore_permissions = True
			old.cancel()
	else:
		for name in allocations:
			_shorten_allocation(name, last)
		frappe.db.set_value("Leave Policy Assignment", cur.name, "effective_to", last)

	lpa = frappe.get_doc({"doctype": "Leave Policy Assignment", "employee": emp.name, "leave_policy": policy,
		"assignment_based_on": "", "effective_from": max(date, start), "effective_to": end, "carry_forward": 1})
	share = (date_diff(end, max(date, start)) + 1) / (date_diff(end, start) + 1)
	full = lpa.get_new_leaves

	def pro_rated(annual_allocation, leave_details, date_of_joining):
		leaves = full(annual_allocation, leave_details, date_of_joining)
		return leaves if leave_details.is_earned_leave or leave_details.is_compensatory else flt(round(leaves * share * 2) / 2)

	lpa.get_new_leaves = pro_rated
	lpa.flags.ignore_permissions = True
	lpa.insert()
	lpa.submit()


def _shorten_allocation(name, last):
	from hrms.hr.doctype.leave_application.leave_application import get_leaves_for_period

	la = frappe.get_doc("Leave Allocation", name)
	start, end = getdate(la.from_date), getdate(la.to_date)
	if end <= last:
		return
	values = {"to_date": last}
	if not frappe.db.get_value("Leave Type", la.leave_type, "is_earned_leave"):
		share = (date_diff(last, start) + 1) / (date_diff(end, start) + 1)
		taken = abs(flt(get_leaves_for_period(la.employee, la.leave_type, start, last)))
		new = max(flt(round(flt(la.new_leaves_allocated) * share * 2) / 2), taken - flt(la.unused_leaves))
		values["new_leaves_allocated"] = new
		values["total_leaves_allocated"] = flt(la.unused_leaves) + new
		frappe.db.set_value("Leave Ledger Entry", {"transaction_type": "Leave Allocation", "transaction_name": name,
			"is_carry_forward": 0, "is_expired": 0}, "leaves", new)
	la.db_set(values)
	frappe.db.set_value("Leave Ledger Entry", {"transaction_type": "Leave Allocation", "transaction_name": name}, "to_date", last)


# ------------------------------------------------------------------ Job Opening
def job_opening_vendor_guard(doc, method=None):
	"""HR may add a vendor that was missing on the Job Requisition, also after the opening was submitted."""
	if _off() or not _vendor_changed(doc):
		return
	if frappe.session.user != "Administrator" and not (VENDOR_EDITORS & set(frappe.get_roles())):
		frappe.throw(_("Only HR can change the vendor of a Job Opening."), title=_("Not Permitted"))
	if doc.docstatus == 1 and doc.get_doc_before_save().custom_vendor:
		frappe.throw(_("This Job Opening already has a vendor and is submitted, so the vendor cannot be changed."), title=_("Locked"))


def job_opening_vendor_added(doc, method=None):
	"""Applicants on this opening that have no vendor yet get the one HR added."""
	if _off() or not doc.custom_vendor or not _vendor_changed(doc):
		return
	for name in frappe.get_all("Job Applicant", filters={"job_title": doc.name, "custom_vendor": ["is", "not set"],
			"custom_recruitment_status": ["!=", "Onboarded"]}, pluck="name"):
		frappe.db.set_value("Job Applicant", name, "custom_vendor", doc.custom_vendor)


@frappe.whitelist(methods=["POST"])
def add_job_opening_vendor(job_opening: str, vendor: str):
	doc = frappe.get_doc("Job Opening", job_opening)
	doc.check_permission("write")
	doc.custom_vendor = vendor
	doc.save()
