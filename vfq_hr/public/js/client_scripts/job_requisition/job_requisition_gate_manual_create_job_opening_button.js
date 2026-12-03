// Client Script: Job Requisition - Gate Manual Create Job Opening Button (Job Requisition, Form)
// Also keeps one Actions menu: Frappe HR's own "Actions" group moves into the workflow's Actions menu.
function jr_single_actions_menu(frm) {
    const group = frm.page.get_inner_group_button(__('Actions'));
    group.find('.dropdown-menu .dropdown-item').each(function () {
        const item = $(this);
        frm.page.add_action_item(item.text().trim(), () => item.trigger('click'));
    });
    group.addClass('hide');
}
frappe.ui.form.on('Job Requisition', {
    refresh: function(frm) {
        if (frm.is_new()) return;
        const name = frm.doc.name;
        const is_approved = frm.doc.workflow_state === 'Approved' && frm.doc.docstatus === 1;
        frappe.db.count('Job Opening', {filters: {job_requisition: name, docstatus: ['!=', 2]}}).then(function(count) {
            if (frm.doc.name !== name) return;
            if (!is_approved || count > 0) {
                frm.remove_custom_button(__('Create Job Opening'), __('Actions'));
            }
            jr_single_actions_menu(frm);
        });
    }
});
