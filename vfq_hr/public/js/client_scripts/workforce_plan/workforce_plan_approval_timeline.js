// VFQ HR: approval progress of a Workforce Plan (same timeline as the CXO Hiring Approval).
function wp_render_timeline(frm) {
	const d = frm.doc;
	const stage = (label, state, key) => ({ label, state, by: d[`custom_${key}_approved_by`], on: d[`custom_${key}_approved_on`] });
	vfq_render_timeline(
		frm,
		[
			{ label: __("Created"), state: "Draft", by: d.owner, on: d.creation },
			stage(__("HOD"), "Pending HOD Approval", "hod"),
			stage(__("Functional Head"), "Pending Functional Head Approval", "fh"),
			stage(__("Head of OD"), "Pending Head of OD and Total Rewards Approval", "od"),
			stage(__("CAO"), "Pending CAO Approval", "cao"),
			stage(__("CEO"), "Pending CEO Approval", "ceo"),
		],
		["Approved"]
	);
}
frappe.ui.form.on("Workforce Plan", { refresh: wp_render_timeline, workflow_state: wp_render_timeline });
