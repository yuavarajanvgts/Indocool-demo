import frappe
from frappe.utils import flt, today
from erpnext.stock.utils import get_latest_stock_qty
from erpnext.stock.doctype.material_request.material_request import make_purchase_order as _make_purchase_order

# Terminal manufacturing states for a Logbook job:
FINISHED = "Finished"  # Work Order completed AND finished stock is in the Finished Goods warehouse
FINISHED_NOT_STORED = "Finished - Not Stored"  # Work Order completed, but stock not yet moved to Finished Goods

# Job statuses we must never override (set deliberately, not by the manufacturing flow)
KEEP = ("Lost", "Lost - writen off", "Transferred To New J/n")


def _set_date_if_empty(job, fieldname, date):
	"""Stamp a Logbook date field once (first time the event happens)."""
	if not date or frappe.db.get_value("Logbook", job, fieldname):
		return
	frappe.db.set_value("Logbook", job, fieldname, date)


def _work_order_for_job(job):
	"""Latest submitted Work Order for this Logbook job."""
	rows = frappe.get_all(
		"Work Order",
		filters={"job_number": job, "docstatus": 1},
		fields=["name", "status", "production_item", "fg_warehouse"],
		order_by="modified desc",
		limit=1,
	)
	return rows[0] if rows else None


def _in_finished_goods(wo):
	"""True if the produced item actually sits in the Work Order's finished-goods warehouse."""
	if not wo.get("production_item") or not wo.get("fg_warehouse"):
		return False
	return flt(get_latest_stock_qty(wo["production_item"], wo["fg_warehouse"])) > 0


def sync_job_status(job, event_date=None):
	"""Set the Logbook job status from the Work Order + finished-goods stock:
	  - WO Completed and stock in Finished Goods         -> Finished (+ stamp Date Finished)
	  - WO Completed but stock not yet in Finished Goods -> Finished - Not Stored
	Idempotent; never downgrades a fully-Finished job and never touches Lost/Transferred jobs."""
	if not job or not frappe.db.exists("Logbook", job):
		return
	current = frappe.db.get_value("Logbook", job, "status") or ""
	if current in KEEP:
		return

	wo = _work_order_for_job(job)
	if not wo or wo["status"] != "Completed":
		return  # manufacturing not finished yet -> leave the status alone

	target = FINISHED if _in_finished_goods(wo) else FINISHED_NOT_STORED

	# Don't downgrade: if the job is already Finished, a later stock movement out of FG
	# (e.g. dispatch) must not push it back to "Not Stored".
	if current == FINISHED and target == FINISHED_NOT_STORED:
		return

	if current != target:
		frappe.db.set_value("Logbook", job, "status", target)

	# Stamp the Date Finished the first time the job reaches the fully-finished state.
	if target == FINISHED:
		_set_date_if_empty(job, "finish_date", event_date or today())


def work_order_on_update(doc, method=None):
	"""Re-evaluate the job whenever the Work Order changes (status reaching Completed)."""
	if doc.get("job_number"):
		sync_job_status(doc.job_number)


def _stamp_wip_receipt(se):
	"""When raw material is moved into the Work Order's WIP warehouse, record the
	Date Item Received on the job (the 'Material Transfer for Manufacture' step)."""
	if not se.get("work_order"):
		return
	wo = frappe.db.get_value(
		"Work Order", se.work_order, ["job_number", "wip_warehouse"], as_dict=True
	)
	if not wo or not wo.job_number or not wo.wip_warehouse:
		return
	if any(r.t_warehouse == wo.wip_warehouse for r in se.items):
		_set_date_if_empty(wo.job_number, "item_received_date", se.posting_date)


def _jobs_touched_by_stock_entry(se):
	"""Collect Logbook jobs whose manufacturing could be affected by this Stock Entry:
	its linked Work Order, plus any completed Work Order whose produced item moved here."""
	jobs = set()
	if se.get("work_order"):
		job = frappe.db.get_value("Work Order", se.work_order, "job_number")
		if job:
			jobs.add(job)
	for row in se.items:
		if not row.item_code:
			continue
		# a transfer landing the finished item somewhere may be the move into Finished Goods
		for wo in frappe.get_all(
			"Work Order",
			filters={"production_item": row.item_code, "docstatus": 1, "status": "Completed"},
			pluck="name",
		):
			job = frappe.db.get_value("Work Order", wo, "job_number")
			if job:
				jobs.add(job)
	return jobs


def stock_entry_on_submit(doc, method=None):
	_stamp_wip_receipt(doc)
	for job in _jobs_touched_by_stock_entry(doc):
		sync_job_status(job, event_date=doc.posting_date)


def stock_entry_on_cancel(doc, method=None):
	for job in _jobs_touched_by_stock_entry(doc):
		sync_job_status(job)


# --- Job # carry-over: Material Request -> Purchase Order ---

@frappe.whitelist()
def make_purchase_order(source_name, target_doc=None, args=None):
	"""Wraps ERPNext's "Create > Purchase Order" on a Material Request so the new draft already shows the Job #."""
	doc = _make_purchase_order(source_name, target_doc, args)
	job = frappe.db.get_value("Material Request", source_name, "job_number")
	if job and not doc.get("job_number"):
		doc.job_number = job
	return doc


def set_job_number_from_material_request(doc, method=None):
	"""Purchase Order validate: fill Job # from the Material Request(s) of its items when it is empty
	(covers POs mapped by other routes, e.g. Supplier Quotation, or created by script)."""
	if doc.get("job_number"):
		return
	mrs = {d.material_request for d in doc.items if d.get("material_request")}
	if not mrs:
		return
	jobs = {j for j in frappe.get_all("Material Request", filters={"name": ["in", list(mrs)]}, pluck="job_number") if j}
	if len(jobs) == 1:  # items from MRs of different jobs: leave blank rather than guess
		doc.job_number = jobs.pop()
