# Copyright (c) 2026, ERPion
# License: MIT
"""Conflict of Interest (COI) declaration, filled online by the employee.

Flow
- On activation (or HR Ops "Send COI Form") a COI Declaration is created for the employee and a
  personal link (/coi?t=<token>) valid for 2 days is emailed to their official email. The employee
  must be logged in as themselves to open it. A ToDo is assigned to them and the Employee Self
  Service workspace shows the task.
- The employee saves a draft any number of times and submits with a drawn signature. Submitted
  declarations are locked; a PDF in the paper-form layout is filed in Home/COI.
- An expired link: the employee opens the form again from ESS (a new link is issued) and HR Ops
  get a bell alert. HR Ops / HR Manager can resend; HR Manager can send a submitted declaration
  back for correction. The employee can file an updated declaration later (history is kept).
- Every answer is stored in fields and child tables for the COI reports and dashboard cards.

Confidentiality: only HR roles can read COI Declarations (doctype permissions). The employee never
gets desk access to the doctype; the portal endpoints below check that the logged-in user is the
declaration's employee.
"""

import hashlib
import json
import re
import secrets
from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import add_to_date, cint, format_datetime, formatdate, get_datetime, get_url, now_datetime

DOCTYPE = "COI Declaration"
OPEN_STATUSES = ("Pending", "Draft", "Sent Back")
LINK_VALID_HOURS = 48
COMPANY_LABEL = "Explora"
EMAIL_TEMPLATE = "Employee COI Declaration"
SEND_ROLES = {"HR Ops", "HR Manager", "System Manager"}
SEND_BACK_ROLES = {"HR Manager", "System Manager"}
MAX_DATA = 140
MAX_TEXT = 2000
MAX_SIGNATURE = 400_000

YES_NO_FIELDS = (
	"spouse_in_qatar",
	"spouse_planning_to_bring",
	"has_children",
	"bring_children",
	"has_vodafone_relatives",
	"has_related_business",
	"has_ooredoo_relatives",
	"has_former_colleagues",
)

# table fieldname -> (YES/NO question that enables it, child doctype, columns, required columns)
TABLES = {
	"vodafone_relatives": ("has_vodafone_relatives", "COI Vodafone Relative",
		("relative_name", "department", "relation_type", "email_address"), ("relative_name", "relation_type")),
	"related_businesses": ("has_related_business", "COI Related Business",
		("relative_name", "relation_type", "company_name", "service_provided"), ("relative_name", "relation_type", "company_name")),
	"ooredoo_relatives": ("has_ooredoo_relatives", "COI Ooredoo Relative",
		("relative_name", "relation_type", "position_title"), ("relative_name", "relation_type")),
	"former_colleagues": ("has_former_colleagues", "COI Former Colleague",
		("colleague_name", "function_department", "position_title"), ("colleague_name",)),
	"referred_by": (None, "COI Referrer",
		("employee_name", "function_department", "position_title"), ("employee_name",)),
}

CONFLICT_QUESTIONS = (
	("has_vodafone_relatives", "Relative at Vodafone Qatar, a subsidiary, vendor or partner"),
	("has_related_business", "Own / relative's business provides services to Vodafone Qatar"),
	("has_ooredoo_relatives", "Relative employed with Ooredoo Qatar"),
	("has_former_colleagues", "Will work with former colleague(s)"),
)

FIRST_DEGREE = {
	"Father", "Mother", "Son", "Daughter", "Brother", "Sister",
	"Stepfather", "Stepmother", "Stepson", "Stepdaughter", "Stepbrother", "Stepsister",
}
OTHER_RELATIVES = {
	"Cousin", "Father-in-law", "Mother-in-law", "Son-in-law", "Daughter-in-law", "Brother-in-law",
	"Sister-in-law", "Uncle", "Aunt", "Nephew", "Niece", "Grandfather", "Grandmother", "Grandchild",
}

# Columns of the paper form's tables (label, width), used by the web page and the PDF.
TABLE_COLUMNS = {
	"vodafone_relatives": [("relative_name", "Name of Relative", "30%"), ("department", "Department", "22%"),
		("relation_type", "Type of Relation", "20%"), ("email_address", "Email Address", "28%")],
	"related_businesses": [("relative_name", "Name of Relative", "28%"), ("relation_type", "Type of Relation", "20%"),
		("company_name", "Company Name", "28%"), ("service_provided", "Service Provided", "24%")],
	"ooredoo_relatives": [("relative_name", "Name of Relative", "40%"), ("relation_type", "Type of Relation", "30%"),
		("position_title", "Position Title", "30%")],
	"former_colleagues": [("colleague_name", "Name of Colleague", "40%"), ("function_department", "Function/Department", "30%"),
		("position_title", "Position Title", "30%")],
	"referred_by": [("employee_name", "Name of Employee", "40%"), ("function_department", "Function/Department", "30%"),
		("position_title", "Position Title", "30%")],
}


# =================================================================== helpers
def _hash(token):
	return hashlib.sha256((token or "").encode()).hexdigest()


def _roles(user=None):
	return set(frappe.get_roles(user or frappe.session.user))


def _require_roles(allowed, action):
	if frappe.session.user != "Administrator" and not (_roles() & allowed):
		frappe.throw(_("You are not permitted to {0}.").format(action), frappe.PermissionError)


def _skip_automation():
	f = frappe.flags
	return bool(f.in_install or f.in_migrate or f.in_import or getattr(f, "vfq_hr_disable_logic", False))


def _employee_of_user(user=None):
	user = user or frappe.session.user
	if not user or user == "Guest":
		return None
	return frappe.db.get_value("Employee", {"user_id": user}, "name")


def _relation_options(child_doctype):
	return [o for o in (frappe.get_meta(child_doctype).get_options("relation_type") or "").split("\n") if o]


def relation_degree(relation):
	if not relation:
		return None
	if relation in FIRST_DEGREE:
		return "First-degree"
	if relation in OTHER_RELATIVES:
		return "Other relative"
	if relation == "Self":
		return "Self"
	if relation in ("Spouse", "Fiancé / Fiancée"):
		return "Spouse / Fiancé"
	return "Other"


def apply_derived(doc):
	"""Derived values kept on the declaration (called from the controller's validate)."""
	for table in ("vodafone_relatives", "related_businesses", "ooredoo_relatives"):
		for row in doc.get(table) or []:
			row.relation_degree = relation_degree(row.relation_type)
	reasons = [label for field, label in CONFLICT_QUESTIONS if doc.get(field) == "Yes"]
	doc.potential_conflict = 1 if reasons else 0
	doc.conflict_reasons = "\n".join(reasons) or None


def _employee_header(emp):
	function = emp.get("custom_function")
	department = frappe.db.get_value("Department", emp.department, "department_name") if emp.department else None
	return {
		"full_name": emp.employee_name,
		"function_department": " / ".join(x for x in (function, department) if x) or None,
		"offered_position": emp.designation,
	}


def _save(doc):
	doc.flags.ignore_permissions = True
	doc.flags.vfq_coi_system = True
	try:
		doc.save()
	finally:
		# The flag must not outlive this save (a later desk save of the same object would bypass the lock).
		doc.flags.vfq_coi_system = False
		doc.flags.ignore_permissions = False


def _issue_link(doc):
	"""Give the declaration a fresh personal link (the previous one stops working)."""
	token = secrets.token_urlsafe(32)
	doc.link_token_hash = _hash(token)
	doc.link_expires_on = add_to_date(now_datetime(), hours=LINK_VALID_HOURS)
	doc.link_expired = 0
	doc.expiry_alert_sent = 0
	return token


def _link_url(token):
	return get_url("/coi?t=" + quote(token))


def _employee_status(doc):
	if doc.status in OPEN_STATUSES and cint(doc.link_expired):
		return "Link Expired"
	return {"Pending": "Sent", "Draft": "Draft", "Sent Back": "Sent Back", "Submitted": "Submitted"}.get(doc.status)


def _sync_employee(doc, note=None, status=None):
	values = {
		"custom_coi_declaration": doc.name,
		"custom_coi_status": status or _employee_status(doc),
		"custom_coi_sent_to": doc.sent_to,
		"custom_coi_trigger_date": get_datetime(doc.first_sent_on).date() if doc.first_sent_on else None,
		"custom_coi_link_expires_on": doc.link_expires_on if doc.status in OPEN_STATUSES else None,
		"custom_coi_received_on": doc.submitted_on if doc.status == "Submitted" else None,
		"custom_coi_form": doc.declaration_pdf if doc.status == "Submitted" else None,
	}
	if note is not None:
		values["custom_coi_note"] = note
	meta = frappe.get_meta("Employee")
	values = {k: v for k, v in values.items() if meta.has_field(k)}
	if values:
		frappe.db.set_value("Employee", doc.employee, values, update_modified=False)


def _notify_hr_ops(subject, body, doctype, name):
	users = frappe.get_all("Has Role", filters={"role": "HR Ops", "parenttype": "User"}, pluck="parent")
	users = frappe.get_all("User", filters={"name": ["in", users or ["__none__"]], "enabled": 1}, pluck="name")
	for user in users:
		if user in ("Administrator", "Guest"):
			continue
		frappe.get_doc({
			"doctype": "Notification Log", "for_user": user, "type": "Alert", "document_type": doctype,
			"document_name": name, "subject": subject, "email_content": body,
		}).insert(ignore_permissions=True)


def _ensure_todo(doc, user):
	"""One open ToDo for the employee: 'Complete your COI declaration', due when the link expires."""
	if not user:
		return
	due = get_datetime(doc.link_expires_on).date() if doc.link_expires_on else None
	description = _(
		"Complete your Conflict of Interest (COI) declaration. <a href=\"/coi\">Open the COI form</a>"
	)
	existing = frappe.db.get_value(
		"ToDo", {"reference_type": DOCTYPE, "reference_name": doc.name, "allocated_to": user, "status": "Open"}, "name"
	)
	if existing:
		frappe.db.set_value("ToDo", existing, {"date": due, "description": description}, update_modified=False)
		return
	frappe.get_doc({
		"doctype": "ToDo", "allocated_to": user, "reference_type": DOCTYPE, "reference_name": doc.name,
		"description": description, "date": due, "priority": "High", "assigned_by": frappe.session.user,
	}).insert(ignore_permissions=True)


def _close_todos(doc):
	for name in frappe.get_all("ToDo", filters={"reference_type": DOCTYPE, "reference_name": doc.name, "status": "Open"}, pluck="name"):
		frappe.db.set_value("ToDo", name, "status", "Closed", update_modified=False)


def _open_declaration(employee):
	return frappe.db.get_value(
		DOCTYPE, {"employee": employee, "status": ["in", OPEN_STATUSES]}, "name", order_by="creation desc"
	)


def _latest_declaration(employee):
	name = _open_declaration(employee) or frappe.db.get_value(
		DOCTYPE, {"employee": employee, "status": "Submitted"}, "name", order_by="submitted_on desc"
	)
	return frappe.get_doc(DOCTYPE, name) if name else None


# ===================================================================== email
def _render_email(emp, doc, url, reason=None):
	if not frappe.db.exists("Email Template", EMAIL_TEMPLATE):
		tmpl = None
	else:
		name = frappe.db.get_single_value("HR Settings", "custom_coi_email_template") if frappe.get_meta("HR Settings").has_field("custom_coi_email_template") else None
		tmpl = frappe.get_doc("Email Template", name if name and frappe.db.exists("Email Template", name) else EMAIL_TEMPLATE)
	ctx = {
		"doc": emp,
		"declaration": doc,
		"coi_link": url,
		"coi_link_expires_on": format_datetime(doc.link_expires_on, "dd-MM-yyyy HH:mm"),
		"sent_back_reason": reason,
	}
	if tmpl:
		subject = frappe.render_template(tmpl.subject, ctx)
		body = frappe.render_template((tmpl.response_html if tmpl.use_html else tmpl.response) or "", ctx)
		source = (tmpl.response_html or "") + (tmpl.response or "")
	else:
		subject = _("Conflict of Interest (COI) Declaration - {0} ({1})").format(emp.employee_name, emp.name)
		body, source = "", ""
	if reason:
		subject = _("Correction requested: ") + subject
		body = (
			"<p><b>" + _("HR has sent your COI declaration back for correction:") + "</b><br>"
			+ frappe.utils.escape_html(reason) + "</p>" + body
		)
	if "coi_link" not in source:
		# The template predates the online form (or was customised without the link): add it.
		body += (
			"<p><a href=\"{0}\" style=\"display:inline-block;padding:10px 18px;background:#e60000;color:#fff;"
			"text-decoration:none;border-radius:4px\">{1}</a></p><p>{2}</p>"
		).format(url, _("Open my COI Declaration form"),
			_("This personal link is valid until {0}. Log in with your own account to open it.").format(ctx["coi_link_expires_on"]))
	return subject, body


def _send_email(emp, doc, url, reason=None):
	subject, body = _render_email(emp, doc, url, reason)
	frappe.sendmail(
		recipients=[doc.sent_to],
		subject=subject,
		message=body,
		reference_doctype=DOCTYPE,
		reference_name=doc.name,
	)


# ================================================================ HR: send
def send_coi(employee, reason=None):
	"""Create (or reuse) the open declaration, issue a personal link, email it and assign the task.

	Returns {"status", "note", "declaration"}; status is "Sent" or "Sending Failed" (the Employee's
	COI status), or "Submitted" when the employee has already submitted (nothing is sent)."""
	emp = frappe.get_doc("Employee", employee)
	name = _open_declaration(emp.name)
	if not name and frappe.db.exists(DOCTYPE, {"employee": emp.name, "status": "Submitted"}):
		return {"status": "Submitted", "declaration": None,
			"note": _("The employee has already submitted the COI declaration. Open it and use Send Back to request a correction.")}

	doc = frappe.get_doc(DOCTYPE, name) if name else frappe.new_doc(DOCTYPE)
	if doc.is_new():
		doc.employee = emp.name
		doc.status = "Pending"
	if doc.status in OPEN_STATUSES:
		doc.update(_employee_header(emp))
	recipient = (emp.company_email or emp.user_id or "").strip()
	token = _issue_link(doc)
	doc.sent_to = recipient or None
	_save(doc)

	if not recipient:
		note = _("No Official Email (VFQ) on the employee record.")
		status = "Sending Failed"
	else:
		try:
			_send_email(emp, doc, _link_url(token), reason=reason)
			now = now_datetime()
			doc.first_sent_on = doc.first_sent_on or now
			doc.last_sent_on = now
			doc.send_count = cint(doc.send_count) + 1
			_save(doc)
			status = "Sent"
			note = _("COI form link emailed to {0} on {1}; valid until {2}.").format(
				recipient, formatdate(now), format_datetime(doc.link_expires_on, "dd-MM-yyyy HH:mm"))
		except Exception as e:
			frappe.log_error(title="VFQ HR: COI email not sent", message=frappe.get_traceback())
			status = "Sending Failed"
			note = _("COI email could not be sent: {0}").format(str(e)[:300])

	_ensure_todo(doc, emp.user_id)
	_sync_employee(doc, note=note, status=None if status == "Sent" else status)
	if status != "Sent":
		_notify_hr_ops(_("COI email not sent: {0}").format(emp.employee_name or emp.name), note, "Employee", emp.name)
	return {"status": status, "note": note, "declaration": doc.name}


@frappe.whitelist(methods=["POST"])
def send_coi_form(employee=None):
	"""HR Ops / HR Manager: send or resend the COI form link (Employee > COI > Send COI Form)."""
	_require_roles(SEND_ROLES, _("send the COI form"))
	employee = employee or frappe.form_dict.get("employee")
	if frappe.db.get_value("Employee", employee, "status") != "Active":
		frappe.throw(_("Activate the employee first. The COI form is sent to active employees."))
	result = send_coi(employee)
	frappe.response["message"] = result
	return result


@frappe.whitelist(methods=["POST"])
def send_back(name, reason):
	"""HR Manager: send a submitted declaration back to the employee for correction."""
	_require_roles(SEND_BACK_ROLES, _("send a COI declaration back"))
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Enter the reason for sending the declaration back."))
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.status != "Submitted":
		frappe.throw(_("Only a submitted declaration can be sent back."))
	doc.status = "Sent Back"
	doc.sent_back_on = now_datetime()
	doc.sent_back_by = frappe.session.user
	doc.sent_back_reason = reason[:MAX_TEXT]
	_save(doc)
	doc.add_comment("Comment", _("Sent back for correction: {0}").format(frappe.utils.escape_html(reason)))
	return send_coi(doc.employee, reason=reason)


def on_employee_update(doc, method=None):
	"""Employee on_update: email the COI form link when the employee becomes Active."""
	if _skip_automation():
		return
	before = doc.get_doc_before_save()
	if doc.status != "Active" or not before or before.status == "Active":
		return
	if (doc.get("custom_coi_status") or "") in ("Sent", "Draft", "Sent Back", "Link Expired", "Submitted", "Received"):
		return
	send_coi(doc.name)


# ========================================================= employee portal
def page_context(context):
	"""Context for /coi (vfq_hr/www/coi.py)."""
	token = (frappe.form_dict.get("t") or "").strip()
	if frappe.session.user == "Guest":
		frappe.local.flags.redirect_location = "/login?redirect-to=" + quote("/coi" + ("?t=" + token if token else ""), safe="")
		raise frappe.Redirect

	context.no_cache = 1
	context.show_sidebar = 0
	context.app_version = frappe.get_attr("vfq_hr.__version__")
	context.title = _("Conflict of Interest Declaration")
	context.token = token
	context.decl = None
	context.editable = False
	context.state = "form"

	employee = _employee_of_user()
	if not employee:
		context.state = "no_employee"
		return context

	doc = None
	if token:
		name = frappe.db.get_value(DOCTYPE, {"link_token_hash": _hash(token)}, "name")
		doc = frappe.get_doc(DOCTYPE, name) if name else None
		if not doc:
			# Used or replaced link: show the employee's current declaration instead.
			doc = _latest_declaration(employee)
			if doc and doc.status in OPEN_STATUSES:
				context.state = "replaced"
				return context
		elif doc.employee != employee:
			context.state = "not_yours"
			return context
		elif doc.status in OPEN_STATUSES and get_datetime(doc.link_expires_on) < now_datetime():
			context.state = "expired"
			return context
	else:
		doc = _latest_declaration(employee)
		if doc and doc.status in OPEN_STATUSES:
			# Opened from Employee Self Service: issue a fresh link and continue on it.
			new_token = _issue_link(doc)
			_save(doc)
			_sync_employee(doc)
			frappe.db.commit()
			frappe.local.flags.redirect_location = "/coi?t=" + quote(new_token)
			raise frappe.Redirect

	if not doc:
		context.state = "none"
		return context

	context.decl = doc
	context.editable = doc.status in OPEN_STATUSES
	context.update(form_context(doc, context.editable))
	context.expires_str = format_datetime(doc.link_expires_on, "dd-MM-yyyy HH:mm") if doc.link_expires_on else ""
	context.submitted_str = formatdate(doc.submitted_on) if doc.submitted_on else ""
	context.last_saved_str = format_datetime(doc.last_saved_on, "dd-MM-yyyy HH:mm") if doc.last_saved_on else ""
	return context


def form_context(doc, editable):
	return {
		"d": doc,
		"editable": editable,
		"company_label": COMPANY_LABEL,
		"columns": {t: [{"field": f, "label": _(l), "width": w} for f, l, w in cols] for t, cols in TABLE_COLUMNS.items()},
		"relation_options": {t: _relation_options(TABLES[t][1]) for t in ("vodafone_relatives", "related_businesses", "ooredoo_relatives")},
		"signed_date": formatdate(doc.signed_on or now_datetime(), "dd-MM-yyyy"),
		"sent_back_reason": doc.sent_back_reason if doc.status == "Sent Back" else None,
	}


def _clean(value, limit=MAX_DATA):
	if value is None:
		return None
	value = str(value).strip()
	return value[:limit] or None


def apply_answers(doc, data):
	"""Copy the employee's answers from the web form onto the declaration (normalised)."""
	for field in YES_NO_FIELDS:
		value = data.get(field)
		doc.set(field, value if value in ("Yes", "No") else None)
	# Follow-up questions only apply to one answer.
	if doc.spouse_in_qatar != "No":
		doc.spouse_planning_to_bring = None
	if doc.has_children != "Yes":
		doc.bring_children = None
	doc.job_awareness = _clean(data.get("job_awareness"), MAX_TEXT)
	doc.declaration_accepted = 1 if cint(data.get("declaration_accepted")) else 0
	signature = data.get("signature")
	if signature and isinstance(signature, str) and signature.startswith("data:image/png;base64,") and len(signature) < MAX_SIGNATURE:
		doc.signature = signature
	elif signature == "":
		doc.signature = None

	for table, (question, child, columns, _required) in TABLES.items():
		enabled = question is None or doc.get(question) == "Yes"
		allowed_relations = set(_relation_options(child)) if "relation_type" in columns else None
		doc.set(table, [])
		if not enabled:
			continue
		for row in (data.get(table) or [])[:50]:
			if not isinstance(row, dict):
				continue
			values = {c: _clean(row.get(c)) for c in columns}
			if allowed_relations is not None and values.get("relation_type") not in allowed_relations:
				values["relation_type"] = None
			if any(values.values()):
				doc.append(table, values)


def missing_answers(doc):
	"""Messages for everything still missing before the declaration can be submitted."""
	missing = []
	if not doc.spouse_in_qatar:
		missing.append(_("1. Is your spouse/fiancé in Qatar?"))
	elif doc.spouse_in_qatar == "No" and not doc.spouse_planning_to_bring:
		missing.append(_("1. Are you planning to bring your spouse/fiancé to Qatar?"))
	if not doc.has_children:
		missing.append(_("2. Do you have any children?"))
	elif doc.has_children == "Yes" and not doc.bring_children:
		missing.append(_("2. Are you planning to bring your children to Qatar?"))
	for number, (table, (question, _child, _cols, required)) in zip((3, 4, 5, 6), list(TABLES.items())[:4]):
		if not doc.get(question):
			missing.append(_("Question {0}: answer YES or NO").format(number))
		elif doc.get(question) == "Yes":
			rows = doc.get(table) or []
			if not rows:
				missing.append(_("Question {0}: add the details (at least one row)").format(number))
			elif any(not all(r.get(c) for c in required) for r in rows):
				missing.append(_("Question {0}: complete every row").format(number))
	if not doc.job_awareness:
		missing.append(_("7. How you became aware of this job opportunity"))
	if any(not r.get("employee_name") for r in doc.get("referred_by") or []):
		missing.append(_("7. Name of the referring employee"))
	if not cint(doc.declaration_accepted):
		missing.append(_("Tick the declaration"))
	if not doc.signature:
		missing.append(_("Candidate Signature"))
	return missing


def _portal_doc(token):
	"""The declaration behind a portal token, after checking it belongs to the logged-in employee."""
	employee = _employee_of_user()
	if not employee:
		frappe.throw(_("Your user is not linked to an employee record."), frappe.PermissionError)
	name = frappe.db.get_value(DOCTYPE, {"link_token_hash": _hash(token)}, "name") if token else None
	if not name:
		frappe.throw(_("This link is no longer valid. Open the COI form again from Employee Self Service."), title=_("Link Not Valid"))
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.employee != employee:
		frappe.throw(_("This COI form belongs to another employee."), frappe.PermissionError)
	if doc.status not in OPEN_STATUSES:
		frappe.throw(_("This declaration has already been submitted."), title=_("Already Submitted"))
	if get_datetime(doc.link_expires_on) < now_datetime():
		frappe.throw(_("This link has expired. Open the COI form again from Employee Self Service."), title=_("Link Expired"))
	return doc


@frappe.whitelist(methods=["POST"])
def save_declaration(token, data, submit=0):
	"""Employee: Save as Draft (submit=0) or Submit (submit=1) from the /coi page."""
	doc = _portal_doc(token)
	if isinstance(data, str):
		data = json.loads(data or "{}")
	if not isinstance(data, dict):
		frappe.throw(_("Invalid form data."))
	emp = frappe.get_doc("Employee", doc.employee)
	doc.update(_employee_header(emp))
	apply_answers(doc, data)
	doc.last_saved_on = now_datetime()

	if not cint(submit):
		if doc.status == "Pending":
			doc.status = "Draft"
		_save(doc)
		_sync_employee(doc)
		return {"status": doc.status, "message": _("Draft saved. You can come back and finish it before the link expires.")}

	missing = missing_answers(doc)
	if missing:
		frappe.throw("<br>".join(["<b>" + _("Please complete:") + "</b>"] + missing), title=_("Form Incomplete"))
	now = now_datetime()
	doc.status = "Submitted"
	doc.signed_on = now
	doc.submitted_on = now
	doc.link_token_hash = None
	doc.link_expired = 0
	_save(doc)

	if doc.previous_declaration and frappe.db.get_value(DOCTYPE, doc.previous_declaration, "status") == "Submitted":
		frappe.db.set_value(DOCTYPE, doc.previous_declaration, "status", "Superseded", update_modified=False)
	_close_todos(doc)
	_attach_pdf(doc)
	_sync_employee(doc, note=_("COI declaration {0} submitted online on {1}.").format(doc.name, formatdate(now)))
	return {"status": doc.status, "message": _("Thank you. Your COI declaration has been submitted.")}


@frappe.whitelist(methods=["POST"])
def start_updated_declaration():
	"""Employee: file an updated declaration (answers copied from the last submitted one)."""
	employee = _employee_of_user()
	if not employee:
		frappe.throw(_("Your user is not linked to an employee record."), frappe.PermissionError)
	if _open_declaration(employee):
		return {"url": "/coi"}
	last = _latest_declaration(employee)
	if not last:
		frappe.throw(_("You have no COI declaration yet. HR will send you the form."))
	doc = frappe.copy_doc(last)
	doc.status = "Draft"
	doc.previous_declaration = last.name
	for field in ("signature", "signed_on", "declaration_accepted", "submitted_on", "declaration_pdf",
		"sent_back_on", "sent_back_by", "sent_back_reason"):
		doc.set(field, None)
	doc.update(_employee_header(frappe.get_doc("Employee", employee)))
	doc.sent_to = last.sent_to
	token = _issue_link(doc)
	doc.flags.ignore_permissions = True
	doc.flags.vfq_coi_system = True
	doc.insert()
	_ensure_todo(doc, frappe.session.user)
	_sync_employee(doc, note=_("Employee started an updated COI declaration {0}.").format(doc.name))
	return {"url": "/coi?t=" + quote(token)}


@frappe.whitelist()
def download_declaration(name):
	"""The submitted declaration PDF, for the employee it belongs to or HR."""
	doc = frappe.get_doc(DOCTYPE, name)
	if doc.employee != _employee_of_user() and not doc.has_permission("read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	if not doc.declaration_pdf:
		frappe.throw(_("The PDF is not available yet."))
	file = frappe.get_doc("File", {"file_url": doc.declaration_pdf, "attached_to_doctype": DOCTYPE, "attached_to_name": doc.name})
	frappe.local.response.filename = file.file_name
	frappe.local.response.filecontent = file.get_content()
	frappe.local.response.type = "download"


@frappe.whitelist()
def my_coi_status():
	"""Employee Self Service card: the logged-in employee's COI task."""
	employee = _employee_of_user()
	if not employee:
		return {"status": None}
	doc = _latest_declaration(employee)
	if not doc:
		legacy = frappe.db.get_value("Employee", employee, "custom_coi_status") if frappe.get_meta("Employee").has_field("custom_coi_status") else None
		return {"status": "Received" if legacy == "Received" else None}
	expired = doc.status in OPEN_STATUSES and get_datetime(doc.link_expires_on) < now_datetime()
	return {
		"status": doc.status,
		"name": doc.name,
		"expired": expired,
		"link_expires_on": format_datetime(doc.link_expires_on, "dd-MM-yyyy HH:mm") if doc.link_expires_on else None,
		"submitted_on": formatdate(doc.submitted_on) if doc.submitted_on else None,
		"sent_back_reason": doc.sent_back_reason if doc.status == "Sent Back" else None,
		"has_pdf": bool(doc.declaration_pdf),
	}


# ======================================================================= PDF
def coi_form_html(doc, standalone=False):
	"""The form in the paper layout: embedded in the print format "COI Declaration", or as a
	standalone HTML document for the filed PDF."""
	if isinstance(doc, str):
		doc = frappe.get_doc(DOCTYPE, doc)
	if not doc.has_permission("read") and doc.employee != _employee_of_user():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	ctx = form_context(doc, editable=False)
	ctx["standalone"] = standalone
	with open(frappe.get_app_path("vfq_hr", "public", "css", "coi_form.css")) as f:
		css = f.read()
	# wkhtmltopdf (old WebKit) has no CSS custom properties: inline their values.
	css_vars = dict(re.findall(r"--([\w-]+):\s*([^;]+);", css))
	ctx["css"] = re.sub(r"var\(--([\w-]+)(?:,\s*([^)]+))?\)", lambda m: css_vars.get(m.group(1), m.group(2) or ""), css)
	return frappe.render_template("vfq_hr/templates/coi/coi_print.html", ctx)


def _attach_pdf(doc):
	"""File the submitted declaration as PDF in Home/COI (attached to the declaration: HR-only)."""
	try:
		from frappe.utils.pdf import get_pdf

		pdf = get_pdf(coi_form_html(doc, standalone=True), {"page-size": "A4", "margin-top": "12mm", "margin-bottom": "12mm",
			"margin-left": "12mm", "margin-right": "12mm"})
		day = formatdate(doc.submitted_on or now_datetime(), "yyyy-MM-dd")
		file_name = "{0}_{1}_COI_{2}.pdf".format((doc.employee_name or doc.employee).replace("/", "-"), doc.employee, day)
		folder = "Home/COI" if frappe.db.exists("File", "Home/COI") else "Home"
		f = frappe.get_doc({
			"doctype": "File", "file_name": file_name, "content": pdf, "is_private": 1, "folder": folder,
			"attached_to_doctype": DOCTYPE, "attached_to_name": doc.name, "attached_to_field": "declaration_pdf",
		})
		f.flags.ignore_permissions = True
		f.insert()
		frappe.db.set_value(DOCTYPE, doc.name, "declaration_pdf", f.file_url, update_modified=False)
		doc.declaration_pdf = f.file_url
	except Exception:
		frappe.log_error(title="VFQ HR: COI declaration PDF not created", message=frappe.get_traceback())


# ================================================================= scheduler
def process_expired_links():
	"""Hourly: mark expired links, alert HR Ops once per link, show 'Link Expired' on the Employee."""
	rows = frappe.get_all(
		DOCTYPE,
		filters={"status": ["in", OPEN_STATUSES], "link_expires_on": ["<", now_datetime()], "expiry_alert_sent": 0},
		fields=["name", "employee", "employee_name"],
	)
	for row in rows:
		frappe.db.set_value(DOCTYPE, row.name, {"link_expired": 1, "expiry_alert_sent": 1}, update_modified=False)
		doc = frappe.get_doc(DOCTYPE, row.name)
		_sync_employee(doc, note=_("COI link expired without submission. Resend the COI form or ask the employee to open it from Employee Self Service."))
		_notify_hr_ops(
			_("COI link expired: {0}").format(row.employee_name or row.employee),
			_("The COI declaration {0} was not submitted before its link expired. Resend the COI form from the Employee record.").format(row.name),
			DOCTYPE, row.name,
		)
