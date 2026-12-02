// Copyright (c) 2026, ERPion
// License: MIT
// COI Declaration (HR view): status, resend link, send back for correction, PDF.
frappe.ui.form.on("COI Declaration", {
	refresh(frm) {
		frm.disable_save();
		const roles = frappe.user_roles || [];
		const has = (list) => list.some((r) => roles.includes(r)) || frappe.session.user === "Administrator";
		const open = ["Pending", "Draft", "Sent Back"].includes(frm.doc.status);
		const fmt = (v) => (v ? frappe.datetime.str_to_user(v) : "");

		if (open) {
			const expired = frm.doc.link_expires_on && frappe.datetime.str_to_obj(frm.doc.link_expires_on) < new Date();
			frm.set_intro(
				expired
					? __("The employee's link expired on {0}. Resend the COI form to issue a new 2-day link.", [fmt(frm.doc.link_expires_on)])
					: __("Waiting for the employee ({0}). Link valid until {1}.", [frm.doc.status, fmt(frm.doc.link_expires_on)]),
				expired ? "orange" : "blue"
			);
			if (has(["HR Ops", "HR Manager", "System Manager"])) {
				frm.add_custom_button(__("Resend COI Form"), () =>
					frappe.call({ method: "send_coi_form", args: { employee: frm.doc.employee }, freeze: true }).then((r) => {
						const m = r.message || {};
						frappe.show_alert({ message: m.note || m.status, indicator: m.status === "Sent" ? "green" : "orange" }, 10);
						frm.reload_doc();
					})
				);
			}
		} else if (frm.doc.status === "Submitted") {
			frm.set_intro(__("Submitted by the employee on {0}. Locked.", [fmt(frm.doc.submitted_on)]), "green");
			if (has(["HR Manager", "System Manager"])) {
				frm.add_custom_button(__("Send Back for Correction"), () => {
					frappe.prompt(
						[{ fieldname: "reason", fieldtype: "Small Text", label: __("What should the employee correct?"), reqd: 1 }],
						(v) =>
							frappe.call({ method: "vfq_hr.coi.send_back", args: { name: frm.doc.name, reason: v.reason }, freeze: true }).then((r) => {
								const m = r.message || {};
								frappe.show_alert({ message: m.note || m.status, indicator: m.status === "Sent" ? "green" : "orange" }, 10);
								frm.reload_doc();
							}),
						__("Send Back to Employee"),
						__("Send Back")
					);
				});
			}
		} else if (frm.doc.status === "Superseded") {
			frm.set_intro(__("Replaced by a newer declaration from the employee."), "grey");
		}

		if (frm.doc.declaration_pdf) {
			frm.add_custom_button(__("Download PDF"), () =>
				window.open(`/api/method/vfq_hr.coi.download_declaration?name=${encodeURIComponent(frm.doc.name)}`)
			);
		}
		if (frm.doc.potential_conflict) {
			frm.dashboard.set_headline_alert(
				__("Potential conflict: {0}", [(frm.doc.conflict_reasons || "").split("\n").join(", ")]),
				"red"
			);
		}
	},
});
