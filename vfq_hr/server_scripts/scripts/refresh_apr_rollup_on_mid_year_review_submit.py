# Server Script: Refresh APR Rollup on Mid-Year Review Submit
# Type: DocType Event | DocType: Mid-Year Review | Event: After Save
# Runs with the same variables as a Frappe Server Script (see vfq_hr/runner.py).

if doc.employee and doc.workflow_state == "Completed":
    # Finalized (submitted) annual reviews are locked; only open ones are refreshed.
    apr_names = frappe.get_all("Annual Performance Review", filters={"employee": doc.employee, "docstatus": 0}, pluck="name")
    for apr_name in apr_names:
        apr = frappe.get_doc("Annual Performance Review", apr_name)
        apr.save(ignore_permissions=True)
