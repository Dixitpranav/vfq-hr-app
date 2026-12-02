// VFQ HR: Employee form extras
// COI > Record Signed COI: for a signed COI that arrived outside the system (e.g. a reply sent to
// another address). Files the upload in Home/COI as Name_ID_COI_date and marks COI Received.
frappe.ui.form.on("Employee", {
	refresh(frm) {
		const roles = frappe.user_roles || [];
		const can =
			frappe.session.user === "Administrator" ||
			["System Manager", "HR Ops", "HR Ops - VFQ Email", "HR Manager"].some((r) => roles.includes(r));
		if (!can || frm.is_new() || frm.doc.status !== "Active") return;
		// Employees sent the online COI form (vfq_hr/coi.py) submit it on /coi; this is only for the old paper flow.
		if (frm.doc.custom_coi_declaration) return;
		if (!["Sent", "Sending Failed", "Not Sent", "", null, undefined].includes(frm.doc.custom_coi_status)) return;
		frm.add_custom_button(
			__("Record Signed COI"),
			() => {
				new frappe.ui.FileUploader({
					doctype: "Employee",
					docname: frm.doc.name,
					folder: "Home/COI",
					make_attachments_public: false,
					allow_multiple: false,
					restrictions: {
						allowed_file_types: [".pdf", ".doc", ".docx", ".jpg", ".jpeg", ".png", ".heic", ".tif", ".tiff"],
					},
					on_success: async (file) => {
						const ext = (file.file_name.split(".").pop() || "").toLowerCase();
						const trig = frm.doc.custom_coi_trigger_date || frappe.datetime.get_today();
						const new_name = `${frm.doc.employee_name || frm.doc.name}_${frm.doc.name}_COI_${trig}.${ext}`;
						try {
							await frappe.xcall("frappe.client.set_value", {
								doctype: "File",
								name: file.name,
								fieldname: "file_name",
								value: new_name,
							});
						} catch (e) {
							// keep the uploaded name
						}
						await frappe.xcall("frappe.client.set_value", {
							doctype: "Employee",
							name: frm.doc.name,
							fieldname: {
								custom_coi_status: "Received",
								custom_coi_received_on: frappe.datetime.now_datetime(),
								custom_coi_form: file.file_url,
								custom_coi_note: `Signed COI recorded manually by ${frappe.session.user_fullname} and filed as ${new_name}`,
							},
						});
						frappe.show_alert({ message: __("Signed COI recorded and filed in Home/COI."), indicator: "green" }, 6);
						frm.reload_doc();
					},
				});
			},
			__("COI")
		);
	},
});
