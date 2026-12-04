import frappe
from frappe import _


@frappe.whitelist()
def create_office_wo(job):
	"""Logbook button: CS creates the office WO (SOP step 4)."""
	if frappe.db.exists("Office Work Order", job):
		return job
	lb = frappe.get_doc("Logbook", job)
	doc = frappe.get_doc({"doctype": "Office Work Order", "job": job, "od_fabrication": 1,
		"job_instruction": lb.description})
	doc.insert()
	return doc.name


@frappe.whitelist()
def complete_job(job):
	"""SOP step 16-17: all documents collected -> job status Complete."""
	missing = []
	if not frappe.db.exists("Office Work Order", {"job": job, "docstatus": 1}):
		missing.append(_("Office WO not submitted"))
	if not frappe.db.exists("Engineering Package", {"job": job, "docstatus": 1}):
		missing.append(_("Engineering Package not released"))
	if not frappe.db.exists("Work Order", {"job_number": job, "docstatus": 1}):
		missing.append(_("Production Work Order not submitted"))
	if frappe.db.exists("Work Order", {"job_number": job, "docstatus": 1, "status": ["!=", "Completed"]}):
		missing.append(_("Production Work Order not completed"))
	if frappe.db.exists("Material Request", {"job_number": job, "docstatus": 0}):
		missing.append(_("Some Material Requests are still draft / pending approval"))
	if missing:
		frappe.throw("<br>".join(missing), title=_("Cannot complete job {0}").format(job))
	frappe.db.set_value("Logbook", job, "job_status", "Complete")
	return "Complete"


@frappe.whitelist()
def office_wo_qr(name):
	"""QR code (SVG data URI, via Frappe's built-in get_qr_code) that opens the Office Work Order
	in the 'ISC Office Work Order' print format."""
	from urllib.parse import urlencode

	from frappe.utils.print_format_generator import get_qr_code

	url = frappe.utils.get_url("/printview?" + urlencode({"doctype": "Office Work Order", "name": name,
		"format": "ISC Office Work Order", "no_letterhead": 1}))
	return get_qr_code(url)
