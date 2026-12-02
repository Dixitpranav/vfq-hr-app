# Copyright (c) 2026, ERPion
# License: MIT
"""Position master: the Position Title picked across the hiring flow.

Frappe HR still uses the standard (hidden) Designation fields, so every Position is mirrored to a
Designation of the same name; the flow's sync scripts copy Position Title into Designation.
"""

import frappe
from frappe.model.document import Document


class Position(Document):
	def validate(self):
		self.position_name = (self.position_name or "").strip()

	def on_update(self):
		ensure_designation(self.position_name)


def ensure_designation(name):
	if name and not frappe.db.exists("Designation", name):
		frappe.get_doc({"doctype": "Designation", "designation_name": name}).insert(ignore_permissions=True)
