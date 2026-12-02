# Server Script: Job Applicant - Sync Position Title
# Type: DocType Event | DocType: Job Applicant | Event: Before Validate
# Runs with the same variables as a Frappe Server Script (see vfq_hr/runner.py).

# Position Title (Position master) is the visible field; Designation is hidden but still used by Frappe HR.
# Designation follows Position Title (every Position has a Designation of the same name). An old record
# with only a Designation gets it as Position Title when that Position exists.
if doc.custom_role_classification:
    doc.designation = doc.custom_role_classification
elif doc.designation and frappe.db.exists("Position", doc.designation):
    doc.custom_role_classification = doc.designation
