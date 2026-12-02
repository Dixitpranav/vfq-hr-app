# Copyright (c) 2026, ERPion
# License: MIT
"""COI moved to the online form (/coi): replace the old 'reply with the signed copy' email template.

Only a template that still has the old wording is replaced, so a template HR already rewrote is kept.
"""

import json
import os

import frappe

from vfq_hr.coi import EMAIL_TEMPLATE

SEED = os.path.join(os.path.dirname(os.path.dirname(__file__)), "setup", "seed_data", "email_template_coi.json")


def execute():
	if not frappe.db.exists("Email Template", EMAIL_TEMPLATE):
		return
	doc = frappe.get_doc("Email Template", EMAIL_TEMPLATE)
	if "Reply to this same email" not in ((doc.response_html or "") + (doc.response or "")):
		return
	with open(SEED, encoding="utf-8") as fh:
		seed = json.load(fh)
	doc.response_html = seed["response_html"]
	doc.response = seed["response"]
	doc.flags.ignore_permissions = True
	doc.save()
