# Copyright (c) 2026, ERPion
# License: MIT
"""Conflict of Interest declaration of one employee (filled on the /coi page, see vfq_hr/coi.py)."""

import frappe
from frappe import _
from frappe.model.document import Document

from vfq_hr.coi import OPEN_STATUSES, apply_derived


class COIDeclaration(Document):
	def validate(self):
		if not self.is_new() and not self.flags.vfq_coi_system:
			before = self.get_doc_before_save()
			if before and before.status not in OPEN_STATUSES:
				frappe.throw(
					_("A submitted COI declaration cannot be changed. HR Manager can send it back to the employee for correction."),
					title=_("Declaration Locked"),
				)
		if self.is_new() and not self.flags.vfq_coi_system:
			frappe.throw(_("COI declarations are created by sending the COI form from the Employee record."))
		apply_derived(self)

	def on_trash(self):
		if self.status not in OPEN_STATUSES and "System Manager" not in frappe.get_roles():
			frappe.throw(_("A submitted COI declaration cannot be deleted."))
