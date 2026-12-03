// Client Script: CXO Hiring Approval - Approval Timeline (CXO Hiring Approval, Form)
// Approval progress shown to everyone: green = approved, amber = waiting now, grey = not reached yet.
function cxo_render_timeline(frm) {
    const d = frm.doc;
    const steps = [
        { label: 'Created (HR)', state: 'Draft', by: d.owner, on: d.creation },
        { label: 'Head of OD', state: 'Pending Head of OD Approval', by: d.custom_hod_approved_by, on: d.custom_hod_approved_on },
        { label: 'CHRO', state: 'Pending CHRO Approval', by: d.custom_chro_approved_by, on: d.custom_chro_approved_on },
        { label: 'CAO', state: 'Pending CAO Approval', by: d.cao_approved_by, on: d.cao_approved_on },
        { label: 'CEO', state: 'Pending CEO Approval', by: d.ceo_approved_by, on: d.ceo_approved_on }
    ];
    const done_states = ['Approved', 'Approved to onboard'];
    vfq_render_timeline(frm, steps, done_states);
}
function cxo_overrun_alert(frm) {
    if (flt(frm.doc.custom_budget_overrun_usd) > 0) {
        frm.dashboard.set_headline_alert(__("The agreed salaries are {0} over the remaining Workforce Plan budget.", [format_currency(frm.doc.custom_budget_overrun_usd, "USD")]), "red");
    }
}
frappe.ui.form.on('CXO Hiring Approval', {
    refresh: function(frm) { cxo_render_timeline(frm); cxo_overrun_alert(frm); },
    workflow_state: cxo_render_timeline
});
