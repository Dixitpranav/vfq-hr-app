// Client Script: Fetch Existing Cost - Workforce Plan Position (Workforce Plan, Form)
frappe.ui.form.on("Workforce Plan Position", {
    fetch_existing_cost_btn(frm, cdt, cdn) {
        const row = locals[cdt][cdn];
        if (frm.doc.docstatus !== 0) {
            frappe.msgprint({title: "Not allowed", message: "This Workforce Plan is already submitted, so Existing Cost can no longer be changed.", indicator: "red"});
            return;
        }
        if (row.role_type !== "Existing Role" && row.role_type !== "Replacement Role") {
            frappe.msgprint(__("Fetch Existing Cost only applies to Existing Role and Replacement Role positions."));
            return;
        }
        const position = row.role_classification || row.position;
        if (!position || !row.sub_function) {
            frappe.msgprint(__("Choose the Position Title and Department on this row first."));
            return;
        }
        frappe.call({
            method: "fetch_existing_cost_for_role",
            args: { designation: position, sub_function: row.sub_function },
            callback: function (r) {
                if (!r.message) return;
                if (!r.message.found) {
                    frappe.show_alert({
                        message: "No onboarded hire or current employee with a salary was found for this role. Your current Existing Cost was kept - enter it manually if needed.",
                        indicator: "orange"
                    });
                    return;
                }
                frappe.model.set_value(cdt, cdn, "existing_cost_usd", r.message.existing_cost_usd);
                frappe.model.set_value(cdt, cdn, "existing_cost_source_summary", r.message.summary);
                frm.refresh_field("positions");
                frappe.show_alert({message: __("Existing Cost fetched."), indicator: "green"});
            }
        });
    }
});
