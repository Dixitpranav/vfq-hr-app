// VFQ HR: changing an employee's vendor shows what else changes (holidays, leave, probation) and
// applies it only after HR accepts. The rules are in vfq_hr/vendor_change.py.
function emp_vendor_table(rows) {
	const esc = (v) => frappe.utils.escape_html(String(v || "-"));
	return (
		`<table class="table table-bordered small"><thead><tr><th>${__("What changes")}</th><th>${__("Now")}</th><th>${__("New")}</th></tr></thead><tbody>` +
		rows
			.map(
				(r) =>
					`<tr><td><b>${esc(r.label)}</b></td><td>${esc(r.old)}</td><td>${esc(r.new)}` +
					(r.note ? `<div class="text-muted">${esc(r.note)}</div>` : "") +
					"</td></tr>"
			)
			.join("") +
		"</tbody></table>"
	);
}

function emp_confirm_vendor(frm) {
	return new Promise((resolve) => {
		let accepted = false;
		const load = async () => {
			const r = await frappe.call("vfq_hr.vendor_change.preview", {
				employee: frm.doc.name,
				vendor: frm.doc.custom_vendor || null,
				date: dialog.get_value("date"),
			});
			dialog.fields_dict.changes.$wrapper.html(emp_vendor_table(r.message || []));
		};
		const dialog = new frappe.ui.Dialog({
			title: __("Vendor change: please review"),
			size: "large",
			fields: [
				{ fieldname: "date", fieldtype: "Date", label: __("Effective From"), reqd: 1, default: frappe.datetime.get_today(), onchange: () => load() },
				{ fieldname: "changes", fieldtype: "HTML" },
			],
			primary_action_label: __("Accept and Update"),
			primary_action(values) {
				accepted = true;
				frm.doc.custom_vendor_effective_date = values.date;
				dialog.hide();
			},
			secondary_action_label: __("Cancel"),
			secondary_action: () => dialog.hide(),
		});
		dialog.onhide = () => {
			if (!accepted) frappe.validated = false;
			resolve();
		};
		dialog.show();
		load();
	});
}

frappe.ui.form.on("Employee", {
	refresh(frm) {
		if (!frm.is_dirty()) frm.vfq_saved_vendor = { name: frm.doc.name, vendor: frm.doc.custom_vendor || "" };
	},
	validate(frm) {
		const saved = frm.vfq_saved_vendor;
		if (frm.is_new() || !saved || saved.name !== frm.doc.name || saved.vendor === (frm.doc.custom_vendor || "")) return;
		return emp_confirm_vendor(frm);
	},
});
