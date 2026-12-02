// VFQ HR: Job Applicant form extras
// 1) The core HRMS buttons (Shortlist / Reject / Schedule Interview) follow the core status, which
//    stays "Open"; the VFQ workflow drives the stage, so hide them once the workflow has moved on.
// 2) Monthly CTC values are rounded to the field precision, so an unchanged applicant does not
//    open as "Not Saved".
frappe.ui.form.on("Job Applicant", {
	refresh(frm) {
		if (frm.doc.custom_recruitment_status && frm.doc.custom_recruitment_status !== "Open") {
			["Shortlist", "Reject", "Schedule Interview", "Interview", "Job Offer"].forEach((b) => frm.remove_custom_button(__(b)));
		}
		setTimeout(() => {
			if (!frm.is_dirty() || frm.is_new()) return;
			const fields = ["custom_ctc_basic_monthly", "custom_ctc_allowance_monthly", "custom_ctc_gross_monthly", "custom_ctc_total_monthly"];
			let only_rounding = true;
			frappe.db.get_value("Job Applicant", frm.doc.name, fields).then((r) => {
				const saved = r.message || {};
				fields.forEach((f) => {
					if (Math.abs(flt(saved[f], 2) - flt(frm.doc[f], 2)) > 0.005) only_rounding = false;
					else frm.doc[f] = saved[f];
				});
				if (only_rounding) {
					frm.doc.__unsaved = 0;
					frm.page.clear_indicator();
					frm.refresh_header();
				}
			});
		}, 600);
	},
});
