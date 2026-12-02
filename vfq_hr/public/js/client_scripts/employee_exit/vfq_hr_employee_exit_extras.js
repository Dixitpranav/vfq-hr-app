// VFQ HR: Employee Exit form extras
// Employees may not be allowed to read their manager's Employee record, so the Reports To link
// would otherwise borrow a wrong title. Show the stored manager name (or just the ID) instead.
frappe.ui.form.on("Employee Exit", {
	refresh(frm) {
		vfq_hr_fix_manager_title(frm);
	},
	reports_to(frm) {
		vfq_hr_fix_manager_title(frm);
	},
	custom_reports_to_name(frm) {
		vfq_hr_fix_manager_title(frm);
	},
});

function vfq_hr_fix_manager_title(frm) {
	if (!frm.doc.reports_to) return;
	frappe.utils.add_link_title("Employee", frm.doc.reports_to, frm.doc.custom_reports_to_name || frm.doc.reports_to);
	frm.refresh_field("reports_to");
}
