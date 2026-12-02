# Server Script: Job Requisition - Sync Position Title
# Type: DocType Event | DocType: Job Requisition | Event: Before Validate
# Runs with the same variables as a Frappe Server Script (see vfq_hr/runner.py).

# Position Title (Position master) is the visible field; Designation is hidden but still used by Frappe HR.
# Designation follows Position Title (every Position has a Designation of the same name). An old record
# with only a Designation gets it as Position Title when that Position exists.
for r in (doc.get("custom_roles") or []):
    if r.role_classification:
        r.designation = r.role_classification
    elif r.designation and frappe.db.exists("Position", r.designation):
        r.role_classification = r.designation
