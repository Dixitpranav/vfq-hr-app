# Copyright (c) 2026, ERPion
# License: MIT
"""Workforce Plan money: cost per head, what each hire reserves, overruns and the ledger accrual."""

import json

import frappe
from frappe import _
from frappe.utils import flt, fmt_money


# ------------------------------------------------------------------ cost per head
def align_cost_per_head(doc, method=None):
	"""Budget Per Headcount and the role lines always agree: it is the average of the lines that carry a
	cost, and lines without one (New Role) take the plan's figure."""
	if doc.docstatus != 0:
		return
	rows = doc.get("positions") or []
	costed = [r for r in rows if r.role_type != "New Role" and flt(r.existing_cost_usd) > 0]
	heads = sum(flt(r.role_count) for r in costed)
	if heads:
		doc.approved_budget = flt(sum(flt(r.existing_cost_usd) * flt(r.role_count) for r in costed) / heads, 2)
	for r in rows:
		if r not in costed:
			r.existing_cost_usd = flt(doc.approved_budget)


# ------------------------------------------------------------------ reserve the agreed salary
def requisition_per_head(job_title):
	"""Average per head the Job Requisition committed on its plan (0 when nothing is committed)."""
	jr = frappe.db.get_value("Job Opening", job_title, "job_requisition") if job_title else None
	if not jr:
		return 0
	r = frappe.db.get_value("Job Requisition", jr, ["no_of_positions", "custom_annual_budget_impact",
		"custom_budget_consumed", "custom_commitment_released"], as_dict=True)
	if not r or not r.custom_budget_consumed or r.custom_commitment_released or not flt(r.no_of_positions):
		return 0
	return flt(r.custom_annual_budget_impact) / flt(r.no_of_positions)


def _add_committed(plan_name, amount):
	plan = frappe.get_doc("Workforce Plan", plan_name, for_update=True)
	committed = max(flt(plan.committed_budget) + flt(amount), 0)
	total = flt(plan.total_budget_impact)
	plan.db_set({
		"committed_budget": committed,
		"remaining_budget": total - committed - flt(plan.consumed_budget),
		"custom_budget_utilization_pct": (committed + flt(plan.consumed_budget)) / total * 100 if total else 0,
	})


def sync_reservation(doc, method=None):
	"""From CXO approval until onboarding the plan holds the applicant's Agreed Salary instead of the
	requisition's average per head. Backing off puts the average back."""
	if getattr(frappe.flags, "vfq_hr_disable_logic", False) or not doc.custom_budget_plan:
		return
	if doc.custom_recruitment_status == "Onboarded":
		return  # released by "Consume Budget Automatically"
	held = flt(doc.custom_reserved_budget)
	target = flt(doc.custom_agreed_salary) if doc.custom_recruitment_status == "Approved to onboard" else 0
	if held == target:
		return
	average = requisition_per_head(doc.job_title)
	if not average:
		return
	_add_committed(doc.custom_budget_plan, (target or average) - (held or average))
	doc.db_set("custom_reserved_budget", target)


# ------------------------------------------------------------------ overrun on the CXO approval
def set_cxo_overrun(doc, method=None):
	"""How far the agreed salaries go over what the plan has left for these hires: its remaining budget
	plus the amount already held for the same people."""
	before = doc.get_doc_before_save()
	if before and before.docstatus == 1:
		return
	plans = {}
	for row in doc.get("applicants") or []:
		ja = frappe.db.get_value("Job Applicant", row.job_applicant,
			["custom_budget_plan", "custom_agreed_salary", "custom_reserved_budget", "job_title"], as_dict=True)
		if not ja or not ja.custom_budget_plan:
			continue
		p = plans.setdefault(ja.custom_budget_plan, {"agreed": 0, "held": 0})
		p["agreed"] += flt(ja.custom_agreed_salary)
		p["held"] += flt(ja.custom_reserved_budget) or requisition_per_head(ja.job_title)
	over, notes = 0, []
	for name, p in plans.items():
		wp = frappe.db.get_value("Workforce Plan", name, ["total_budget_impact", "committed_budget", "consumed_budget"], as_dict=True)
		available = flt(wp.total_budget_impact) - flt(wp.committed_budget) - flt(wp.consumed_budget) + p["held"]
		excess = p["agreed"] - available
		if excess > 0.5:
			over += excess
			notes.append(_("{0}: agreed salaries {1}, budget left {2}, over by {3}").format(
				name, fmt_money(p["agreed"], currency="USD"), fmt_money(available, currency="USD"),
				"<b>" + fmt_money(excess, currency="USD") + "</b>"))
	doc.custom_budget_overrun_usd = over
	if notes:
		alert = '<div style="background:#fee2e2;color:#991b1b;padding:8px 12px;border-radius:6px;margin-bottom:8px"><b>'
		doc.workforce_plan_summary = alert + _("Over the Workforce Plan budget") + "</b><br>" + "<br>".join(notes) + "</div>" + (doc.workforce_plan_summary or "")
		if not before or flt(before.custom_budget_overrun_usd) != flt(over):
			frappe.msgprint("<br>".join(notes), title=_("Over the Workforce Plan budget"), indicator="red")


# ------------------------------------------------------------------ Last Posted to Ledger
def _accrual(doc):
	try:
		return json.loads(doc.get("custom_vfq_plan_accrual") or "{}")
	except ValueError:
		return {}


def journal_entry_on_submit(doc, method=None):
	"""The plan's "Last Posted to Ledger" moves only when Finance submits the accrual entry."""
	for plan, amount in _accrual(doc).items():
		posted = flt(frappe.db.get_value("Workforce Plan", plan, "custom_last_posted_consumed_budget"))
		frappe.db.set_value("Workforce Plan", plan, "custom_last_posted_consumed_budget", posted + flt(amount))


def journal_entry_on_cancel(doc, method=None):
	for plan, amount in _accrual(doc).items():
		posted = flt(frappe.db.get_value("Workforce Plan", plan, "custom_last_posted_consumed_budget"))
		frappe.db.set_value("Workforce Plan", plan, "custom_last_posted_consumed_budget", max(posted - flt(amount), 0))


def accrual_pending(plan):
	"""Draft accrual entry that already covers this plan (so it is not accrued twice)."""
	return frappe.db.get_value("Journal Entry", {"docstatus": 0, "custom_vfq_plan_accrual": ["like", f'%"{plan}"%']}, "name")
