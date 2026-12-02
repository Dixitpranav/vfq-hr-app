# Copyright (c) 2026, ERPion
# License: MIT
"""/coi: the employee's Conflict of Interest declaration form (see vfq_hr/coi.py)."""

from vfq_hr.coi import page_context

no_cache = 1


def get_context(context):
	return page_context(context)
