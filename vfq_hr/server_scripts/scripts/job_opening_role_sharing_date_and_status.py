# Server Script: Job Opening - Role Sharing Date and Status
# Type: DocType Event | DocType: Job Opening | Event: Before Save
# Runs with the same variables as a Frappe Server Script (see vfq_hr/runner.py).

# The Job Opening is submitted when it is shared with the vendor ("Save & Share with vendor").
# A draft can be saved freely; on submit a non-confidential opening needs the Role sharing date.
shared_status = "Open & To be shared with vendor"
confidential = frappe.utils.cint(doc.get("custom_confidential_hiring"))
if doc.docstatus == 1 and not confidential and doc.status != "Closed" and not doc.custom_vendor_push_date:
    frappe.throw("Please enter the Role sharing date before submitting this Job Opening (use Save & Share with vendor).", title="Role sharing date required")
if doc.docstatus == 1 and doc.custom_vendor_push_date and doc.status == "Open":
    doc.status = shared_status
