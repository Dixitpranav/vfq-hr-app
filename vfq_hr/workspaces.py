# Copyright (c) 2026, ERPion
# License: MIT
"""Workspace pages: leave out shortcuts whose counter filters on a field the user may not read
(e.g. Employee COI Status); opening such a page otherwise shows a permission error."""

import json

import frappe
from frappe.desk import desktop

from vfq_hr.access import HR_ROLES, _has

# Shortcuts only HR works with.
HR_ONLY = {"Pending Activation", "COI Awaiting Employee", "Activation and COI Status"}


@frappe.whitelist()
@frappe.read_only()
def get_desktop_page(page: str):
	data = desktop.get_desktop_page(page)
	shortcuts = (data or {}).get("shortcuts") or {}
	if shortcuts.get("items"):
		shortcuts["items"] = [s for s in shortcuts["items"] if _readable(s)]
	return data


def _readable(shortcut):
	if shortcut.get("label") in HR_ONLY and not _has(frappe.session.user, HR_ROLES):
		return False
	if shortcut.get("type") != "DocType" or not shortcut.get("stats_filter"):
		return True
	try:
		used = {f[1] for f in json.loads(shortcut["stats_filter"]) if isinstance(f, list) and len(f) > 2}
	except (ValueError, TypeError):
		return True
	meta = frappe.get_meta(shortcut["link_to"])
	levels = set(meta.get_permlevel_access("read"))
	return all(not df or df.permlevel in levels for df in map(meta.get_field, used))
