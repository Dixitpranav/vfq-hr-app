// VFQ HR: Job Applicant follows the workflow only.
// - Shortlist / Schedule Interview ask for every missing detail in a popup before moving on.
// - Onboard needs the salary components to add up to the Agreed Salary.
// - Frappe HR's own buttons that skip the workflow are removed.
const JA_CORE_BUTTONS = ["Shortlist", "Reject", "Schedule Interview", "Create Employee", "Create Job Offer", "View Job Offer"];

function ja_hide_shortcuts(frm) {
	JA_CORE_BUTTONS.forEach((b) => frm.remove_custom_button(__(b)));
	$(frm.dashboard && frm.dashboard.parent).find(".btn-new").remove();
}

function ja_ctc_hint(frm) {
	const field = frm.fields_dict.custom_ctc_components;
	if (!field || !field.$wrapper) return;
	field.$wrapper.find(".ja-ctc-hint").remove();
	const total = (frm.doc.custom_ctc_components || [])
		.filter((r) => r.type !== "Deduction")
		.reduce((sum, r) => sum + flt(r.amount_yearly), 0);
	const agreed = flt(frm.doc.custom_agreed_salary);
	if (!agreed || !total) return;
	const diff = agreed - total;
	const text =
		Math.abs(diff) <= 0.5
			? __("Matches the Agreed Salary.")
			: __("Components total {0}; the Agreed Salary is {1} ({2} {3}).", [
					format_currency(total, "USD"),
					format_currency(agreed, "USD"),
					format_currency(Math.abs(diff), "USD"),
					diff > 0 ? __("still to add") : __("too much"),
			  ]);
	$('<div class="ja-ctc-hint small mt-2"></div>')
		.css("color", Math.abs(diff) <= 0.5 ? "#16a34a" : "#b45309")
		.text(text)
		.appendTo(field.$wrapper);
}

function ja_ask_details(frm, action, fields) {
	return new Promise((resolve, reject) => {
		let done = false;
		const half = Math.ceil(fields.length / 2);
		const layout = [
			{ fieldtype: "HTML", options: `<p>${__("These details are needed before the applicant can move to the next stage.")}</p>` },
			{ fieldtype: "Section Break" },
			...fields.slice(0, half),
			...(fields.length > 1 ? [{ fieldtype: "Column Break" }] : []),
			...fields.slice(half),
		];
		const dialog = new frappe.ui.Dialog({
			title: __("Details needed to {0}", [__(action)]),
			size: fields.length > 3 ? "large" : "small",
			fields: layout,
			primary_action_label: __("Save and {0}", [__(action)]),
			primary_action(values) {
				const zero = fields.find((f) => f.fieldtype === "Currency" && flt(values[f.fieldname]) <= 0);
				if (zero) {
					frappe.msgprint(__("{0} must be more than zero.", [zero.label]));
					return;
				}
				frappe
					.call({
						method: "vfq_hr.hiring.save_applicant_details",
						args: { applicant: frm.doc.name, action, values },
						freeze: true,
					})
					.then((r) => {
						if (r.exc) return;
						done = true;
						dialog.hide();
						frappe.dom.freeze();
						resolve();
					});
			},
		});
		dialog.onhide = () => {
			if (!done) {
				frm.selected_workflow_action = null;
				reject();
			}
		};
		dialog.show();
	});
}

frappe.ui.form.on("Job Applicant", {
	setup(frm) {
		frm.make_methods = {};
		frm.set_query("salary_component", "custom_ctc_components", () => ({
			filters: { disabled: 0, type: ["!=", "Deduction"] },
		}));
	},
	refresh(frm) {
		ja_hide_shortcuts(frm);
		setTimeout(() => ja_hide_shortcuts(frm), 800);
		frm.toggle_display("custom_interview_date", !frm.is_new() && (frm.doc.custom_recruitment_status || "Open") !== "Open");
		ja_ctc_hint(frm);
	},
	custom_agreed_salary: ja_ctc_hint,
	async before_workflow_action(frm) {
		const action = frm.selected_workflow_action;
		if (!["Schedule Interview", "Shortlist", "Onboard"].includes(action)) return;
		const r = await frappe.call("vfq_hr.hiring.applicant_checklist", { applicant: frm.doc.name, action });
		const check = r.message || {};
		if (action === "Onboard" && check.ctc_problem) {
			frappe.dom.unfreeze();
			frappe.msgprint({ title: __("CTC Breakdown Required"), message: check.ctc_problem, indicator: "orange" });
			frm.scroll_to_field("custom_ctc_components");
			frm.selected_workflow_action = null;
			return Promise.reject();
		}
		if (!(check.fields || []).length) return;
		frappe.dom.unfreeze();
		return ja_ask_details(frm, action, check.fields);
	},
});

frappe.ui.form.on("Job Applicant Salary Component", {
	salary_component: (frm) => setTimeout(() => ja_ctc_hint(frm), 300),
	amount_yearly(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		frappe.model.set_value(cdt, cdn, "amount_monthly", flt(row.amount_yearly) / 12);
		ja_ctc_hint(frm);
	},
	custom_ctc_components_remove: ja_ctc_hint,
});
