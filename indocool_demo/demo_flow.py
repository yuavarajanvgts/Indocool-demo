"""Run ONE complete SOP 1 job end-to-end: WIP -> Completed.

Exercises every branch of the General Manufacturing flow for the steel-work
radiator (S-2769-135, BOM-S-2769-135-001):

  1-3  Logbook job number (status WIP)          [Office Admin]
  4    Office Work Order (submit)               [Customer Support]
  5    (print = distribute)
  6    Engineering Package: pick list + drawing  [Engineering]  -> released
  7    Production Work Order (submit)            [PPC]
  9    Check availability in section warehouses  [Section Head]  -> short
  11-14 Short in main store (S-312) -> MR Procurement -> PO -> Purchase Receipt
  10   MR Stock Transfer main -> section stores  [Section Head]
  13   Production Manager approves every MR      [Production Manager]
  15   Carry out mfg: transfer to WIP -> Job Cards -> Manufacture -> FG
  16-17 Collect & complete job                   -> status Complete

Run:  bench --site indocool.demo execute indocool_demo.demo_flow.run
"""
import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_to_date, now_datetime, today

from indocool_demo import api, demo_data

FG = "S-2769-135"
BOM = "BOM-S-2769-135-001"

# opening stock in the MAIN store (existing company inventory before the job).
# S-312 is deliberately omitted -> forces the procurement branch (steps 11-14).
MAIN_STOCK = {"S-3363": 10, "S-3361": 10, "S-575": 10, "S-482": 5, "S-544": 5, "S-465": 5}
PROCURE_ITEM = "S-312"
PROCURE_QTY = 10
APP_ROLES = ["Customer Support", "Office Admin", "Production Manager", "PPC", "Section Head", "Engineering", "Warehouse", "Procurement"]


# Transactional doctypes created by the flow, in safe teardown order
# (consuming / dependent documents first, Logbook last).
FLOW_DOCTYPES = ["Job Card", "Stock Entry", "Purchase Receipt", "Purchase Order",
	"Material Request", "Work Order", "Engineering Package", "Office Work Order", "Logbook"]
# Ledger / valuation artifacts to scrub so the stock ledger returns to empty.
LEDGER_DOCTYPES = ["Stock Ledger Entry", "Bin", "Stock Reservation Entry",
	"Serial and Batch Bundle", "Repost Item Valuation", "GL Entry", "Payment Ledger Entry"]


def teardown():
	"""Remove every transactional document created by run() and reset the stock
	ledger to its initial (empty) state. Masters are left untouched.

	Run:  bench --site indocool.demo execute indocool_demo.demo_flow.teardown
	"""
	for dt in FLOW_DOCTYPES:
		for name in frappe.get_all(dt, pluck="name"):
			doc = frappe.get_doc(dt, name)
			if doc.docstatus == 1:
				try:
					doc.cancel()
				except Exception as e:
					print(f"  cancel {dt} {name}: {e}")
			frappe.delete_doc(dt, name, force=1, ignore_permissions=True, delete_permanently=True)
			print(f"  removed {dt} {name}")
	# scrub any residual ledger / valuation rows left by the removed vouchers
	for dt in LEDGER_DOCTYPES:
		if frappe.db.exists("DocType", dt):
			n = frappe.db.count(dt)
			if n:
				frappe.db.delete(dt)
				print(f"  cleared {n} {dt}")
	frappe.db.commit()
	print("Demo flow documents removed; stock ledger reset to empty. Masters kept.")


def run():
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	abbr = frappe.db.get_value("Company", company, "abbr")
	main = f"Stores - {abbr}"
	wip = f"Work In Progress - {abbr}"
	fg_wh = f"Finished Goods - {abbr}"

	# masters must be present
	if not frappe.db.exists("BOM", BOM):
		demo_data.load()

	_ensure_admin_roles()
	_opening_stock(company, main)

	# ---- 1-3  Logbook (WIP) ----
	lb = frappe.new_doc("Logbook")
	lb.update({"customer": "ISC STOCK BGR", "job_type": "General Manufacturing", "job_status": "WIP",
		"requested_by": "Via WhatsApp", "description": "1x Ea Fabricate Steel Work for Removable Tube Radiator suit Komatsu D85ESS",
		"equipment": "Dozer", "make": "Komatsu", "model": "D85ESS-2", "isc_part_no": "61181B", "stock_code": FG})
	lb.insert(ignore_permissions=True)
	job = lb.name
	print(f"[1-3] Logbook job {job} created (status WIP)")

	# ---- 4  Office Work Order (submit) ----
	owo_name = api.create_office_wo(job)
	owo = frappe.get_doc("Office Work Order", owo_name)
	owo.update({"order_description": "Fabrication", "delivery_required": "Limit",
		"delivery_limit_date": add_to_date(today(), days=21), "paint_colour": "as per eng's design",
		"final_packaging_type": "Plywood box", "engineering_instruction": "Please issue drawing to production team",
		"production_instruction": "Process this job as per scope of supply and eng's design"})
	owo.save(ignore_permissions=True)
	owo.submit()
	print(f"[4]   Office Work Order {owo.name} submitted")

	# ---- 6  Engineering Package: pick list from BOM + a drawing -> released ----
	ep = frappe.new_doc("Engineering Package")
	ep.job = job
	ep.item = FG
	ep.bom = BOM
	bom_doc = frappe.get_doc("BOM", BOM)
	for i in bom_doc.items:
		ep.append("pick_list", {"item_code": i.item_code, "description": i.item_name, "qty": i.qty,
			"uom": i.uom, "section_warehouse": i.source_warehouse})
	ep.append("drawings", {"drawing_no": "GA-18882-01", "description": "Steel Work Radiator - General Arrangement"})
	ep.insert(ignore_permissions=True)
	ep.submit()
	print(f"[6]   Engineering Package {ep.name} released ({len(ep.pick_list)} pick-list items)")

	# ---- 7  Production Work Order (submit) ----
	wo = frappe.new_doc("Work Order")
	wo.update({"production_item": FG, "bom_no": BOM, "qty": 1, "company": company,
		"wip_warehouse": wip, "fg_warehouse": fg_wh, "transfer_material_against": "Work Order",
		"use_multi_level_bom": 0, "job_number": job, "office_work_order": owo.name,
		"dispatch_date_required": add_to_date(today(), days=21), "special_instruction": "Fabricate 1 x EA steel work radiator as per engineering design"})
	wo.set_work_order_operations()
	wo.insert(ignore_permissions=True)
	wo.submit()
	print(f"[7]   Production Work Order {wo.name} submitted (qty {wo.qty})")

	# ---- 9  Availability check: section stores are empty -> everything short ----
	ep.reload()
	ok = ep.check_availability()
	print(f"[9]   Pick-list availability in section stores: {'all available' if ok else 'SHORT (need transfer / procurement)'}")

	# ---- 11-14  Procurement branch for S-312 (not in main store) ----
	mr_proc = _material_request(company, job, "Purchase", "Procurement",
		[{"item_code": PROCURE_ITEM, "qty": PROCURE_QTY, "warehouse": main}])
	_approve(mr_proc)
	print(f"[11-13] Procurement MR {mr_proc.name} approved by Production Manager")
	po = _purchase_order(mr_proc.name, "Mitra Fastener Nusantara, PT")
	pr = _purchase_receipt(po.name)
	print(f"[14]  Purchase Order {po.name} -> Purchase Receipt {pr.name} ({PROCURE_QTY} x {PROCURE_ITEM} into {main})")

	# ---- 10 & 13  Stock-transfer MR main -> section stores, approved, executed ----
	transfer_items = [{"item_code": i.item_code, "qty": i.qty, "from_warehouse": main,
		"warehouse": i.source_warehouse} for i in bom_doc.items]
	mr_tr = _material_request(company, job, "Material Transfer", "Stock Transfer", transfer_items)
	_approve(mr_tr)
	se_tr = _transfer_stock(mr_tr.name)
	print(f"[10/13] Transfer MR {mr_tr.name} approved -> Stock Entry {se_tr.name} (main -> section stores)")

	# ---- 15  Carry out manufacturing ----
	se_wip = _wo_stock_entry(wo.name, "Material Transfer for Manufacture")
	print(f"[15a] Material transferred to WIP: Stock Entry {se_wip.name}")
	n = _complete_job_cards(wo.name)
	print(f"[15b] {n} Job Card(s) completed (shop-floor operations)")
	se_mfg = _wo_stock_entry(wo.name, "Manufacture")
	wo.reload()
	print(f"[15c] Manufactured: Stock Entry {se_mfg.name} -> WO status '{wo.status}', produced {wo.produced_qty}")

	# ---- 16-17  Collect & complete ----
	result = api.complete_job(job)
	lb.reload()
	print(f"[16-17] complete_job -> Logbook {job} status = '{lb.job_status}' ({result})")

	frappe.db.commit()
	print("\n==================  FLOW COMPLETE  ==================")
	print(f"Job {job}:  WIP  ->  Completed")
	print(f"  Office WO ............ {owo.name}")
	print(f"  Engineering Package .. {ep.name}")
	print(f"  Production WO ........ {wo.name}  ({wo.status})")
	print(f"  Procurement MR ....... {mr_proc.name}  ->  PO {po.name}  ->  PR {pr.name}")
	print(f"  Transfer MR .......... {mr_tr.name}  ->  SE {se_tr.name}")
	print(f"  Manufacture .......... {se_mfg.name}")
	print("====================================================")
	return job


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _ensure_admin_roles():
	user = frappe.get_doc("User", "Administrator")
	have = {r.role for r in user.roles}
	for r in APP_ROLES:
		if r not in have and frappe.db.exists("Role", r):
			user.append("roles", {"role": r})
	user.save(ignore_permissions=True)


def _opening_stock(company, main):
	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Material Receipt"
	se.company = company
	for code, qty in MAIN_STOCK.items():
		rate = frappe.db.get_value("Item", code, "valuation_rate") or 1
		se.append("items", {"item_code": code, "qty": qty, "t_warehouse": main, "basic_rate": rate})
	se.insert(ignore_permissions=True)
	se.submit()


def _material_request(company, job, mr_type, reason, items):
	mr = frappe.new_doc("Material Request")
	mr.material_request_type = mr_type
	mr.company = company
	mr.job_number = job
	mr.mr_reason = reason
	mr.transaction_date = today()
	mr.schedule_date = today()
	for it in items:
		it = dict(it)
		it["schedule_date"] = today()
		mr.append("items", it)
	mr.insert(ignore_permissions=True)
	return mr


def _approve(mr):
	"""Section Head requests approval; Production Manager approves (workflow)."""
	apply_workflow(mr, "Request Approval")
	mr.reload()
	apply_workflow(mr, "Approve")
	mr.reload()


def _purchase_order(mr_name, supplier):
	from erpnext.stock.doctype.material_request.material_request import make_purchase_order
	po = make_purchase_order(mr_name)
	if isinstance(po, dict):
		po = frappe.get_doc(po)
	po.supplier = supplier
	po.schedule_date = today()
	for it in po.items:
		if not it.rate:
			it.rate = frappe.db.get_value("Item", it.item_code, "valuation_rate") or 1
		it.schedule_date = today()
	po.insert(ignore_permissions=True)
	po.submit()
	return po


def _purchase_receipt(po_name):
	from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
	pr = make_purchase_receipt(po_name)
	if isinstance(pr, dict):
		pr = frappe.get_doc(pr)
	pr.insert(ignore_permissions=True)
	pr.submit()
	return pr


def _transfer_stock(mr_name):
	from erpnext.stock.doctype.material_request.material_request import make_stock_entry
	se = make_stock_entry(mr_name)
	if isinstance(se, dict):
		se = frappe.get_doc(se)
	se.insert(ignore_permissions=True)
	se.submit()
	return se


def _wo_stock_entry(wo_name, purpose):
	from erpnext.manufacturing.doctype.work_order.work_order import make_stock_entry
	se = make_stock_entry(wo_name, purpose, qty=1)
	if isinstance(se, dict):
		se = frappe.get_doc(se)
	se.insert(ignore_permissions=True)
	se.submit()
	return se


def _complete_job_cards(wo_name):
	cards = frappe.get_all("Job Card", filters={"work_order": wo_name}, order_by="sequence_id asc, idx asc", pluck="name")
	for name in cards:
		jc = frappe.get_doc("Job Card", name)
		qty = jc.for_quantity or 1
		start = now_datetime()
		jc.append("time_logs", {"from_time": start, "to_time": add_to_date(start, minutes=jc.total_time_in_mins or 60),
			"completed_qty": qty})
		jc.save(ignore_permissions=True)
		jc.submit()
	return len(cards)
