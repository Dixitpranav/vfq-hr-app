# Copyright (c) 2026, ERPion
# License: MIT
"""Static checks that run on any bench: every shipped script compiles and every hook target exists."""

import json
import os

import frappe
from frappe.tests.utils import FrappeTestCase

APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestVFQHRPackage(FrappeTestCase):
	def test_server_scripts_compile(self):
		with open(os.path.join(APP, "server_scripts", "registry.json")) as f:
			reg = json.load(f)
		for e in reg:
			path = os.path.join(APP, "server_scripts", "scripts", e["file"])
			from vfq_hr.runner import _restricted_compile

			with open(path) as fh:
				_restricted_compile(fh.read(), path)

	def test_hook_targets_resolve(self):
		hooks = frappe.get_hooks(app_name="vfq_hr")
		for dt, events in (hooks.get("doc_events") or {}).items():
			for fn in events.values():
				for f in fn if isinstance(fn, list) else [fn]:
					frappe.get_attr(f)
		for target in (hooks.get("override_whitelisted_methods") or {}).values():
			for t in target if isinstance(target, list) else [target]:
				frappe.get_attr(t)

	def test_final_workflow_states_are_submitted(self):
		"""Final approval submits the document (locks it); a submitted state never goes back to draft."""
		with open(os.path.join(APP, "fixtures", "08_workflow.json")) as f:
			workflows = {w["name"]: w for w in json.load(f)}
		final = {
			"Job Requisition Approval": ["Approved"],
			"Workforce Plan Approval": ["Approved"],
			"CXO Hiring Approval Workflow": ["Approved to onboard"],
			"Probation Review Workflow": ["Final Decision"],
			"Probation Extension Approval": ["Approved", "Rejected"],
			"Mid Year Review Workflow": ["Completed"],
			"Annual Performance Review Workflow": ["Finalized"],
			"Employee Exit Approval": ["Approved", "Rejected", "Exit Closed"],
			"Leave Application - Single/Multi Layer Approval": ["Approved", "Rejected"],
		}
		for name, states in final.items():
			for s in workflows[name]["states"]:
				if s["state"] in states:
					self.assertEqual(str(s["doc_status"]), "1", f"{name}: {s['state']}")
		for name, w in workflows.items():
			ds = {s["state"]: str(s["doc_status"]) for s in w["states"]}
			for t in w["transitions"]:
				self.assertFalse(
					ds[t["state"]] != "0" and ds[t["next_state"]] == "0",
					f"{name}: {t['state']} -> {t['next_state']} goes from submitted back to draft",
				)

	def test_reports_installed(self):
		with open(os.path.join(APP, "tools", "manifest.json")) as f:
			m = json.load(f)
		for r in m["reports"]:
			self.assertTrue(frappe.db.exists("Report", r), r)

	def test_coi_answers_and_conflict_flag(self):
		from vfq_hr.coi import apply_answers, apply_derived, missing_answers, relation_degree

		self.assertEqual(relation_degree("Father"), "First-degree")
		self.assertEqual(relation_degree("Cousin"), "Other relative")
		self.assertEqual(relation_degree("Spouse"), "Spouse / Fiancé")
		self.assertIsNone(relation_degree(None))

		doc = frappe.new_doc("COI Declaration")
		self.assertTrue(missing_answers(doc))
		apply_answers(doc, {
			"spouse_in_qatar": "Yes", "spouse_planning_to_bring": "Yes",
			"has_children": "No", "bring_children": "Yes",
			"has_vodafone_relatives": "Yes",
			"vodafone_relatives": [{"relative_name": "A", "relation_type": "Brother", "department": "IT"}],
			"has_related_business": "No",
			"related_businesses": [{"relative_name": "ignored", "relation_type": "Self", "company_name": "X"}],
			"has_ooredoo_relatives": "No", "has_former_colleagues": "No",
			"job_awareness": "LinkedIn", "declaration_accepted": 1,
			"signature": "data:image/png;base64,AAAA",
		})
		# follow-ups that do not apply are cleared; tables of NO answers are dropped
		self.assertIsNone(doc.spouse_planning_to_bring)
		self.assertIsNone(doc.bring_children)
		self.assertEqual(len(doc.related_businesses), 0)
		self.assertEqual(missing_answers(doc), [])
		apply_derived(doc)
		self.assertEqual(doc.potential_conflict, 1)
		self.assertEqual(doc.vodafone_relatives[0].relation_degree, "First-degree")

	def test_org_masters(self):
		seed = os.path.join(APP, "setup", "seed_data")
		with open(os.path.join(seed, "function.json")) as f:
			functions = [r["function_name"] for r in json.load(f)]
		self.assertEqual(len(functions), 11)
		self.assertIn("Administrative Directorate", functions)
		with open(os.path.join(seed, "department.json")) as f:
			depts = json.load(f)
		groups = {d["department_name"] for d in depts if d["parent"] == "All Departments"}
		self.assertEqual(len(groups), 10)
		for d in depts:
			self.assertTrue(d["parent"] == "All Departments" or d["parent"] in groups, d)
			self.assertEqual(d["custom_function"], "Technology Directorate")
		# every Position Title field links to the Position master
		from vfq_hr.masters import POSITION_FIELDS

		for dt, fn in POSITION_FIELDS:
			self.assertEqual(frappe.get_meta(dt).get_field(fn).options, "Position", f"{dt}.{fn}")
