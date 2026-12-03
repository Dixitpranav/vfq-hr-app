# Auto-generated: permission query hooks backed by the site's Permission Query scripts.
from vfq_hr import access
from vfq_hr.runner import run_permission_query


def _and(*conditions):
	return " and ".join(f"({c})" for c in conditions if c)


def pq_annual_performance_review(user=None, doctype=None):
	return run_permission_query('Annual Performance Review', user)


def pq_attendance(user=None, doctype=None):
	return run_permission_query('Attendance', user)


def pq_attendance_request(user=None, doctype=None):
	return run_permission_query('Attendance Request', user)


def pq_employee(user=None, doctype=None):
	return run_permission_query('Employee', user)


def pq_employee_advance(user=None, doctype=None):
	return run_permission_query('Employee Advance', user)


def pq_employee_exit(user=None, doctype=None):
	return run_permission_query('Employee Exit', user)


def pq_expense_claim(user=None, doctype=None):
	return run_permission_query('Expense Claim', user)


def pq_job_applicant(user=None, doctype=None):
	return _and(run_permission_query('Job Applicant', user), access.applicant_condition(user))


def pq_job_opening(user=None, doctype=None):
	return run_permission_query('Job Opening', user)


def pq_job_requisition(user=None, doctype=None):
	return _and(run_permission_query('Job Requisition', user), access.requisition_condition(user))


def pq_leave_allocation(user=None, doctype=None):
	return run_permission_query('Leave Allocation', user)


def pq_leave_application(user=None, doctype=None):
	return run_permission_query('Leave Application', user)


def pq_mid_year_review(user=None, doctype=None):
	return run_permission_query('Mid-Year Review', user)


def pq_probation_extension(user=None, doctype=None):
	return run_permission_query('Probation Extension', user)


def pq_probation_review(user=None, doctype=None):
	return run_permission_query('Probation Review', user)


def pq_salary_slip(user=None, doctype=None):
	return run_permission_query('Salary Slip', user)


def pq_workforce_plan(user=None, doctype=None):
	return _and(run_permission_query('Workforce Plan', user), access.plan_condition(user))


def pq_budget(user=None, doctype=None):
	return access.budget_condition(user)
