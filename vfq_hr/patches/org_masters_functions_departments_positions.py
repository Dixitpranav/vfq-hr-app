# Copyright (c) 2026, ERPion
# License: MIT
"""16.0.22: Functions, Departments / Sub-Departments and Positions follow the lists in
setup/seed_data; existing records are moved onto them (see vfq_hr/masters.py)."""


def execute():
	from vfq_hr.masters import sync_org_masters

	sync_org_masters()
