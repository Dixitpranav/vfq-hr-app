// VFQ HR: Probation Review form extras
// 1) Reports To / Reviewer links could borrow a wrong title; show the stored names instead.
// 2) Feedback fields are mandatory by workflow step, not by the user's roles (a user holding
//    both HR Manager and Reporting Manager must not be forced to write HR feedback at Draft).
frappe.ui.form.on("Probation Review", {
	refresh(frm) {
		const fix = (f, n) => {
			if (frm.doc[f]) {
				frappe.utils.add_link_title("Employee", frm.doc[f], frm.doc[n] || frm.doc[f]);
				frm.refresh_field(f);
			}
		};
		fix("reports_to", "custom_reports_to_name");
		fix("reviewer", "custom_reviewer_name");
		const st = frm.doc.workflow_state || "Draft";
		frm.toggle_reqd("manager_feedback", ["Manager Review", "HR Review"].includes(st));
		frm.toggle_reqd("hr_feedback", st === "HR Review");
	},
});
