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
import math

import frappe
from frappe.model.workflow import apply_workflow
from frappe.utils import add_to_date, flt, get_datetime, today

from indocool_demo import api, demo_data

FG = "S-2769-135"


def _default_bom(item):
	"""Resolve the finished item's active/default BOM at runtime (its name is
	auto-generated and increments, so it must never be hard-coded)."""
	return (frappe.db.get_value("BOM", {"item": item, "is_active": 1, "is_default": 1}, "name")
		or frappe.db.get_value("BOM", {"item": item, "is_active": 1}, "name"))


def _customer(name):
	"""Resolve a customer by its name to the actual record id (CUS-####). The specs
	carry the readable name; the record is named by series."""
	return frappe.db.get_value("Customer", {"customer_name": name}, "name") or name

APP_ROLES = ["Customer Support", "Office Admin", "Production Manager", "PPC", "Section Head", "Engineering", "Warehouse", "Procurement"]

# Each spec builds ONE complete end-to-end job (Logbook -> Office WO -> Engineering
# Package -> Work Order -> MRs/PO/PR -> manufacture -> Finished). Opening stock is
# derived from the BOM automatically; `procure_item`, if set, is deliberately left
# OUT of opening stock so the procurement branch (MR Purchase -> PO -> PR) runs.
JOB_SPECS = [
	{"fg": "S-2769-135", "customer": "ISC STOCK BGR", "qty": 1,
	 "equipment": "Dozer", "make": "Komatsu", "model": "D85ESS-2", "isc_part_no": "61181B",
	 "description": "1x Ea Fabricate Steel Work for Removable Tube Radiator suit Komatsu D85ESS",
	 "order_description": "Fabrication", "drawing_no": "GA-18882-01",
	 "drawing_desc": "Steel Work Radiator - General Arrangement",
	 "procure_item": "S-312", "supplier": "Mitra Fastener Nusantara, PT"},
	{"fg": "FG-RTRAD-PC800", "customer": "United Tractors, PT", "qty": 1,
	 "equipment": "Excavator", "make": "Komatsu", "model": "PC800-8", "isc_part_no": "20Y-03-42121",
	 "description": "1x Recore Radiator Assembly suit Komatsu PC800-8",
	 "order_description": "Recore / Re-tube", "drawing_no": "GA-20Y-RAD-01",
	 "drawing_desc": "Radiator Assembly PC800 - General Arrangement",
	 "procure_item": "RM-CUT-19", "supplier": "Indah Logam Copper & Brass, PT"},
	{"fg": "FG-OILCLR-D375", "customer": "Pamapersada Nusantara, PT", "qty": 1,
	 "equipment": "Dozer", "make": "Komatsu", "model": "D375A-5", "isc_part_no": "17A-03-11320",
	 "description": "1x Recondition Oil Cooler Assembly suit Komatsu D375A-5",
	 "order_description": "Recondition", "drawing_no": "GA-17A-OC-01",
	 "drawing_desc": "Oil Cooler Assembly D375 - General Arrangement",
	 "procure_item": None, "supplier": None},
	{"fg": "FG-INTCLR-PC200", "customer": "Trakindo Utama, PT", "qty": 1,
	 "equipment": "Excavator", "make": "Komatsu", "model": "PC200-8", "isc_part_no": "6754-61-2110",
	 "description": "1x Recore Intercooler Core Assembly suit Komatsu PC200-8",
	 "order_description": "Recore / Re-tube", "drawing_no": "GA-67-IC-01",
	 "drawing_desc": "Intercooler Core PC200 - General Arrangement",
	 "procure_item": None, "supplier": None},
	{"fg": "FG-FTANK-HD785", "customer": "Bukit Makmur Mandiri Utama, PT", "qty": 1,
	 "equipment": "Dump Truck", "make": "Komatsu", "model": "HD785-7", "isc_part_no": "561-04-81110",
	 "description": "1x Fabricate Fuel Tank Assembly suit Komatsu HD785-7",
	 "order_description": "Fabrication", "drawing_no": "GA-56-FT-01",
	 "drawing_desc": "Fuel Tank Assembly HD785 - General Arrangement",
	 "procure_item": None, "supplier": None},
	{"fg": "FG-RTRAD-PC800", "customer": "Pamapersada Nusantara, PT", "qty": 1,
	 "equipment": "Excavator", "make": "Komatsu", "model": "PC800-8", "isc_part_no": "20Y-03-42121",
	 "description": "1x Recore Radiator Assembly suit Komatsu PC800-8",
	 "order_description": "Recore / Re-tube", "drawing_no": "GA-20Y-RAD-01",
	 "drawing_desc": "Radiator Assembly PC800 - General Arrangement",
	 "procure_item": None, "supplier": None},
	{"fg": "S-2769-135", "customer": "United Tractors, PT", "qty": 1,
	 "equipment": "Dozer", "make": "Komatsu", "model": "D85ESS-2", "isc_part_no": "61181B",
	 "description": "1x Ea Fabricate Steel Work for Removable Tube Radiator suit Komatsu D85ESS",
	 "order_description": "Fabrication", "drawing_no": "GA-18882-01",
	 "drawing_desc": "Steel Work Radiator - General Arrangement",
	 "procure_item": None, "supplier": None},
	{"fg": "FG-OILCLR-D375", "customer": "Trakindo Utama, PT", "qty": 1,
	 "equipment": "Dozer", "make": "Komatsu", "model": "D375A-5", "isc_part_no": "17A-03-11320",
	 "description": "1x Recondition Oil Cooler Assembly suit Komatsu D375A-5",
	 "order_description": "Recondition", "drawing_no": "GA-17A-OC-01",
	 "drawing_desc": "Oil Cooler Assembly D375 - General Arrangement",
	 "procure_item": None, "supplier": None},
	{"fg": "FG-INTCLR-PC200", "customer": "ISC STOCK BGR", "qty": 1,
	 "equipment": "Excavator", "make": "Komatsu", "model": "PC200-8", "isc_part_no": "6754-61-2110",
	 "description": "1x ISC Stock - Intercooler Core Assembly suit Komatsu PC200-8",
	 "order_description": "Fabrication", "drawing_no": "GA-67-IC-01",
	 "drawing_desc": "Intercooler Core PC200 - General Arrangement",
	 "procure_item": None, "supplier": None},
	{"fg": "FG-FTANK-HD785", "customer": "Trakindo Utama, PT", "qty": 1,
	 "equipment": "Dump Truck", "make": "Komatsu", "model": "HD785-7", "isc_part_no": "561-04-81110",
	 "description": "1x Fabricate Fuel Tank Assembly suit Komatsu HD785-7",
	 "order_description": "Fabrication", "drawing_no": "GA-56-FT-01",
	 "drawing_desc": "Fuel Tank Assembly HD785 - General Arrangement",
	 "procure_item": None, "supplier": None},
]


# Transactional doctypes created by the flow, in safe teardown order
# (consuming / dependent documents first, Logbook last).
FLOW_DOCTYPES = ["Daily Time Sheet", "Job Summary", "Blue Sheet", "Job Card", "Stock Entry",
	"Purchase Receipt", "Purchase Order", "Material Request", "Work Order",
	"Engineering Package", "Office Work Order", "Logbook"]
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


def seed_full(n=None):
	"""Build a few COMPLETE end-to-end jobs (one per JOB_SPECS entry) from a clean
	slate. `n` limits how many (default: all specs that have a BOM).

	Run:  bench --site indocool.demo execute indocool_demo.demo_flow.seed_full
	      bench --site indocool.demo execute indocool_demo.demo_flow.seed_full --kwargs "{'n': 2}"
	"""
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	abbr = frappe.db.get_value("Company", company, "abbr")

	# masters must be present
	if not _default_bom(JOB_SPECS[0]["fg"]):
		demo_data.load()
	_ensure_admin_roles()

	specs = [s for s in JOB_SPECS if _default_bom(s["fg"])]
	if n:
		specs = specs[:n]

	teardown()
	built = []
	for spec in specs:
		built.append(run_job(spec, company, abbr))

	print("\n##################  ALL JOBS COMPLETE  ##################")
	for b in built:
		print(f"  {b['job']:6} {b['fg']:16} {b['customer']:28} -> {b['status']}")
	print("#########################################################")
	return built


def run():
	"""Build the single canonical S-2769-135 end-to-end job (clean slate)."""
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	abbr = frappe.db.get_value("Company", company, "abbr")
	if not _default_bom(JOB_SPECS[0]["fg"]):
		demo_data.load()
	_ensure_admin_roles()
	return run_job(JOB_SPECS[0], company, abbr)


def run_job(spec, company, abbr):
	"""Build ONE complete end-to-end job for the given spec and return a summary dict.
	Opening stock is derived from the BOM; the spec's `procure_item` (if any) is left
	out of opening stock so the procurement branch runs for it."""
	main = f"Stores - {abbr}"
	wip = f"Work In Progress - {abbr}"
	fg_wh = f"Finished Goods - {abbr}"

	FG = spec["fg"]
	BOM = _default_bom(FG)
	if not BOM:
		frappe.throw(f"No active BOM found for {FG}; run demo_data.load() first")
	bom_doc = frappe.get_doc("BOM", BOM)
	qty = spec.get("qty", 1)
	procure_item = spec.get("procure_item")

	print(f"\n========== JOB: {FG} for {spec['customer']} (BOM {BOM}) ==========")

	# ---- opening stock in main store for every component EXCEPT the procure_item ----
	_opening_stock_from_bom(company, main, bom_doc, qty, skip=procure_item)

	# ---- 1-3  Logbook (WIP) ----
	lb = frappe.new_doc("Logbook")
	lb.update({"customer": _customer(spec["customer"]), "job_type": "General Manufacturing", "status": "WIP",
		"requested_by": "Via WhatsApp", "description": spec["description"],
		"equipment": spec.get("equipment"), "make": spec.get("make"), "model": spec.get("model"),
		"isc_part_no": spec.get("isc_part_no"), "stock_code": FG})
	lb.insert(ignore_permissions=True)
	job = lb.name
	print(f"[1-3] Logbook job {job} created (status WIP)")

	# ---- 4  Office Work Order (submit) ----
	owo_name = api.create_office_wo(job)
	owo = frappe.get_doc("Office Work Order", owo_name)
	# customer_number = the Logbook's customer id (CUS-####); customer_name = that customer's
	# name. On the form these are filled by the Job field's client script; replicate it here so
	# the demo record is complete.
	cust = frappe.db.get_value("Logbook", job, "customer")
	owo.update({"order_description": spec.get("order_description", "Fabrication"), "delivery_required": "Limit",
		"delivery_limit_date": add_to_date(today(), days=21), "paint_colour": "as per eng's design",
		"final_packaging_type": "Plywood box", "engineering_instruction": "Please issue drawing to production team",
		"production_instruction": "Process this job as per scope of supply and eng's design",
		"customer_number": cust,
		"customer_name": frappe.db.get_value("Customer", cust, "customer_name") or cust})
	owo.save(ignore_permissions=True)
	owo.submit()
	print(f"[4]   Office Work Order {owo.name} submitted")

	# ---- 6  Engineering Package: pick list from BOM + a drawing -> released ----
	ep = frappe.new_doc("Engineering Package")
	ep.job = job
	ep.item = FG
	ep.bom = BOM
	for i in bom_doc.items:
		ep.append("pick_list", {"item_code": i.item_code, "description": i.item_name, "qty": i.qty,
			"uom": i.uom, "section_warehouse": i.source_warehouse})
	ep.append("drawings", {"drawing_no": spec.get("drawing_no", "GA-00000-01"),
		"description": spec.get("drawing_desc", "General Arrangement")})
	ep.insert(ignore_permissions=True)
	ep.submit()
	print(f"[6]   Engineering Package {ep.name} released ({len(ep.pick_list)} pick-list items)")

	# ---- 7  Production Work Order (submit) ----
	wo = frappe.new_doc("Work Order")
	wo.update({"production_item": FG, "bom_no": BOM, "qty": qty, "company": company,
		"wip_warehouse": wip, "fg_warehouse": fg_wh, "transfer_material_against": "Work Order",
		"use_multi_level_bom": 0, "job_number": job, "office_work_order": owo.name,
		"special_instruction": f"Produce {qty} x EA {FG} as per engineering design"})
	wo.set_work_order_operations()
	# Labour is costed via the Daily Time Sheet, not rolled into the manufactured stock
	# value, so keep the Work Order operations' rate at 0 (the BOM keeps its rate for the
	# time card). This also avoids an operating-cost GL line the demo CoA isn't set up for.
	for o in wo.operations:
		o.hour_rate = 0
	wo.insert(ignore_permissions=True)
	wo.submit()
	print(f"[7]   Production Work Order {wo.name} submitted (qty {wo.qty})")

	# ---- 9  Availability check ----
	ep.reload()
	ok = ep.check_availability()
	print(f"[9]   Pick-list availability in section stores: {'all available' if ok else 'SHORT (need transfer / procurement)'}")

	# ---- 11-14  Procurement branch (only if a procure_item was deliberately omitted) ----
	po = pr = mr_proc = None
	if procure_item:
		need = _component_qty(bom_doc, procure_item, qty)
		mr_proc = _material_request(company, job, "Purchase", "Procurement",
			[{"item_code": procure_item, "qty": need, "warehouse": main}])
		_approve(mr_proc)
		print(f"[11-13] Procurement MR {mr_proc.name} approved by Production Manager")
		po = _purchase_order(mr_proc.name, spec.get("supplier"))
		pr = _purchase_receipt(po.name)
		print(f"[14]  Purchase Order {po.name} -> Purchase Receipt {pr.name} ({need} x {procure_item} into {main})")

	# ---- 10 & 13  Stock-transfer MR main -> section stores, approved, executed ----
	# (only for components whose section warehouse differs from the main store; when
	# everything is stocked in the single main store there is nothing to transfer.)
	transfer_items = [{"item_code": i.item_code, "qty": i.qty * qty, "from_warehouse": main,
		"warehouse": i.source_warehouse} for i in bom_doc.items if i.source_warehouse and i.source_warehouse != main]
	mr_tr = se_tr = None
	if transfer_items:
		mr_tr = _material_request(company, job, "Material Transfer", "Stock Transfer", transfer_items)
		_approve(mr_tr)
		se_tr = _transfer_stock(mr_tr.name)
		print(f"[10/13] Transfer MR {mr_tr.name} approved -> Stock Entry {se_tr.name} (main -> section stores)")
	else:
		print("[10/13] No section transfer needed (all components sourced from the main store)")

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
	print(f"[16-17] complete_job -> Logbook {job} status = '{lb.status}' ({result})")

	# ---- 18  Labour time cards (Daily Time Sheet) ----
	dts = _seed_time_sheet(job, wo.name)
	print(f"[18]  Daily Time Sheet {dts} (labour logged per operation)")

	# ---- 18b  Blue Sheet (material cost sheet; feeds the Job Summary) ----
	bs = _seed_blue_sheet(job)
	print(f"[18b] Blue Sheet {bs} (material cost)")

	# ---- 19  Job Summary: Estimate + Final (costing) ----
	ejs, fjs = _seed_job_summaries(job)
	print(f"[19]  Job Summary {ejs} (Estimate) + {fjs} (Final)")

	frappe.db.commit()
	print("==================  FLOW COMPLETE  ==================")
	print(f"Job {job}:  WIP  ->  {lb.status}")
	print(f"  Office WO ............ {owo.name}")
	print(f"  Engineering Package .. {ep.name}")
	print(f"  Production WO ........ {wo.name}  ({wo.status})")
	if po:
		print(f"  Procurement MR ....... {mr_proc.name}  ->  PO {po.name}  ->  PR {pr.name}")
	if mr_tr:
		print(f"  Transfer MR .......... {mr_tr.name}  ->  SE {se_tr.name}")
	print(f"  Manufacture .......... {se_mfg.name}")
	print("====================================================")
	return {"job": job, "fg": FG, "customer": spec["customer"], "status": lb.status,
		"work_order": wo.name, "office_wo": owo.name}


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _seed_time_sheet(job, wo_name):
	"""Log shop-floor labour for the job as a Daily Time Sheet: one entry per Work
	Order operation. Each entry carries actual From/To times (the doctype computes
	minutes from them and mirrors them into the Job Card Time Logs); the operations
	are chained back-to-back through the workday starting at 08:00."""
	emp = frappe.get_all("Employee", {"status": "Active"}, pluck="name", limit=1)
	ops = frappe.get_all("Work Order Operation", {"parent": wo_name},
		["operation", "time_in_mins"], order_by="idx asc")
	if not (emp and ops):
		return None
	d = frappe.new_doc("Daily Time Sheet")
	d.date = today()
	d.employee = emp[0]
	cursor = get_datetime(f"{today()} 08:00:00")
	for o in ops:
		mins = max(15, int(round(flt(o.time_in_mins or 15) / 15.0)) * 15)
		start = cursor
		end = add_to_date(start, minutes=mins)
		d.append("entries", {"job": job, "operation": o.operation,
			"from_time": start, "to_time": end})
		cursor = end
	d.insert(ignore_permissions=True)
	d.submit()
	return d.name


def _seed_blue_sheet(job):
	"""Create the Blue Sheet (material cost sheet) for the job. Lines + costs are
	auto-populated from the job's pick list x item valuation on insert."""
	name = f"BS-{job}"
	if frappe.db.exists("Blue Sheet", name):
		return name
	bs = frappe.new_doc("Blue Sheet")
	bs.job = job
	bs.exchange_rate = 16000
	bs.insert(ignore_permissions=True)
	bs.submit()
	return bs.name


def _seed_job_summaries(job):
	"""Create the Estimate and Final Job Summary for the job (Final pulls labour from
	the time cards). Sell price is a ~1.6x markup on cost so the demo shows a profit."""
	# Freight / other costs are mandatory; Final runs a touch higher than the
	# Estimate so the cost-variance table shows real Over lines.
	COSTS = {"Estimate": {"freight": 250000, "other_cost": 150000},
		"Final": {"freight": 300000, "other_cost": 180000}}
	names = []
	for st in ("Estimate", "Final"):
		name = ("EJS-" if st == "Estimate" else "FJS-") + job
		if frappe.db.exists("Job Summary", name):
			names.append(name)
			continue
		js = frappe.new_doc("Job Summary")
		js.summary_type = st
		js.job = job
		js.freight = COSTS[st]["freight"]
		js.other_cost = COSTS[st]["other_cost"]
		js.sell_price = 0
		js.insert(ignore_permissions=True)
		js.sell_price = round(flt(js.total_cost) * 1.6, -3) or 1000000
		js.save(ignore_permissions=True)
		js.submit()
		names.append(js.name)
	return names[0], names[1]


def _ensure_admin_roles():
	user = frappe.get_doc("User", "Administrator")
	have = {r.role for r in user.roles}
	for r in APP_ROLES:
		if r not in have and frappe.db.exists("Role", r):
			user.append("roles", {"role": r})
	user.save(ignore_permissions=True)


def _component_qty(bom_doc, item_code, wo_qty):
	"""How much of a component the Work Order consumes (BOM per-unit qty x WO qty)."""
	per = sum(flt(i.qty) for i in bom_doc.items if i.item_code == item_code)
	return math.ceil(per * wo_qty) or 1


def _opening_stock_from_bom(company, main, bom_doc, wo_qty, skip=None):
	"""Receive opening stock into the main store for every BOM component (with a small
	buffer) so the job can be fulfilled. `skip` leaves one item OUT, so the procurement
	branch has to buy it in."""
	se = frappe.new_doc("Stock Entry")
	se.stock_entry_type = "Material Receipt"
	se.company = company
	for i in bom_doc.items:
		if i.item_code == skip:
			continue
		need = _component_qty(bom_doc, i.item_code, wo_qty)
		rate = frappe.db.get_value("Item", i.item_code, "valuation_rate") or 1
		se.append("items", {"item_code": i.item_code, "qty": need + 2, "t_warehouse": main, "basic_rate": rate})
	if not se.items:
		return
	se.insert(ignore_permissions=True)
	se.submit()


def _material_request(company, job, mr_type, reason, items):
	mr = frappe.new_doc("Material Request")
	mr.material_request_type = mr_type
	mr.company = company
	mr.job_number = job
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
		# Status + quantity acknowledgement only — no fabricated time log. Clean employee
		# time logs are mirrored in later from the Daily Time Sheet (step 18).
		jc.custom_started = 1
		jc.custom_completed_qty = qty
		jc.save(ignore_permissions=True)
		jc.submit()
	return len(cards)
