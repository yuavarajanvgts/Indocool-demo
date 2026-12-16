import frappe
from frappe import _


@frappe.whitelist()
@frappe.validate_and_sanitize_search_inputs
def job_operations(doctype, txt, searchfield, start, page_len, filters):
	"""Link-field query for the Daily Time Sheet process: only the operations that
	exist on the linked job's Work Order (i.e. the job's actual Job Card processes)."""
	job = (filters or {}).get("job")
	if not job:
		return []
	wo = frappe.db.get_value("Work Order", {"job_number": job, "docstatus": ["<", 2]}, "name", order_by="modified desc")
	if not wo:
		return []
	ops = frappe.get_all("Work Order Operation", {"parent": wo}, pluck="operation")
	ops = [o for o in ops if o and (not txt or txt.lower() in o.lower())]
	return [(o,) for o in sorted(set(ops))]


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
	frappe.db.set_value("Logbook", job, "status", "Finished")
	if not frappe.db.get_value("Logbook", job, "finish_date"):
		frappe.db.set_value("Logbook", job, "finish_date", frappe.utils.today())
	return "Finished"


@frappe.whitelist()
def mr_items_for_job(job):
	"""Items to pre-fill a Material Request from a job.

	Preference order:
	1. The job's Engineering Package pick list (submitted first), which is the agreed list of
	   components for the job.
	2. Fallback: explode the default active BOM of the job's finished item (Logbook stock code).
	Returns a list of {item_code, qty, uom, warehouse} dicts.
	"""
	rows = []
	ep = frappe.get_all("Engineering Package", {"job": job}, ["name"],
		order_by="docstatus desc, modified desc", limit=1)
	if ep:
		epd = frappe.get_doc("Engineering Package", ep[0].name)
		for p in epd.pick_list:
			if p.item_code:
				rows.append({"item_code": p.item_code, "qty": p.qty or 1, "uom": p.uom,
					"warehouse": p.section_warehouse})
		if rows:
			return rows

	stock_code = frappe.db.get_value("Logbook", job, "stock_code")
	if not stock_code:
		return rows
	bom = (frappe.db.get_value("BOM", {"item": stock_code, "is_active": 1, "is_default": 1}, "name")
		or frappe.db.get_value("BOM", {"item": stock_code, "is_active": 1}, "name"))
	if not bom:
		return rows
	for it in frappe.get_doc("BOM", bom).items:
		rows.append({"item_code": it.item_code, "qty": it.qty or 1, "uom": it.uom,
			"warehouse": it.source_warehouse})
	return rows


@frappe.whitelist()
def required_item_availability(work_order):
	"""For each required item on a Work Order, report the required qty, the qty on hand
	in the WIP warehouse, and the qty on hand in that row's source warehouse. Lets the
	user decide per item whether to raise a Material Request (purchase) or a Stock Entry
	for material transfer for manufacture. Read-only: no documents are changed."""
	from erpnext.stock.utils import get_latest_stock_qty

	wo = frappe.get_doc("Work Order", work_order)
	wip_warehouse = wo.wip_warehouse
	rows = []
	for item in wo.required_items:
		source_qty = (
			get_latest_stock_qty(item.item_code, item.source_warehouse)
			if item.source_warehouse
			else 0
		)
		wip_qty = get_latest_stock_qty(item.item_code, wip_warehouse) if wip_warehouse else 0
		rows.append({
			"name": item.name,
			"item_code": item.item_code,
			"item_name": item.item_name,
			"stock_uom": item.stock_uom,
			"required_qty": item.required_qty,
			"source_warehouse": item.source_warehouse,
			"wip_warehouse": wip_warehouse,
			"available_qty_at_source_warehouse": source_qty or 0,
			"available_qty_at_wip_warehouse": wip_qty or 0,
		})
	return rows


@frappe.whitelist()
def office_wo_qr(name):
	"""QR code (SVG data URI, via Frappe's built-in get_qr_code) that opens the Office Work Order
	in the 'ISC Office Work Order' print format."""
	from urllib.parse import urlencode

	from frappe.utils.print_format_generator import get_qr_code

	url = frappe.utils.get_url("/printview?" + urlencode({"doctype": "Office Work Order", "name": name,
		"format": "ISC Office Work Order", "no_letterhead": 1}))
	return get_qr_code(url)
