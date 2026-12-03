// VFQ HR: Budget Per Headcount and the cost on the role lines always agree (server: vfq_hr/budget.py).
// Lines with a cost drive the plan's figure; New Role lines take the plan's figure.
function wp_costed_rows(frm) {
	return (frm.doc.positions || []).filter((r) => r.role_type !== "New Role" && flt(r.existing_cost_usd) > 0);
}
function wp_line_average(frm) {
	const rows = wp_costed_rows(frm);
	const heads = rows.reduce((n, r) => n + cint(r.role_count), 0);
	return heads ? flt(rows.reduce((s, r) => s + flt(r.existing_cost_usd) * cint(r.role_count), 0) / heads, 2) : 0;
}
function wp_follow_lines(frm) {
	if (frm.doc.docstatus !== 0) return;
	const avg = wp_line_average(frm);
	if (avg && Math.abs(avg - flt(frm.doc.approved_budget)) > 0.005) frm.set_value("approved_budget", avg);
}
frappe.ui.form.on("Workforce Plan", {
	setup(frm) {
		frm.set_query("cost_center", () => ({ query: "vfq_hr.access.cost_center_query", filters: { company: frm.doc.custom_company || "" } }));
	},
	approved_budget(frm) {
		const avg = wp_line_average(frm);
		if (frm.doc.docstatus !== 0 || !avg || Math.abs(avg - flt(frm.doc.approved_budget)) <= 0.005) return;
		const rows = wp_costed_rows(frm);
		if (flt(frm.doc.approved_budget) > 0 && rows.every((r) => flt(r.existing_cost_usd) === flt(rows[0].existing_cost_usd))) {
			const value = flt(frm.doc.approved_budget);
			rows.forEach((r) => (r.existing_cost_usd = value));
			frm.refresh_field("positions");
			frappe.show_alert({ message: __("The cost on the role lines was updated to match."), indicator: "blue" });
		} else {
			frm.set_value("approved_budget", avg);
			frappe.show_alert({ message: __("Budget Per Headcount is the average cost of the role lines. Change it there."), indicator: "orange" });
		}
	},
});
frappe.ui.form.on("Workforce Plan Position", {
	existing_cost_usd: wp_follow_lines,
	role_count: wp_follow_lines,
	role_type: wp_follow_lines,
	positions_remove: wp_follow_lines,
});
