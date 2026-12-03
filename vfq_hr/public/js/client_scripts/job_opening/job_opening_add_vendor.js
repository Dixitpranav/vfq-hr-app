// VFQ HR: a vendor that was not on the Job Requisition can be added by HR, also after the opening is submitted.
frappe.ui.form.on("Job Opening", {
	refresh(frm) {
		const hr = frappe.session.user === "Administrator" || ["HR Manager", "HR User", "System Manager"].some((r) => frappe.user_roles.includes(r));
		if (!hr || frm.doc.docstatus !== 1 || frm.doc.custom_vendor || frm.doc.status === "Closed") return;
		frm.add_custom_button(__("Add Vendor"), () => {
			frappe.prompt(
				{ fieldname: "vendor", fieldtype: "Link", options: "Supplier", label: __("Vendor"), reqd: 1 },
				({ vendor }) =>
					frappe
						.call({ method: "vfq_hr.vendor_change.add_job_opening_vendor", args: { job_opening: frm.doc.name, vendor }, freeze: true })
						.then((r) => {
							if (r.exc) return;
							frappe.show_alert({ message: __("Vendor added"), indicator: "green" });
							frm.reload_doc();
						}),
				__("Add Vendor"),
				__("Add")
			);
		});
	},
});
