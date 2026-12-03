import frappe

app_name = "vfq_hr"
app_title = "VFQ HR"
app_publisher = "ERPion"
app_description = "VFQ HR: hiring, onboarding, performance and exit flow on Frappe HR"
app_email = "info@erpion.in"
app_license = "mit"

# Installed after ERPNext and Frappe HR; works on v15 and v16.
required_apps = ["erpnext", "hrms"]

# v16 serves the desk at /desk (v15 at /app).
_DESK = "/desk" if int(frappe.__version__.split(".")[0]) >= 16 else "/app"

add_to_apps_screen = [
	{
		"name": "vfq_hr",
		"logo": "/assets/vfq_hr/images/vfq_hr_logo.svg",
		"title": "VFQ HR",
		"route": _DESK + "/hr",
		"has_permission": "vfq_hr.install.has_app_permission",
	}
]

after_install = "vfq_hr.install.after_install"
after_migrate = "vfq_hr.install.after_migrate"

# Users without System Manager see only the VFQ HR app (apps screen, dock and landing page).
boot_session = ["vfq_hr.boot.boot_session", "vfq_hr.branding.boot_branding"]

# Sign-in page branding (title, tagline, note, logo, colour) from Company > Portal Branding.
update_website_context = ["vfq_hr.branding.update_website_context"]

# Desk-wide: send non-System-Managers from the apps desktop into their VFQ HR workspace,
# and the brand-coloured desktop (Company > Portal Branding).
app_include_js = ["vfq_hr_desk.bundle.js"]
app_include_css = ["vfq_hr_desk.bundle.css"]

# Branded sign-in page for every user (scoped to the login / reset-password pages).
# Bundles get a content hash at build time, so browsers always load the latest version.
web_include_css = ["vfq_hr_login.bundle.css"]

# Business logic: the site's Server Scripts, run from the app (no server_script_enabled needed).
doc_events = {
 "Annual Performance Review": {
  "before_insert": "vfq_hr.runner.run_doc_event",
  "before_validate": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Budget": {
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "CXO Hiring Approval": {
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "DocShare": {
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Employee": {
  "after_insert": "vfq_hr.runner.run_doc_event",
  "before_insert": "vfq_hr.runner.run_doc_event",
  "before_validate": "vfq_hr.runner.run_doc_event",
  "on_update": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Employee Exit": {
  "before_validate": "vfq_hr.runner.run_doc_event",
  "on_update": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "File": {
  "after_insert": "vfq_hr.runner.run_doc_event"
 },
 "Job Applicant": {
  "before_insert": "vfq_hr.runner.run_doc_event",
  "before_validate": "vfq_hr.runner.run_doc_event",
  "on_update": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Job Opening": {
  "before_insert": "vfq_hr.runner.run_doc_event",
  "before_validate": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Job Requisition": {
  "before_validate": "vfq_hr.runner.run_doc_event",
  "on_update": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Leave Application": {
  "before_validate": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Mid-Year Review": {
  "before_insert": "vfq_hr.runner.run_doc_event",
  "before_validate": "vfq_hr.runner.run_doc_event",
  "on_update": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Probation Extension": {
  "on_update": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Probation Review": {
  "before_insert": "vfq_hr.runner.run_doc_event",
  "before_validate": "vfq_hr.runner.run_doc_event",
  "on_submit": "vfq_hr.runner.run_doc_event",
  "on_update": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Task": {
  "on_update": "vfq_hr.runner.run_doc_event"
 },
 "User": {
  "validate": "vfq_hr.runner.run_doc_event"
 },
 "Workforce Plan": {
  "before_validate": "vfq_hr.runner.run_doc_event",
  "on_submit": "vfq_hr.runner.run_doc_event",
  "on_update": "vfq_hr.runner.run_doc_event",
  "on_update_after_submit": "vfq_hr.runner.run_doc_event",
  "validate": "vfq_hr.runner.run_doc_event"
 }
}

permission_query_conditions = {
 "Annual Performance Review": "vfq_hr.permissions.queries.pq_annual_performance_review",
 "Attendance": "vfq_hr.permissions.queries.pq_attendance",
 "Attendance Request": "vfq_hr.permissions.queries.pq_attendance_request",
 "Employee": "vfq_hr.permissions.queries.pq_employee",
 "Employee Advance": "vfq_hr.permissions.queries.pq_employee_advance",
 "Employee Exit": "vfq_hr.permissions.queries.pq_employee_exit",
 "Expense Claim": "vfq_hr.permissions.queries.pq_expense_claim",
 "Job Applicant": "vfq_hr.permissions.queries.pq_job_applicant",
 "Job Opening": "vfq_hr.permissions.queries.pq_job_opening",
 "Job Requisition": "vfq_hr.permissions.queries.pq_job_requisition",
 "Leave Allocation": "vfq_hr.permissions.queries.pq_leave_allocation",
 "Leave Application": "vfq_hr.permissions.queries.pq_leave_application",
 "Mid-Year Review": "vfq_hr.permissions.queries.pq_mid_year_review",
 "Probation Extension": "vfq_hr.permissions.queries.pq_probation_extension",
 "Probation Review": "vfq_hr.permissions.queries.pq_probation_review",
 "Salary Slip": "vfq_hr.permissions.queries.pq_salary_slip",
 "Workforce Plan": "vfq_hr.permissions.queries.pq_workforce_plan"
}

# Keep the short API names the forms already call (e.g. frappe.call("activate_employee")).
override_whitelisted_methods = {
 "frappe.desk.desktop.get_desktop_page": "vfq_hr.workspaces.get_desktop_page",
 "activate_employee": "vfq_hr.api.activate_employee",
 "send_coi_form": "vfq_hr.coi.send_coi_form",
 "bulk_create_performance_reviews": "vfq_hr.api.bulk_create_performance_reviews",
 "get_review_access": "vfq_hr.api.get_review_access",
 "get_my_resignation_defaults": "vfq_hr.api.get_my_resignation_defaults",
 "submit_portal_resignation": "vfq_hr.api.submit_portal_resignation",
 "sync_self_service_user_permissions": "vfq_hr.api.sync_self_service_user_permissions",
 "save_cxo_send_back_reason": "vfq_hr.api.save_cxo_send_back_reason",
 "get_cxo_function_shortlist": "vfq_hr.api.get_cxo_function_shortlist",
 "request_workforce_plan_send_back": "vfq_hr.api.request_workforce_plan_send_back",
 "assign_leave_policy_for_employee": "vfq_hr.api.assign_leave_policy_for_employee",
 "fetch_existing_cost_for_role": "vfq_hr.api.fetch_existing_cost_for_role"
}

# Jinja helpers (COI Declaration print format renders the paper-form layout).
jinja = {"methods": ["vfq_hr.coi.coi_form_html"]}

scheduler_events = {
 "hourly": [
  "vfq_hr.coi.process_expired_links"
 ],
 "daily": [
  "vfq_hr.scheduled.job_job_applicant_refresh_ageing_daily",
  "vfq_hr.scheduled.job_job_opening_close_expired_shared_openings"
 ],
 "monthly": [
  "vfq_hr.scheduled.job_post_workforce_plan_payroll_accrual_periodic"
 ]
}

# Form/List behaviour: the site's Client Scripts.
doctype_js = {
 "Job Requisition": [
  "public/js/client_scripts/job_requisition/disable_status_field_from_job_req.js",
  "public/js/client_scripts/job_requisition/budget_plan_to_job_req_auto_populate_fields.js",
  "public/js/client_scripts/job_requisition/job_requisition_gate_manual_create_job_opening_button.js"
 ],
 "Leave Application": [
  "public/js/client_scripts/leave_application/leave_type_to_leave_application_approval_layers_addition.js"
 ],
 "Employee": [
  "public/js/client_scripts/employee/auto_calculate_probation_date.js",
  "public/js/client_scripts/employee/employee_function_tree_filters.js",
  "public/js/client_scripts/employee/employee_activation_and_hr_ops_controls.js",
  "public/js/client_scripts/employee/vfq_hr_employee_extras.js",
  "public/js/client_scripts/employee/employee_vendor_change.js"
 ],
 "Annual Performance Review": [
  "public/js/client_scripts/annual_performance_review/annual_performance_review_calculation_on_scores.js",
  "public/js/client_scripts/annual_performance_review/annual_performance_review_field_ownership_view.js"
 ],
 "Workforce Plan": [
  "public/js/client_scripts/workforce_plan/fetch_existing_cost_workforce_plan_position.js",
  "public/js/client_scripts/workforce_plan/workforce_plan_function_tree_filters.js",
  "public/js/client_scripts/workforce_plan/wp_auto_calc_approved_roles.js",
  "public/js/client_scripts/workforce_plan/workforce_plan_auto_fetch_dept_function_subfunction.js",
  "public/js/client_scripts/workforce_plan/workforce_plan_read_only_for_approvers.js",
  "public/js/client_scripts/shared/approval_timeline.js",
  "public/js/client_scripts/workforce_plan/workforce_plan_approval_timeline.js",
  "public/js/client_scripts/workforce_plan/workforce_plan_cost_per_head.js"
 ],
 "CXO Hiring Approval": [
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_cao_ceo_field_visibility.js",
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_function_tree_filters.js",
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_derive_company_from_applicants.js",
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_render_approval_summary.js",
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_live_shortlisted_count.js",
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_cao_ceo_summary_only_view.js",
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_send_back_reason_popup.js",
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_head_of_od_and_chro_sections.js",
  "public/js/client_scripts/shared/approval_timeline.js",
  "public/js/client_scripts/cxo_hiring_approval/cxo_hiring_approval_approval_timeline.js"
 ],
 "Employee Exit": [
  "public/js/client_scripts/employee_exit/employee_exit_reason_list.js",
  "public/js/client_scripts/employee_exit/employee_exit_field_ownership_view.js",
  "public/js/client_scripts/employee_exit/vfq_hr_employee_exit_extras.js"
 ],
 "Department": [
  "public/js/client_scripts/department/department_function_tree_filters.js"
 ],
 "Job Applicant": [
  "public/js/client_scripts/job_applicant/job_applicant_function_tree_filters.js",
  "public/js/client_scripts/job_applicant/job_applicant_move_connections_to_tab.js",
  "public/js/client_scripts/job_applicant/job_applicant_allow_shared_openings.js",
  "public/js/client_scripts/job_applicant/job_applicant_workflow_checks.js"
 ],
 "Job Opening": [
  "public/js/client_scripts/job_opening/job_opening_function_tree_filters.js",
  "public/js/client_scripts/job_opening/job_opening_move_connections_to_tab.js",
  "public/js/client_scripts/job_opening/job_opening_fetch_function_from_job_requisition.js",
  "public/js/client_scripts/job_opening/job_opening_save_and_share_with_vendor.js",
  "public/js/client_scripts/job_opening/job_opening_add_vendor.js"
 ],
 "Probation Review": [
  "public/js/client_scripts/probation_review/probation_review_field_ownership_view.js",
  "public/js/client_scripts/probation_review/vfq_hr_probation_review_extras.js"
 ],
 "Mid-Year Review": [
  "public/js/client_scripts/mid_year_review/mid_year_review_field_ownership_view.js"
 ]
}
doctype_list_js = {
 "Mid-Year Review": [
  "public/js/client_scripts/mid_year_review/mid_year_review_bulk_create_list.js"
 ],
 "Annual Performance Review": [
  "public/js/client_scripts/annual_performance_review/annual_performance_review_bulk_create_list.js"
 ],
 "Employee": [
  "public/js/client_scripts/employee/employee_to_be_activated_indicator.js"
 ]
}

# Configuration shipped as fixtures (re-applied on every migrate, so upgrades cannot drift it).
# Files in vfq_hr/fixtures are numbered to control import order.
fixtures = [
 {
  "dt": "Role",
  "filters": [
   [
    "name",
    "in",
    [
     "CAO",
     "CEO / Final Approver",
     "CFO",
     "CHRO",
     "CSCO",
     "CTO",
     "Employee Self Service",
     "Functional Head",
     "HOD",
     "HR Ops",
     "HR Ops - VFQ Email",
     "Head of OD & Total Rewards",
     "IT Support",
     "Job Opening Vendor",
     "Line Manager",
     "Recruitment Specialist",
     "Reporting Manager",
     "Vendor Manager",
     "Workforce Plan Creator"
    ]
   ]
  ]
 },
 {
  "dt": "Custom Field",
  "filters": [
   [
    "name",
    "in",
    [
     "Annual Performance Review-custom_budget_plan",
     "Annual Performance Review-custom_currency_code_usd",
     "Annual Performance Review-custom_employee_comments",
     "Annual Performance Review-custom_employee_comments_section",
     "Annual Performance Review-custom_notify_employee_email",
     "Annual Performance Review-custom_notify_manager_email",
     "Annual Performance Review-workflow_state",
     "Attendance-custom_vendor",
     "Attendance-custom_vendor_details",
     "Budget-custom_budget_title",
     "CXO Exceptional Approval-custom_cost_line_name",
     "CXO Exceptional Approval-custom_position_title",
     "CXO Exceptional Approval-custom_project_name",
     "CXO Exceptional Approval-custom_sub_function",
     "CXO Hiring Approval Applicant-custom_agreed_salary_monthly",
     "CXO Hiring Approval Applicant-custom_employment_type",
     "CXO Hiring Approval Applicant-custom_position_title",
     "CXO Hiring Approval Applicant-custom_sub_function",
     "CXO Hiring Approval Applicant-custom_variable_pay_basis",
     "CXO Hiring Approval Applicant-custom_variable_pay_type",
     "CXO Hiring Approval Applicant-custom_variable_pay_value",
     "CXO Hiring Approval-custom_approval_summary_html",
     "CXO Hiring Approval-custom_approval_summary_section",
     "CXO Hiring Approval-custom_approval_timeline_html",
     "CXO Hiring Approval-custom_budget_overrun_usd",
     "CXO Hiring Approval-custom_chro_approved_by",
     "CXO Hiring Approval-custom_chro_approved_on",
     "CXO Hiring Approval-custom_chro_cb",
     "CXO Hiring Approval-custom_chro_remarks",
     "CXO Hiring Approval-custom_chro_section",
     "CXO Hiring Approval-custom_hod_approved_by",
     "CXO Hiring Approval-custom_hod_approved_on",
     "CXO Hiring Approval-custom_hod_cb",
     "CXO Hiring Approval-custom_hod_remarks",
     "CXO Hiring Approval-custom_hod_section",
     "CXO Hiring Approval-custom_send_back_reason",
     "CXO Hiring Approval-custom_total_agreed_salary_monthly",
     "CXO Hiring Approval-workflow_state",
     "CXO Standard Approval-custom_cost_line_name",
     "CXO Standard Approval-custom_position_title",
     "CXO Standard Approval-custom_project_name",
     "CXO Standard Approval-custom_sub_function",
     "Cost Center-custom_department",
     "Department-custom_column_break_d0xsa",
     "Department-custom_function",
     "Department-custom_sub_function",
     "Employee Advance-custom_edit_posting_date",
     "Employee Checkin-custom_vendor",
     "Employee Exit-custom_budget_plan",
     "Employee Exit-custom_documents_cb",
     "Employee Exit-custom_documents_section",
     "Employee Exit-custom_employee_signed_by",
     "Employee Exit-custom_employee_signed_on",
     "Employee Exit-custom_exit_reason",
     "Employee Exit-custom_hr_signed_by",
     "Employee Exit-custom_hr_signed_on",
     "Employee Exit-custom_manager_signed_by",
     "Employee Exit-custom_manager_signed_on",
     "Employee Exit-custom_notice_period_days",
     "Employee Exit-custom_notify_employee_email",
     "Employee Exit-custom_notify_manager_email",
     "Employee Exit-custom_position_released",
     "Employee Exit-custom_reports_to_name",
     "Employee Exit-custom_resignation_cb",
     "Employee Exit-custom_resignation_section",
     "Employee Exit-custom_signed_acceptance",
     "Employee Exit-custom_signed_acknowledgement",
     "Employee Exit-custom_signed_resignation",
     "Employee Exit-custom_signoff_cb1",
     "Employee Exit-custom_signoff_cb2",
     "Employee Exit-custom_signoff_section",
     "Employee Exit-custom_status_cb",
     "Employee Exit-custom_status_section",
     "Employee Exit-exit_processed",
     "Employee Exit-workflow_state",
     "Employee Grade-custom_role_classification",
     "Employee Onboarding-custom_project_name",
     "Employee-custom_activated_by",
     "Employee-custom_activated_on",
     "Employee-custom_activation_status",
     "Employee-custom_agreed_salary",
     "Employee-custom_budget_line",
     "Employee-custom_budget_plan",
     "Employee-custom_coi_column",
     "Employee-custom_coi_declaration",
     "Employee-custom_coi_form",
     "Employee-custom_coi_link_expires_on",
     "Employee-custom_coi_note",
     "Employee-custom_coi_received_on",
     "Employee-custom_coi_section",
     "Employee-custom_coi_sent_to",
     "Employee-custom_coi_status",
     "Employee-custom_coi_trigger_date",
     "Employee-custom_compa_ratio",
     "Employee-custom_confirmation_status",
     "Employee-custom_cost_center",
     "Employee-custom_currency_code_usd",
     "Employee-custom_custom_passport_number",
     "Employee-custom_cxo_approval",
     "Employee-custom_employee_exit",
     "Employee-custom_exit_section",
     "Employee-custom_function",
     "Employee-custom_hiring_links_col",
     "Employee-custom_hiring_links_section",
     "Employee-custom_hiring_type",
     "Employee-custom_job_opening",
     "Employee-custom_job_requisition",
     "Employee-custom_joining_date",
     "Employee-custom_joining_section",
     "Employee-custom_original_probation_end_date",
     "Employee-custom_passport_image",
     "Employee-custom_pay_section",
     "Employee-custom_personal_section",
     "Employee-custom_probation_end_date",
     "Employee-custom_probation_extension_count",
     "Employee-custom_probation_months",
     "Employee-custom_project",
     "Employee-custom_project_name",
     "Employee-custom_role_classification",
     "Employee-custom_sub_function",
     "Employee-custom_variable_pay_basis",
     "Employee-custom_variable_pay_type",
     "Employee-custom_variable_pay_value",
     "Employee-custom_vendor",
     "Employee-custom_vendor_details",
     "Employee-custom_vendor_effective_date",
     "Employee-custom_vendorside_manager",
     "Employee-custom_work_country",
     "Employment Type-custom_type_code",
     "Expense Claim-custom_edit_posting_date",
     "HR Settings-custom_allow_budget_overconsumption",
     "HR Settings-custom_coi_email_template",
     "HR Settings-custom_coi_folder",
     "HR Settings-custom_coi_form_template",
     "HR Settings-custom_official_email_domain_keyword",
     "HR Settings-custom_vfq_onboarding_section",
     "Job Applicant-custom_ageing_days",
     "Job Applicant-custom_agreed_salary",
     "Job Applicant-custom_background_verification_charges",
     "Job Applicant-custom_budget_consumed",
     "Job Applicant-custom_budget_line",
     "Job Applicant-custom_budget_org_section",
     "Job Applicant-custom_budget_plan",
     "Job Applicant-custom_column_break_trum2",
     "Job Applicant-custom_compa_ratio",
     "Job Applicant-custom_company",
     "Job Applicant-custom_connections_tab",
     "Job Applicant-custom_cost_center",
     "Job Applicant-custom_ctc_allowance",
     "Job Applicant-custom_ctc_allowance_monthly",
     "Job Applicant-custom_ctc_basic",
     "Job Applicant-custom_ctc_basic_monthly",
     "Job Applicant-custom_ctc_benefits",
     "Job Applicant-custom_ctc_benefits_monthly",
     "Job Applicant-custom_ctc_cb1",
     "Job Applicant-custom_ctc_cb2",
     "Job Applicant-custom_ctc_components",
     "Job Applicant-custom_ctc_gross",
     "Job Applicant-custom_ctc_gross_monthly",
     "Job Applicant-custom_ctc_total",
     "Job Applicant-custom_ctc_total_monthly",
     "Job Applicant-custom_ctc_totals_section",
     "Job Applicant-custom_currency_code_usd",
     "Job Applicant-custom_current_company",
     "Job Applicant-custom_current_notice_period",
     "Job Applicant-custom_cv_received_date",
     "Job Applicant-custom_cxo_approval_status",
     "Job Applicant-custom_date_of_birth",
     "Job Applicant-custom_department",
     "Job Applicant-custom_employee",
     "Job Applicant-custom_employee_created",
     "Job Applicant-custom_employment_details",
     "Job Applicant-custom_employment_type",
     "Job Applicant-custom_exceptional_salary_case",
     "Job Applicant-custom_expected_ctc_section",
     "Job Applicant-custom_expected_salary",
     "Job Applicant-custom_function",
     "Job Applicant-custom_gender",
     "Job Applicant-custom_hiring_manager",
     "Job Applicant-custom_hiring_type",
     "Job Applicant-custom_internal_tracking_section",
     "Job Applicant-custom_interview_date",
     "Job Applicant-custom_interview_schedule_confirmed_date",
     "Job Applicant-custom_job_country",
     "Job Applicant-custom_job_requisition",
     "Job Applicant-custom_joining_bonus",
     "Job Applicant-custom_joining_date",
     "Job Applicant-custom_joining_month",
     "Job Applicant-custom_last_name",
     "Job Applicant-custom_marital_status",
     "Job Applicant-custom_middle_name",
     "Job Applicant-custom_notice_period_buyout",
     "Job Applicant-custom_onboarded",
     "Job Applicant-custom_onboarded_date",
     "Job Applicant-custom_opening_role_cb",
     "Job Applicant-custom_opening_role_section",
     "Job Applicant-custom_passport_number",
     "Job Applicant-custom_position",
     "Job Applicant-custom_project",
     "Job Applicant-custom_recruitment_agency_charges",
     "Job Applicant-custom_recruitment_expense_cb",
     "Job Applicant-custom_recruitment_expense_section",
     "Job Applicant-custom_recruitment_fee",
     "Job Applicant-custom_recruitment_logs_cb",
     "Job Applicant-custom_recruitment_logs_section",
     "Job Applicant-custom_recruitment_status",
     "Job Applicant-custom_recruitment_timeline_cb",
     "Job Applicant-custom_recruitment_timeline_section",
     "Job Applicant-custom_reports_to",
     "Job Applicant-custom_reports_to_name",
     "Job Applicant-custom_reserved_budget",
     "Job Applicant-custom_resume_cb",
     "Job Applicant-custom_role_classification",
     "Job Applicant-custom_role_code",
     "Job Applicant-custom_role_sharing_date",
     "Job Applicant-custom_shortlisting_confirmation_date",
     "Job Applicant-custom_sub_function",
     "Job Applicant-custom_total_recruitment_expense",
     "Job Applicant-custom_variable_pay_basis",
     "Job Applicant-custom_variable_pay_type",
     "Job Applicant-custom_variable_pay_value",
     "Job Applicant-custom_vendor",
     "Job Applicant-custom_vf_feedback",
     "Job Opening-amended_from",
     "Job Opening-custom_budget_line",
     "Job Opening-custom_budget_plan",
     "Job Opening-custom_closing_sla_days",
     "Job Opening-custom_column_break_qimtn",
     "Job Opening-custom_column_break_wl0p8",
     "Job Opening-custom_confidential_hiring",
     "Job Opening-custom_connections_tab",
     "Job Opening-custom_cost_center",
     "Job Opening-custom_country",
     "Job Opening-custom_edit_posting_date",
     "Job Opening-custom_experience_required",
     "Job Opening-custom_function",
     "Job Opening-custom_mid_range",
     "Job Opening-custom_onboarded_employees",
     "Job Opening-custom_project",
     "Job Opening-custom_pushed_to_vendor",
     "Job Opening-custom_reports_to",
     "Job Opening-custom_role_classification",
     "Job Opening-custom_role_code",
     "Job Opening-custom_sla_breached",
     "Job Opening-custom_sub_function",
     "Job Opening-custom_variable_pay_basis",
     "Job Opening-custom_variable_pay_type",
     "Job Opening-custom_variable_pay_value",
     "Job Opening-custom_vendor",
     "Job Opening-custom_vendor_ageing_days",
     "Job Opening-custom_vendor_assigned_since",
     "Job Opening-custom_vendor_history",
     "Job Opening-custom_vendor_history_section",
     "Job Opening-custom_vendor_push_date",
     "Job Opening-custom_vendor_sla_days",
     "Job Requisition Role-custom_employment_type",
     "Job Requisition Role-custom_mid_salary_range",
     "Job Requisition Role-custom_variable_pay_basis",
     "Job Requisition Role-custom_variable_pay_type",
     "Job Requisition Role-custom_variable_pay_value",
     "Job Requisition Role-role_code",
     "Job Requisition-amended_from",
     "Job Requisition-custom_annual_budget_impact",
     "Job Requisition-custom_annual_budget_impact_qar",
     "Job Requisition-custom_approved_budget",
     "Job Requisition-custom_approved_headcount",
     "Job Requisition-custom_budget_consumed",
     "Job Requisition-custom_budget_details",
     "Job Requisition-custom_budget_line",
     "Job Requisition-custom_budget_plan",
     "Job Requisition-custom_budget_variance_usd",
     "Job Requisition-custom_budgeted",
     "Job Requisition-custom_column_break_fpdba",
     "Job Requisition-custom_column_break_nslqd",
     "Job Requisition-custom_commitment_released",
     "Job Requisition-custom_confidential_hiring",
     "Job Requisition-custom_consumed_budget",
     "Job Requisition-custom_consumed_headcount",
     "Job Requisition-custom_cost_center",
     "Job Requisition-custom_cost_conversion_usd",
     "Job Requisition-custom_currency_code_qar",
     "Job Requisition-custom_currency_code_usd",
     "Job Requisition-custom_current_cost_type",
     "Job Requisition-custom_edit_posting_date",
     "Job Requisition-custom_existing_cost_amount",
     "Job Requisition-custom_headcount_variance",
     "Job Requisition-custom_job_opening",
     "Job Requisition-custom_monthly_budget_per_headcount",
     "Job Requisition-custom_onboarded_employees",
     "Job Requisition-custom_remaining_budget",
     "Job Requisition-custom_remaining_headcount",
     "Job Requisition-custom_requisition_title",
     "Job Requisition-custom_roles",
     "Job Requisition-custom_roles_section",
     "Job Requisition-custom_roles_section_end",
     "Job Requisition-custom_section_break_vhpzt",
     "Job Requisition-custom_tab_4",
     "Job Requisition-workflow_state",
     "Journal Entry-custom_vfq_plan_accrual",
     "Leave Application-custom_approval_flow",
     "Leave Application-custom_budget_plan",
     "Leave Application-custom_edit_posting_date",
     "Leave Application-custom_notify_employee_email",
     "Leave Application-custom_notify_manager_email",
     "Leave Application-custom_requires_second_approval",
     "Leave Application-custom_vendor",
     "Leave Application-workflow_state",
     "Leave Encashment-custom_edit_posting_date",
     "Leave Type-custom_applicable_gender",
     "Leave Type-custom_approval_flow",
     "Leave Type-custom_region",
     "Leave Type-custom_requires_second_approval",
     "Leave Type-custom_statutory",
     "Mid-Year Review-custom_budget_plan",
     "Mid-Year Review-custom_notify_employee_email",
     "Mid-Year Review-custom_notify_manager_email",
     "Mid-Year Review-workflow_state",
     "Probation Extension-custom_notify_employee_email",
     "Probation Extension-custom_notify_manager_email",
     "Probation Review-custom_budget_plan",
     "Probation Review-custom_extension_months",
     "Probation Review-custom_extension_number",
     "Probation Review-custom_extension_reason",
     "Probation Review-custom_notify_employee_email",
     "Probation Review-custom_notify_manager_email",
     "Probation Review-custom_previous_review",
     "Probation Review-custom_probation_extension",
     "Probation Review-custom_reports_to_name",
     "Probation Review-custom_reviewer_name",
     "Probation Review-custom_revised_end_date",
     "Probation Review-workflow_state",
     "Recruitment Budget Plan-custom_project_name",
     "Supplier-custom_holiday_list",
     "Supplier-custom_notice_period_days",
     "Supplier-custom_probation_period_months",
     "Supplier-custom_sla_days",
     "Supplier-custom_vendor_abbr",
     "Task-custom_employee_exit",
     "User-custom_auto_reporting_manager",
     "Workforce Plan Position-custom_employment_type",
     "Workforce Plan-custom_approval_summary_html",
     "Workforce Plan-custom_approval_summary_section",
     "Workforce Plan-custom_approval_timeline_html",
     "Workforce Plan-custom_approval_timeline_section",
     "Workforce Plan-custom_best_known_budget_line",
     "Workforce Plan-custom_budget_line_not_confirmed",
     "Workforce Plan-custom_cao_approved_by",
     "Workforce Plan-custom_cao_approved_on",
     "Workforce Plan-custom_ceo_approved_by",
     "Workforce Plan-custom_ceo_approved_on",
     "Workforce Plan-custom_company",
     "Workforce Plan-custom_confidential_hiring",
     "Workforce Plan-custom_connections_tab",
     "Workforce Plan-custom_currency_code_usd",
     "Workforce Plan-custom_fh_approved_by",
     "Workforce Plan-custom_fh_approved_on",
     "Workforce Plan-custom_hod_approved_by",
     "Workforce Plan-custom_hod_approved_on",
     "Workforce Plan-custom_monthly_budget_per_headcount",
     "Workforce Plan-custom_next_approvers",
     "Workforce Plan-custom_od_approved_by",
     "Workforce Plan-custom_od_approved_on",
     "Workforce Plan-custom_onboarded_employees",
     "Workforce Plan-custom_send_back_reason",
     "Workforce Plan-custom_send_back_requested",
     "Workforce Plan-custom_send_back_requested_by",
     "Workforce Plan-custom_send_back_requested_on"
    ]
   ]
  ]
 },
 {
  "dt": "Property Setter",
  "filters": [
   [
    "name",
    "in",
    [
     "Annual Performance Review-increment_-permlevel",
     "Annual Performance Review-promotion_recommendation-permlevel",
     "Annual Performance Review-proposed_designation-permlevel",
     "Annual Performance Review-recommended_salary-label",
     "Annual Performance Review-recommended_salary-options",
     "Annual Performance Review-recommended_salary-permlevel",
     "Annual Performance Review-reporting_manager-ignore_user_permissions",
     "Annual Review KRA Child-manager_comments-reqd",
     "Appraisal Cycle-branch-hidden",
     "Appraisee-branch-hidden",
     "Attendance-main-field_order",
     "Budget-main-show_title_field_in_link",
     "Budget-main-title_field",
     "Bulk Salary Structure Assignment-branch-hidden",
     "CXO Exceptional Approval-approved_role_count-reqd",
     "CXO Exceptional Approval-cost_line-options",
     "CXO Exceptional Approval-cost_line-reqd",
     "CXO Exceptional Approval-currency-reqd",
     "CXO Exceptional Approval-custom_position_title-label",
     "CXO Exceptional Approval-function-reqd",
     "CXO Exceptional Approval-hr_comments-reqd",
     "CXO Exceptional Approval-monthly_cost_impact-reqd",
     "CXO Exceptional Approval-position-hidden",
     "CXO Exceptional Approval-position-in_list_view",
     "CXO Exceptional Approval-position-label",
     "CXO Exceptional Approval-position-reqd",
     "CXO Exceptional Approval-project-reqd",
     "CXO Exceptional Approval-recommended_salary_range-reqd",
     "CXO Exceptional Approval-role-in_list_view",
     "CXO Exceptional Approval-role-reqd",
     "CXO Exceptional Approval-shortlisted_count-reqd",
     "CXO Exceptional Approval-type-reqd",
     "CXO Exceptional Approval-vendor-reqd",
     "CXO Hiring Approval Applicant-agreed_salary_qar-hidden",
     "CXO Hiring Approval Applicant-agreed_salary_qar-in_list_view",
     "CXO Hiring Approval Applicant-agreed_salary_qar-reqd",
     "CXO Hiring Approval Applicant-agreed_salary_usd-hidden",
     "CXO Hiring Approval Applicant-agreed_salary_usd-in_list_view",
     "CXO Hiring Approval Applicant-agreed_salary_usd-reqd",
     "CXO Hiring Approval Applicant-applicant_name-reqd",
     "CXO Hiring Approval Applicant-currency_code_qar-reqd",
     "CXO Hiring Approval Applicant-currency_code_usd-reqd",
     "CXO Hiring Approval Applicant-department-reqd",
     "CXO Hiring Approval Applicant-designation-hidden",
     "CXO Hiring Approval Applicant-designation-reqd",
     "CXO Hiring Approval Applicant-function-reqd",
     "CXO Hiring Approval Applicant-job_requisition-reqd",
     "CXO Hiring Approval Applicant-position-reqd",
     "CXO Hiring Approval Applicant-project-reqd",
     "CXO Hiring Approval Applicant-vendor-reqd",
     "CXO Hiring Approval Function-shortlisted_count-reqd",
     "CXO Hiring Approval-exchange_rate_date-hidden",
     "CXO Hiring Approval-exchange_rate_used-hidden",
     "CXO Hiring Approval-total_agreed_salary_qar-hidden",
     "CXO Hiring Approval-total_agreed_salary_usd-hidden",
     "CXO Hiring Approval-workforce_plan_summary-hidden",
     "CXO Standard Approval-approved_role_count-reqd",
     "CXO Standard Approval-approx_monthly_cost_impact-reqd",
     "CXO Standard Approval-cost_line-options",
     "CXO Standard Approval-cost_line-reqd",
     "CXO Standard Approval-currency-reqd",
     "CXO Standard Approval-custom_position_title-label",
     "CXO Standard Approval-function-reqd",
     "CXO Standard Approval-hiring_type-reqd",
     "CXO Standard Approval-hr_comments-reqd",
     "CXO Standard Approval-position-hidden",
     "CXO Standard Approval-position-in_list_view",
     "CXO Standard Approval-position-label",
     "CXO Standard Approval-position-reqd",
     "CXO Standard Approval-project-reqd",
     "CXO Standard Approval-recommendation_from_project_team-reqd",
     "CXO Standard Approval-recommended_salary_range-reqd",
     "CXO Standard Approval-role-in_list_view",
     "CXO Standard Approval-role-reqd",
     "CXO Standard Approval-shortlisted_count-reqd",
     "CXO Standard Approval-vendor-reqd",
     "Cost Center-main-show_title_field_in_link",
     "Cost Center-main-title_field",
     "Department-is_group-hidden",
     "Department-leave_block_list-hidden",
     "Department-main-field_order",
     "Department-main-show_title_field_in_link",
     "Department-main-title_field",
     "Designation-appraisal_template-hidden",
     "Designation-main-field_order",
     "Employee Advance-posting_date-read_only_depends_on",
     "Employee Attendance Tool-branch-hidden",
     "Employee Checkin-main-field_order",
     "Employee Exit-custom_exit_reason-description",
     "Employee Exit-custom_exit_reason-label",
     "Employee Exit-custom_signed_acceptance-label",
     "Employee Exit-custom_signed_resignation-label",
     "Employee Exit-designation-fetch_from",
     "Employee Exit-designation-label",
     "Employee Exit-exit_interview_done-permlevel",
     "Employee Exit-exit_interview_notes-permlevel",
     "Employee Exit-exit_processed-permlevel",
     "Employee Exit-exit_reason-label",
     "Employee Exit-final_settlement_done-permlevel",
     "Employee Exit-hr_approver-ignore_user_permissions",
     "Employee Exit-hr_approver-permlevel",
     "Employee Exit-hr_approver_email-permlevel",
     "Employee Exit-last_working_day-description",
     "Employee Exit-last_working_day-mandatory_depends_on",
     "Employee Exit-last_working_day-read_only_depends_on",
     "Employee Exit-last_working_day-reqd",
     "Employee Exit-main-field_order",
     "Employee Exit-notice_date-default",
     "Employee Exit-notice_date-label",
     "Employee Exit-rehire_eligible-permlevel",
     "Employee Exit-reports_to-ignore_user_permissions",
     "Employee Exit-section_break_exit1-label",
     "Employee Grade-main-field_order",
     "Employee Internal Work History-branch-hidden",
     "Employee-approvers_section-collapsible",
     "Employee-attendance_and_leave_details-label",
     "Employee-attendance_device_id-hidden",
     "Employee-bank_ac_no-permlevel",
     "Employee-bank_details_section-collapsible",
     "Employee-bank_name-permlevel",
     "Employee-bio-hidden",
     "Employee-branch-hidden",
     "Employee-branch-in_list_view",
     "Employee-company_email-hidden",
     "Employee-company_email-label",
     "Employee-contact_details-label",
     "Employee-contract_end_date-hidden",
     "Employee-ctc-permlevel",
     "Employee-current_accommodation_type-hidden",
     "Employee-current_address-hidden",
     "Employee-custom_role_classification-label",
     "Employee-date_of_issue-hidden",
     "Employee-date_of_issue-permlevel",
     "Employee-date_of_retirement-hidden",
     "Employee-department-hidden",
     "Employee-department-ignore_user_permissions",
     "Employee-designation-hidden",
     "Employee-education-hidden",
     "Employee-emergency_contact_details-collapsible",
     "Employee-emergency_phone_number-hidden",
     "Employee-employment_details-hidden",
     "Employee-encashment_date-hidden",
     "Employee-exit-hidden",
     "Employee-external_work_history-hidden",
     "Employee-family_background-hidden",
     "Employee-feedback-hidden",
     "Employee-feedback_section-collapsible",
     "Employee-grade-hidden",
     "Employee-health_details-hidden",
     "Employee-health_insurance_no-hidden",
     "Employee-health_insurance_provider-hidden",
     "Employee-iban-hidden",
     "Employee-iban-permlevel",
     "Employee-internal_work_history-hidden",
     "Employee-main-field_order",
     "Employee-main-links_order",
     "Employee-new_workplace-hidden",
     "Employee-notice_number_of_days-fetch_from",
     "Employee-notice_number_of_days-fetch_if_empty",
     "Employee-passport_details_section-collapsible",
     "Employee-passport_number-hidden",
     "Employee-passport_number-permlevel",
     "Employee-permanent_accommodation_type-hidden",
     "Employee-permanent_address-hidden",
     "Employee-person_to_be_contacted-hidden",
     "Employee-personal_details-hidden",
     "Employee-place_of_issue-hidden",
     "Employee-place_of_issue-permlevel",
     "Employee-prefered_contact_email-hidden",
     "Employee-prefered_email-hidden",
     "Employee-profile_tab-hidden",
     "Employee-relation-hidden",
     "Employee-salary_currency-permlevel",
     "Employee-salary_information-hidden",
     "Employee-salary_mode-permlevel",
     "Employee-unsubscribed-hidden",
     "Employee-valid_upto-hidden",
     "Employee-valid_upto-permlevel",
     "Expense Claim-posting_date-read_only_depends_on",
     "Job Applicant-applicant_name-label",
     "Job Applicant-applicant_rating-hidden",
     "Job Applicant-column_break_13-hidden",
     "Job Applicant-cover_letter-hidden",
     "Job Applicant-currency-default",
     "Job Applicant-currency-reqd",
     "Job Applicant-custom_role_classification-label",
     "Job Applicant-custom_role_code-label",
     "Job Applicant-designation-hidden",
     "Job Applicant-designation-reqd",
     "Job Applicant-details_section-label",
     "Job Applicant-employee_referral-hidden",
     "Job Applicant-job_title-reqd",
     "Job Applicant-lower_range-hidden",
     "Job Applicant-main-field_order",
     "Job Applicant-notes-hidden",
     "Job Applicant-phone_number-reqd",
     "Job Applicant-resume_attachment-reqd",
     "Job Applicant-resume_link-hidden",
     "Job Applicant-section_break_16-label",
     "Job Applicant-section_break_6-hidden",
     "Job Applicant-section_break_6-label",
     "Job Applicant-source_and_rating_section-label",
     "Job Applicant-source_name-ignore_user_permissions",
     "Job Applicant-status-hidden",
     "Job Applicant-status-reqd",
     "Job Applicant-upper_range-hidden",
     "Job Offer-branch-hidden",
     "Job Opening Template-location-hidden",
     "Job Opening-closed_on-allow_on_submit",
     "Job Opening-closes_on-allow_on_submit",
     "Job Opening-closes_on-fetch_from",
     "Job Opening-closes_on-reqd",
     "Job Opening-column_break_20-hidden",
     "Job Opening-custom_column_break_wl0p8-hidden",
     "Job Opening-custom_pushed_to_vendor-depends_on",
     "Job Opening-custom_role_classification-label",
     "Job Opening-custom_role_classification-reqd",
     "Job Opening-custom_role_code-label",
     "Job Opening-custom_vendor-allow_on_submit",
     "Job Opening-custom_vendor-depends_on",
     "Job Opening-custom_vendor_ageing_days-depends_on",
     "Job Opening-custom_vendor_push_date-depends_on",
     "Job Opening-custom_vendor_sla_days-depends_on",
     "Job Opening-department-hidden",
     "Job Opening-department-ignore_user_permissions",
     "Job Opening-designation-hidden",
     "Job Opening-designation-reqd",
     "Job Opening-employment_type-hidden",
     "Job Opening-job_application_route-hidden",
     "Job Opening-job_opening_template-hidden",
     "Job Opening-job_title-description",
     "Job Opening-job_title-read_only",
     "Job Opening-location-hidden",
     "Job Opening-lower_range-label",
     "Job Opening-lower_range-permlevel",
     "Job Opening-lower_range-precision",
     "Job Opening-lower_range-read_only",
     "Job Opening-main-field_order",
     "Job Opening-main-is_submittable",
     "Job Opening-planned_vacancies-read_only",
     "Job Opening-posted_on-read_only_depends_on",
     "Job Opening-publish-hidden",
     "Job Opening-publish_salary_range-hidden",
     "Job Opening-route-hidden",
     "Job Opening-salary_per-hidden",
     "Job Opening-section_break_6-hidden",
     "Job Opening-status-allow_on_submit",
     "Job Opening-status-hidden",
     "Job Opening-status-options",
     "Job Opening-upper_range-label",
     "Job Opening-upper_range-permlevel",
     "Job Opening-upper_range-precision",
     "Job Opening-upper_range-read_only",
     "Job Opening-vacancies-fetch_from",
     "Job Opening-vacancies-label",
     "Job Opening-vacancies-read_only",
     "Job Requisition Role-business_critical_info-read_only",
     "Job Requisition Role-business_critical_info-read_only_depends_on",
     "Job Requisition Role-cost_impact_begins-reqd",
     "Job Requisition Role-custom_function-reqd",
     "Job Requisition Role-custom_sub_function-hidden",
     "Job Requisition Role-custom_sub_function-reqd",
     "Job Requisition Role-designation-hidden",
     "Job Requisition Role-designation-reqd",
     "Job Requisition Role-experience_required-read_only",
     "Job Requisition Role-experience_required-read_only_depends_on",
     "Job Requisition Role-experience_required-reqd",
     "Job Requisition Role-expertise_skillset-read_only",
     "Job Requisition Role-expertise_skillset-read_only_depends_on",
     "Job Requisition Role-hiring_remarks-reqd",
     "Job Requisition Role-no_of_positions-read_only_depends_on",
     "Job Requisition Role-role_classification-label",
     "Job Requisition Role-role_code-label",
     "Job Requisition Role-role_description-read_only",
     "Job Requisition Role-role_description-read_only_depends_on",
     "Job Requisition Role-role_title-label",
     "Job Requisition Role-scope-read_only",
     "Job Requisition Role-scope-read_only_depends_on",
     "Job Requisition Role-vendor-reqd",
     "Job Requisition-company-read_only",
     "Job Requisition-completed_on-allow_on_submit",
     "Job Requisition-department-hidden",
     "Job Requisition-department-ignore_user_permissions",
     "Job Requisition-description-hidden",
     "Job Requisition-description-reqd",
     "Job Requisition-designation-hidden",
     "Job Requisition-designation-reqd",
     "Job Requisition-expected_by-reqd",
     "Job Requisition-expected_compensation-hidden",
     "Job Requisition-expected_compensation-read_only",
     "Job Requisition-expected_compensation-reqd",
     "Job Requisition-main-field_order",
     "Job Requisition-main-is_submittable",
     "Job Requisition-main-show_title_field_in_link",
     "Job Requisition-main-title_field",
     "Job Requisition-no_of_positions-insert_after",
     "Job Requisition-no_of_positions-label",
     "Job Requisition-no_of_positions-read_only",
     "Job Requisition-no_of_positions-reqd",
     "Job Requisition-posting_date-read_only_depends_on",
     "Job Requisition-reason_for_requesting-hidden",
     "Job Requisition-requested_by-ignore_user_permissions",
     "Job Requisition-requested_by-label",
     "Job Requisition-requested_by_dept-ignore_user_permissions",
     "Job Requisition-status-allow_on_submit",
     "Job Requisition-time_to_fill-allow_on_submit",
     "Job Requisition-time_to_fill-hidden",
     "Leave Application-color-hidden",
     "Leave Application-letter_head-hidden",
     "Leave Application-main-field_order",
     "Leave Application-main-states_order",
     "Leave Application-posting_date-read_only_depends_on",
     "Leave Control Panel-branch-hidden",
     "Leave Encashment-posting_date-read_only_depends_on",
     "Leave Type-main-field_order",
     "Mid Year Review Goal-manager_comments-reqd",
     "Mid-Year Review-action_plan-reqd",
     "Mid-Year Review-areas_of_improvement-reqd",
     "Mid-Year Review-employee_feedback-reqd",
     "Mid-Year Review-manager_feedback-reqd",
     "Mid-Year Review-reporting_manager-ignore_user_permissions",
     "Mid-Year Review-review_year-options",
     "Mid-Year Review-strengths-reqd",
     "Mid-Year Review-training_recommendations-reqd",
     "Payroll Entry-branch-hidden",
     "Payroll Entry-branch-in_list_view",
     "Probation Extension-hr_remarks-permlevel",
     "Probation Extension-manager-ignore_user_permissions",
     "Probation Review-goals-reqd",
     "Probation Review-hr_feedback-mandatory_depends_on",
     "Probation Review-manager_feedback-mandatory_depends_on",
     "Probation Review-reports_to-ignore_user_permissions",
     "Probation Review-reviewer-ignore_user_permissions",
     "SMS Center-branch-hidden",
     "Salary Slip-branch-hidden",
     "Salary Slip-branch-in_standard_filter",
     "Shift Assignment Tool-branch-hidden",
     "Supplier-main-field_order",
     "Workforce Plan Position-custom_sub_function-hidden",
     "Workforce Plan Position-custom_sub_function-reqd",
     "Workforce Plan Position-fetch_existing_cost_btn-depends_on",
     "Workforce Plan Position-function-reqd",
     "Workforce Plan Position-position-hidden",
     "Workforce Plan Position-position-reqd",
     "Workforce Plan Position-role_classification-label",
     "Workforce Plan Position-role_code-label",
     "Workforce Plan-approved_budget-description",
     "Workforce Plan-approved_budget-options",
     "Workforce Plan-approved_headcount-description",
     "Workforce Plan-approved_headcount-label",
     "Workforce Plan-committed_budget-options",
     "Workforce Plan-consumed_budget-options",
     "Workforce Plan-custom_function-reqd",
     "Workforce Plan-custom_last_posted_consumed_budget-options",
     "Workforce Plan-custom_sub_function-hidden",
     "Workforce Plan-custom_sub_function-reqd",
     "Workforce Plan-remaining_budget-options",
     "Workforce Plan-total_budget_impact-options"
    ]
   ]
  ]
 },
 {
  "dt": "Custom DocPerm",
  "filters": [
   [
    "parent",
    "in",
    [
     "Account",
     "Activity Type",
     "Address",
     "Annual Performance Review",
     "Appointment",
     "Attendance",
     "Attendance Request",
     "Branch",
     "Budget",
     "CXO Hiring Approval",
     "Company",
     "Compensatory Leave Request",
     "Contact",
     "Cost Center",
     "Country",
     "Currency",
     "Department",
     "Designation",
     "Employee",
     "Employee Advance",
     "Employee Checkin",
     "Employee Exit",
     "Employee Grade",
     "Employee Grievance",
     "Employee Referral",
     "Employment Type",
     "Expense Claim",
     "File",
     "Function",
     "Gender",
     "Grievance Type",
     "Holiday List",
     "Interview Feedback",
     "Job Applicant",
     "Job Applicant Source",
     "Job Opening",
     "Job Requisition",
     "KRA",
     "KRA Category",
     "Leave Allocation",
     "Leave Application",
     "Leave Type",
     "Letter Head",
     "Location",
     "Mid-Year Review",
     "Page",
     "Probation Extension",
     "Probation Review",
     "Project",
     "Role",
     "Salary Slip",
     "Salutation",
     "Shift Request",
     "Supplier",
     "Task",
     "Timesheet",
     "User",
     "Workflow Action",
     "Workflow State",
     "Workforce Plan",
     "Workspace"
    ]
   ]
  ]
 },
 {
  "dt": "Role Profile",
  "filters": [
   [
    "name",
    "in",
    [
     "HR",
     "Vendor Manager"
    ]
   ]
  ]
 },
 {
  "dt": "Workflow State",
  "filters": [
   [
    "name",
    "in",
    [
     "Approved",
     "Approved to onboard",
     "Backed-Off",
     "Cancelled",
     "Completed",
     "Draft",
     "Employee Acknowledgement",
     "Employee Discussion",
     "Exit Closed",
     "Final Decision",
     "Finalized",
     "HR Review",
     "Interview Scheduled",
     "Manager Review",
     "Onboarded",
     "Open",
     "Pending CAO Approval",
     "Pending CEO Approval",
     "Pending CHRO Approval",
     "Pending Functional Head Approval",
     "Pending HOD Approval",
     "Pending HR Approval",
     "Pending HR Manager Approval",
     "Pending Head of OD Approval",
     "Pending Head of OD and Total Rewards Approval",
     "Pending Manager Approval",
     "Rejected",
     "Shortlisted"
    ]
   ]
  ]
 },
 {
  "dt": "Workflow Action Master",
  "filters": [
   [
    "name",
    "in",
    [
     "Acknowledge",
     "Approve",
     "Approve & Forward to HR",
     "Back Off",
     "CXO Approved - Ready to Onboard",
     "Cancel",
     "Close Exit",
     "Discuss with Employee",
     "Finalize",
     "Onboard",
     "Reject",
     "Revise and Resend",
     "Schedule Interview",
     "Send Back",
     "Send Back for Review",
     "Send for Approval",
     "Send for Manager Review",
     "Send for Review",
     "Send to HR",
     "Send to Manager",
     "Shortlist",
     "Submit",
     "Submit Resignation",
     "Submit Review",
     "Submit for Approval",
     "Submit to HOD"
    ]
   ]
  ]
 },
 {
  "dt": "Workflow",
  "filters": [
   [
    "name",
    "in",
    [
     "Annual Performance Review Workflow",
     "CXO Hiring Approval Workflow",
     "Employee Exit Approval",
     "Job Applicant Open to Onboarding Automation",
     "Job Requisition Approval",
     "Leave Application - Single Approval",
     "Leave Application - Single/Multi Layer Approval",
     "Mid Year Review Workflow",
     "Probation Extension Approval",
     "Probation Review Workflow",
     "Workforce Plan Approval"
    ]
   ]
  ]
 },
 {
  "dt": "Notification",
  "filters": [
   [
    "name",
    "in",
    [
     "Annual Performance Review - Awaiting Employee Discussion",
     "Annual Performance Review - Awaiting HR Review",
     "Annual Performance Review - Awaiting Manager Review",
     "Annual Performance Review - Finalized",
     "Bell - CXO Hiring Approval - Approved",
     "Bell - CXO Hiring Approval - Awaiting CAO Approval",
     "Bell - CXO Hiring Approval - Awaiting CEO Approval",
     "Bell - CXO Hiring Approval - Awaiting CHRO Approval",
     "Bell - CXO Hiring Approval - Awaiting Head of OD Approval",
     "Bell - CXO Hiring Approval - Rejected",
     "Bell - CXO Hiring Approval - Returned for Changes",
     "Bell - Job Applicant - Approved to Onboard",
     "Bell - Job Applicant - Backed Off",
     "Bell - Job Applicant - Interview Scheduled",
     "Bell - Job Applicant - Onboarded",
     "Bell - Job Applicant - Rejected",
     "Bell - Job Applicant - Shortlisted",
     "Bell - Job Requisition - Approved",
     "Bell - Job Requisition - Awaiting HR Manager Approval",
     "Bell - Job Requisition - Returned for Changes",
     "Bell - Workforce Plan - Approved",
     "Bell - Workforce Plan - Awaiting CAO Approval",
     "Bell - Workforce Plan - Awaiting CEO Approval",
     "Bell - Workforce Plan - Awaiting Functional Head Approval",
     "Bell - Workforce Plan - Awaiting HOD Approval",
     "Bell - Workforce Plan - Awaiting Head of OD and Total Rewards Approval",
     "Bell - Workforce Plan - Rejected",
     "Bell - Workforce Plan - Returned for Changes",
     "CAO Approval Needed (Email+System): {{ doc.title }}",
     "CEO Approval Needed (Email+System): {{ doc.title }}",
     "CEO Approval Needed: {{ doc.title }} ({{ doc.total_applicants }} applicant(s))",
     "CHRO Approval Needed: {{ doc.title }} ({{ doc.total_applicants }} applicant(s))",
     "CXO Approved - Notify HR Manager to Finalize Onboarding",
     "CXO Hiring Approval - Approved",
     "CXO Hiring Approval - Awaiting CAO Approval",
     "CXO Hiring Approval - Awaiting CEO Approval",
     "CXO Hiring Approval - Awaiting CHRO Approval",
     "CXO Hiring Approval - Awaiting Head of OD Approval",
     "CXO Hiring Approval - Rejected",
     "CXO Hiring Approval - Returned for Changes",
     "Employee Exit - Approved",
     "Employee Exit - Awaiting HR Approval",
     "Employee Exit - Awaiting Manager Approval",
     "Employee Exit - Closed",
     "Employee Exit - Rejected",
     "Exit Request - Approved",
     "Exit Request - HR Approval Needed",
     "Exit Request - Manager Approval Needed",
     "Exit Request - Rejected",
     "Job Applicant - Approved to Onboard",
     "Job Applicant - Backed Off",
     "Job Applicant - Interview Scheduled",
     "Job Applicant - Onboarded",
     "Job Applicant - Rejected",
     "Job Applicant - Shortlisted",
     "Job Requisition - Approved",
     "Job Requisition - Awaiting HR Manager Approval",
     "Job Requisition - Returned for Changes",
     "Leave - Pending HR Approval",
     "Leave - Pending Manager Approval",
     "Leave Application - Approved",
     "Leave Application - Awaiting HR Approval",
     "Leave Application - Awaiting Manager Approval",
     "Leave Application - Rejected",
     "Mid Year Review Notification - Email",
     "Mid-Year Review - Awaiting Employee Acknowledgement",
     "Mid-Year Review - Awaiting Manager Review",
     "Mid-Year Review - Completed",
     "Probation Extension - Approved",
     "Probation Extension - Awaiting HR Approval",
     "Probation Extension - Rejected",
     "Probation Review - Awaiting HR Review",
     "Probation Review - Awaiting Manager Review",
     "Probation Review - Final Decision Recorded",
     "Probation Review - Follow-Up Review Created",
     "Probation Review - Returned for Changes",
     "Probation Review Email",
     "Ready to Onboard: {{ doc.applicant_name }}",
     "Workforce Plan - Approved",
     "Workforce Plan - Awaiting CAO Approval",
     "Workforce Plan - Awaiting CEO Approval",
     "Workforce Plan - Awaiting Functional Head Approval",
     "Workforce Plan - Awaiting HOD Approval",
     "Workforce Plan - Awaiting Head of OD and Total Rewards Approval",
     "Workforce Plan - Rejected",
     "Workforce Plan - Returned for Changes"
    ]
   ]
  ]
 },
 {
  "dt": "Print Format",
  "filters": [
   [
    "name",
    "in",
    [
     "Appointment Letter",
     "Job Opening - One Pager",
     "Resignation Acknowledgement",
     "Resignation Letter"
    ]
   ]
  ]
 },
 {
  "dt": "Web Form",
  "filters": [
   [
    "name",
    "in",
    [
     "exit-interview-form",
     "resignation-request"
    ]
   ]
  ]
 },
 {
  "dt": "Dashboard Chart",
  "filters": [
   [
    "name",
    "in",
    [
     "COI Declarations by Status",
     "CXO Approval - Avg Days by Stage",
     "Hiring by Source",
     "Recruitment Funnel",
     "Workforce Plan Approval - Avg Days by Stage",
     "Workforce Plan Budget Utilisation"
    ]
   ]
  ]
 },
 {
  "dt": "Number Card",
  "filters": [
   [
    "name",
    "in",
    [
     "Applicants In Process",
     "Awaiting Joining",
     "COI Links Expired",
     "COI Pending",
     "COI Potential Conflicts",
     "COI Submitted",
     "CXO Approvals Pending",
     "Open Job Openings",
     "Workforce Plans Pending Approval"
    ]
   ]
  ]
 },
 {
  "dt": "Dashboard",
  "filters": [
   [
    "name",
    "in",
    [
     "Hiring Flow Dashboard"
    ]
   ]
  ]
 },
 {
  "dt": "Custom HTML Block",
  "filters": [
   [
    "name",
    "in",
    [
     "My COI Declaration"
    ]
   ]
  ]
 }
]

# Branding changes on the Company apply immediately.
doc_events.setdefault("Company", {})
doc_events["Company"]["on_update"] = "vfq_hr.branding.clear_branding_cache"

# Fill an Employee's empty fields from the hiring flow (mobile, salary, holiday list, approvers...).
_emp = doc_events.setdefault("Employee", {})
_bv = _emp.get("before_validate")
_emp["before_validate"] = ([_bv] if isinstance(_bv, str) else list(_bv or [])) + ["vfq_hr.employee_defaults.fill_employee_defaults"]
# v16: holidays come from Holiday List Assignment; keep it in step with the employee's list.
_ou = _emp.get("on_update")
_emp["on_update"] = ([_ou] if isinstance(_ou, str) else list(_ou or [])) + ["vfq_hr.employee_defaults.sync_holiday_list_assignment"]


# Submitted documents (see vfq_hr/submission.py): Job Requisition, Job Opening, Probation Extension,
# Mid-Year Review, Annual Performance Review and Employee Exit are submitted at final approval and locked.
def _add_doc_event(doctype, event, method):
	ev = doc_events.setdefault(doctype, {})
	cur = ev.get(event)
	ev[event] = ([cur] if isinstance(cur, str) else list(cur or [])) + [method]


_RUN = "vfq_hr.runner.run_doc_event"
_SUB = "vfq_hr.submission."
for _dt, _event, _method in (
	("Job Requisition", "before_update_after_submit", _SUB + "job_requisition_before_update_after_submit"),
	("Job Requisition", "on_update_after_submit", _RUN),
	("Job Requisition", "before_cancel", _SUB + "job_requisition_before_cancel"),
	("Job Requisition", "on_cancel", _RUN),
	("Job Opening", "validate", _SUB + "job_opening_validate"),
	("Job Opening", "before_update_after_submit", _SUB + "job_opening_before_update_after_submit"),
	("Job Opening", "before_update_after_submit", _RUN),
	("Job Opening", "on_update_after_submit", _SUB + "job_opening_on_update_after_submit"),
	("Job Applicant", "validate", _SUB + "job_applicant_validate"),
	("Employee Exit", "before_update_after_submit", _SUB + "employee_exit_before_update_after_submit"),
	("Employee Exit", "before_update_after_submit", _RUN),
	("Employee Exit", "on_update_after_submit", _RUN),
	("Employee", "on_update", "vfq_hr.coi.on_employee_update"),
	# Hiring flow rules (16.0.24)
	("Employee", "before_insert", "vfq_hr.hiring.employee_before_insert"),
	("Employee", "validate", "vfq_hr.vendor_change.employee_validate"),
	("Employee", "on_update", "vfq_hr.vendor_change.apply_vendor_change"),
	("Job Applicant", "before_validate", "vfq_hr.hiring.set_ctc_totals"),
	("Job Applicant", "validate", "vfq_hr.hiring.job_applicant_validate"),
	("Job Applicant", "on_update", "vfq_hr.budget.sync_reservation"),
	("CXO Hiring Approval", "validate", "vfq_hr.hiring.cxo_validate_applicants"),
	("CXO Hiring Approval", "validate", "vfq_hr.budget.set_cxo_overrun"),
	("Workforce Plan", "validate", "vfq_hr.access.workforce_plan_validate"),
	("Job Opening", "validate", "vfq_hr.vendor_change.job_opening_vendor_guard"),
	("Job Opening", "before_update_after_submit", "vfq_hr.vendor_change.job_opening_vendor_guard"),
	("Job Opening", "on_update", "vfq_hr.vendor_change.job_opening_vendor_added"),
	("Job Opening", "on_update_after_submit", "vfq_hr.vendor_change.job_opening_vendor_added"),
	("Journal Entry", "on_submit", "vfq_hr.budget.journal_entry_on_submit"),
	("Journal Entry", "on_cancel", "vfq_hr.budget.journal_entry_on_cancel"),
	*[(_d, _e, f"vfq_hr.naming.{_e}") for _d in ("Department", "Function", "Cost Center") for _e in ("autoname", "before_rename", "after_rename")],
	*[(_d, "before_validate", "vfq_hr.posting_date.enforce") for _d in (
		"Job Requisition", "Job Opening", "Leave Application", "Expense Claim", "Employee Advance", "Leave Encashment")],
):
	_add_doc_event(_dt, _event, _method)

# The plan's cost per head is settled before its totals are calculated.
doc_events["Workforce Plan"]["before_validate"] = ["vfq_hr.budget.align_cost_per_head", doc_events["Workforce Plan"]["before_validate"]]

# Employee records change only through HR / CXO roles; plans and budgets stay within the user's function.
has_permission = {
	"Employee": "vfq_hr.access.employee_has_permission",
	"Job Applicant": "vfq_hr.access.applicant_has_permission",
	"Workforce Plan": "vfq_hr.access.plan_has_permission",
	"Job Requisition": "vfq_hr.access.requisition_has_permission",
	"Budget": "vfq_hr.access.budget_has_permission",
}
permission_query_conditions["Budget"] = "vfq_hr.permissions.queries.pq_budget"

# Job Applicant connections: only the plan, requisition and opening behind the applicant.
override_doctype_dashboards = {"Job Applicant": "vfq_hr.hiring.dashboard"}
