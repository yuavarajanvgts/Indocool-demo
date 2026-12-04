"""Sample data from job 18882 (Komatsu D85ESS removable tube radiator steel work).
Run:  bench --site indocool_demo_local execute indocool_demo.demo_data.load
"""
import frappe

ITEMS = [  # code, name, rate (from Blue Sheet), section warehouse used in BOM
	("S-3363", "Filler Neck, Flange Type C/S Size: 5 mm x D84 mm suit Komatsu PC 800", 1000, "Welding Store"),
	("S-3361", "Block Mod Kit C/S Size: 20 mm Thick x D84 mm suit Komatsu D375A-5", 2000, "Welding Store"),
	("S-312", "M6 x 15 mm x 1.0 pitch Hexagonal Socket Head Bolt Electroplated", 2500, "Welding Store"),
	("S-575", "1/2 in NPT C/S Socket #3000 psi", 3300, "Welding Store"),
	("S-482", "Acrylic Grey Primer Sigmarine 28", 5421, "Painting Store"),
	("S-544", "Acrylic Thinner Sigma 21-06", 44355, "Painting Store"),
	("S-465", "Sigma Epoxy Thinner 91-92", 9700, "Painting Store"),
]
BOM_QTY = {"S-3363": 1, "S-3361": 1, "S-312": 6, "S-575": 1, "S-482": 0.75, "S-544": 0.5, "S-465": 0.75}
FG = "S-2769-135"


def load():
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	abbr = frappe.db.get_value("Company", company, "abbr")
	main = f"Stores - {abbr}"
	parent = f"All Warehouses - {abbr}"

	for g in ["Raw Material", "Products"]:
		if not frappe.db.exists("Item Group", g):
			frappe.get_doc({"doctype": "Item Group", "item_group_name": g, "parent_item_group": "All Item Groups"}).insert()

	for w in ["Welding Store", "Machining Store", "Painting Store", "Bending Store"]:
		if not frappe.db.exists("Warehouse", f"{w} - {abbr}"):
			frappe.get_doc({"doctype": "Warehouse", "warehouse_name": w, "parent_warehouse": parent, "company": company}).insert()

	for code, name, rate, _wh in ITEMS:
		_item(code, name, rate, "Raw Material")
	_item(FG, "ISC Stock - Steel Work Radiator (Komatsu D85ESS-2)", 0, "Products")

	for w in ["Welding", "Painting", "Bending"]:
		if not frappe.db.exists("Operation", w):
			frappe.get_doc({"doctype": "Operation", "name": w}).insert()
		if not frappe.db.exists("Workstation", w):
			frappe.get_doc({"doctype": "Workstation", "workstation_name": w, "hour_rate": 10000}).insert()

	if not frappe.db.exists("Customer", "ISC STOCK BGR"):
		frappe.get_doc({"doctype": "Customer", "customer_name": "ISC STOCK BGR", "customer_group": "Commercial",
			"territory": "Rest Of The World", "customer_type": "Company"}).insert()

	# opening stock in MAIN warehouse. S-312 deliberately 0 -> triggers procurement path (step 14)
	stock = {"S-3363": 10, "S-3361": 10, "S-575": 10, "S-482": 20, "S-544": 20, "S-465": 20}
	if not frappe.db.get_value("Bin", {"item_code": "S-3363", "warehouse": main}, "actual_qty"):
		se = frappe.new_doc("Stock Entry")
		se.stock_entry_type = "Material Receipt"
		se.company = company
		for code, qty in stock.items():
			rate = next(r for c, _n, r, _w in ITEMS if c == code)
			se.append("items", {"item_code": code, "qty": qty, "t_warehouse": main, "basic_rate": rate})
		se.insert()
		se.submit()

	if not frappe.db.exists("BOM", {"item": FG, "is_active": 1}):
		bom = frappe.new_doc("BOM")
		bom.item = FG
		bom.quantity = 1
		bom.company = company
		bom.with_operations = 1
		bom.transfer_material_against = "Work Order"
		for code, _n, _r, wh in ITEMS:
			bom.append("items", {"item_code": code, "qty": BOM_QTY[code], "source_warehouse": f"{wh} - {abbr}"})
		for op, mins in [("Bending", 60), ("Welding", 120), ("Painting", 90)]:
			bom.append("operations", {"operation": op, "workstation": op, "time_in_mins": mins})
		bom.insert()
		bom.submit()

	if not frappe.db.exists("Logbook", "18882"):
		lb = frappe.new_doc("Logbook")
		lb.name = "18882"
		lb.update({"customer": "ISC STOCK BGR", "job_type": "General Manufacturing", "job_status": "WIP", "requested_by": "WhatsApp",
			"description": "1x Ea Fabricate Steel Work for Removable Tube Radiator suit Komatsu D85ESS", "equipment": "Dozer",
			"make": "Komatsu", "model": "D85ESS-2", "isc_part_no": "61181B", "stock_code": FG})
		frappe.flags.in_import = True
		try:
			lb.insert()
		finally:
			frappe.flags.in_import = False
	_more_logbooks()
	_office_wo("18882", company)
	_eng_package("18882", company, abbr)
	_transfer_mr("18882", company, abbr, main)
	_work_order("18882", company, abbr)
	_procurement("18882", company, abbr)
	_match_forms("18882")
	_fill_work_order("18882")
	_sync_logbook_series()
	frappe.db.commit()


EXTRA_JOBS = [  # name, job_type, status, requested_by, description, equipment, make, model, part no
	("18883", "Tube Manufacturing", "Quoted", "Email", "50x Ea Radiator Tubes 12 mm x 450 mm", "Excavator", "Caterpillar", "336D", "TB-2201"),
	("18884", "Supply", "Current", "Phone", "2x Ea Radiator Cap 16 psi", "Dump Truck", "Komatsu", "HD785-7", "RC-0160"),
	("18885", "Service & Repair", "WIP", "WhatsApp", "Repair leaking core and re-seal tanks", "Loader", "Komatsu", "WA470-6", "RP-4470"),
	("18886", "General Manufacturing", "Waiting Payment", "Email", "Fabricate bracket set for fan guard", "Grader", "Caterpillar", "14M", "FG-1400"),
]


def _more_logbooks():
	for name, jt, st, rb, desc, eq, make, model, pn in EXTRA_JOBS:
		if frappe.db.exists("Logbook", name):
			continue
		lb = frappe.new_doc("Logbook")
		lb.name = name
		lb.update({"customer": "ISC STOCK BGR", "job_type": jt, "job_status": st, "requested_by": rb, "description": desc,
			"equipment": eq, "make": make, "model": model, "isc_part_no": pn})
		frappe.flags.in_import = True
		try:
			lb.insert()
		finally:
			frappe.flags.in_import = False


def _office_wo(job, company):
	if frappe.db.exists("Office Work Order", job):
		return
	doc = frappe.get_doc({"doctype": "Office Work Order", "job": job, "customer": "ISC STOCK BGR",
		"customer_po_number": "PO-ISC-0451", "location": "Bangalore", "sales_person": "Demo Sales",
		"wo_date": frappe.utils.today(), "wo_done_by": "Administrator", "od_fabrication": 1, "customer_number": "C-1163-00",
		"equipment": "Dozer", "make": "Komatsu", "model": "D85ESS-2", "isc_part_number": "61181B", "isc_stock_code": FG,
		"job_instruction": "Fabricate steel work for removable tube radiator suit Komatsu D85ESS",
		"engineering_instruction": "Prepare drawings and cut list as per ISC drawing 61181B",
		"production_instruction": "Bend, weld and paint as per BOM operations",
		"delivery_required": "Next Day", "term_of_payment": "30 days", "paint_colour": "Komatsu Yellow",
		"final_packaging_type": "Wooden crate", "final_transport_type": "Road", "delivery_point": "ISC Stock Bangalore"})
	doc.insert()
	doc.submit()


def _eng_package(job, company, abbr):
	if frappe.db.exists("Engineering Package", job):
		return
	doc = frappe.new_doc("Engineering Package")
	doc.update({"job": job, "customer": "ISC STOCK BGR", "item": FG,
		"bom": frappe.db.get_value("BOM", {"item": FG, "is_active": 1}), "notes": "Sample package released to PPC"})
	doc.append("drawings", {"drawing_no": "DWG-61181B-01", "description": "Radiator steel work - general assembly"})
	doc.append("drawings", {"drawing_no": "DWG-61181B-02", "description": "Filler neck and block mod kit details"})
	for code, name, _r, wh in ITEMS:
		doc.append("pick_list", {"item_code": code, "description": name, "qty": BOM_QTY[code],
			"uom": "Litre" if code in ("S-482", "S-544", "S-465") else "Nos", "section_warehouse": f"{wh} - {abbr}"})
	doc.insert()
	doc.submit()


def _transfer_mr(job, company, abbr, main):
	if frappe.db.exists("Material Request", {"job_number": job, "material_request_type": "Material Transfer"}):
		return
	today = frappe.utils.today()
	mr = frappe.new_doc("Material Request")
	mr.update({"material_request_type": "Material Transfer", "company": company, "job_number": job,
		"mr_reason": "Stock Transfer", "transaction_date": today, "schedule_date": today})
	for code, _n, _r, wh in ITEMS:
		if code == "S-312":
			continue  # no stock in main warehouse -> goes through procurement
		mr.append("items", {"item_code": code, "qty": BOM_QTY[code], "warehouse": f"{wh} - {abbr}",
			"from_warehouse": main, "schedule_date": today})
	mr.insert()
	_try_submit(mr)


def _work_order(job, company, abbr):
	if frappe.db.exists("Work Order", {"job_number": job}):
		return
	bom = frappe.db.get_value("BOM", {"item": FG, "is_active": 1})
	wo = frappe.new_doc("Work Order")
	wo.update({"production_item": FG, "bom_no": bom, "qty": 1, "company": company, "job_number": job,
		"office_work_order": job if frappe.db.exists("Office Work Order", job) else None,
		"fg_warehouse": f"Stores - {abbr}", "wip_warehouse": f"Work In Progress - {abbr}",
		"planned_start_date": frappe.utils.now_datetime(), "use_multi_level_bom": 0})
	wo.set_work_order_operations()
	wo.set_required_items()
	for op in wo.operations:
		op.workstation = op.workstation or op.operation
	wo.insert()
	wo.submit()  # creates Job Cards (one per operation)


def _procurement(job, company, abbr):
	"""S-312 has no stock: Material Request (Purchase) -> Purchase Order -> Purchase Receipt."""
	if not frappe.db.exists("Supplier", "Demo Fasteners Pvt Ltd"):
		frappe.get_doc({"doctype": "Supplier", "supplier_name": "Demo Fasteners Pvt Ltd", "supplier_group": "Hardware",
			"supplier_type": "Company"}).insert()
	today = frappe.utils.today()
	mr_name = frappe.db.get_value("Material Request", {"job_number": job, "material_request_type": "Purchase"})
	if not mr_name:
		mr = frappe.new_doc("Material Request")
		mr.update({"material_request_type": "Purchase", "company": company, "job_number": job, "mr_reason": "Procurement",
			"transaction_date": today, "schedule_date": today})
		mr.append("items", {"item_code": "S-312", "qty": 50, "warehouse": f"Welding Store - {abbr}", "schedule_date": today, "rate": 2500})
		mr.insert()
		_try_submit(mr)
		mr_name = mr.name
	if frappe.db.exists("Purchase Order", {"supplier": "Demo Fasteners Pvt Ltd", "docstatus": 1}):
		return
	po = frappe.new_doc("Purchase Order")
	po.update({"supplier": "Demo Fasteners Pvt Ltd", "company": company, "transaction_date": today, "schedule_date": today})
	po.append("items", {"item_code": "S-312", "qty": 50, "rate": 2500, "warehouse": f"Welding Store - {abbr}", "schedule_date": today,
		"material_request": mr_name if frappe.db.get_value("Material Request", mr_name, "docstatus") == 1 else None,
		"material_request_item": frappe.db.get_value("Material Request Item", {"parent": mr_name}, "name")
			if frappe.db.get_value("Material Request", mr_name, "docstatus") == 1 else None})
	po.insert()
	po.submit()
	from erpnext.buying.doctype.purchase_order.purchase_order import make_purchase_receipt
	pr = make_purchase_receipt(po.name)
	pr.insert()
	pr.submit()


WORK_LINES = ["Plasma cutting tube sheet", "Plasma cutting bracket support top + btm tank", "Flame cutting bracket block top tank",
	"Shearing plate 5 mm tank + end tank + S/M", "Bending tank + S/M", "Shearing deflection plate top + btm tank",
	"Cutting disc deflection plate btm tank", "Cutting dropsaw pipe 2in + plate bar 38 x 12", "Plasma cutting tank hole in/out pipe",
	"Welding baling pipe in/out pipe 2in", "Weld baling pipe in/out pipe 2in + overflow round bar 12 mm", "Milling bracket block + drill + tap",
	"Drill bracket support btm tank", "Drill S/M", "Cut tube sheet + ITS bar", "Bending lifting + bracket support btm tank",
	"Welding tank to end tank", "Welding top tank to deflection plate", "Welding tube sheet", "Welding in pipe + bracket support"]

def _match_forms(job):
	"""Fill the ISC-form specific fields for job 18882 using the values on the sample PDFs (Indocool_information/Manufacturing Job)."""
	today = frappe.utils.today()
	# Office Work Order (already submitted -> write directly)
	if frappe.db.exists("Office Work Order", job):
		frappe.db.set_value("Office Work Order", job, {"customer_number": "C-1163-00", "od_fabrication": 1, "location": "Stock Bogor",
			"wo_date": "2026-11-05", "delivery_required": "Limit", "term_of_payment": "N/A", "paint_colour": "as per eng's design",
			"final_packaging_type": "Plywood box", "final_transport_type": "N/A", "delivery_point": "N/A", "sales_person": "N/A",
			"customer_po_number": "N/A", "job_instruction": "1x ea - ISC Stock - Steel Work Radiator",
			"engineering_instruction": "Please issue drawing to production team",
			"production_instruction": "Please process this job as per scope of supply and as per eng's design"}, update_modified=False)
	# Engineering Package -> Pick List form
	if frappe.db.exists("Engineering Package", job):
		frappe.db.set_value("Engineering Package", job, {"branch_location": "Bogor", "attention": "Procurement"}, update_modified=False)
		for r in frappe.get_all("Engineering Package Pick Item", {"parent": job}, ["name"]):
			frappe.db.set_value("Engineering Package Pick Item", r.name, {"date_required": "2026-11-06", "section_head": "Mukti"}, update_modified=False)
	# Material Requests -> MR sheet
	for m in frappe.get_all("Material Request", {"job_number": job}, pluck="name"):
		frappe.db.set_value("Material Request", m, {"mr_department": "Workshop/Production", "mr_allocation": "JN", "mr_branch_location": "Bogor",
			"mr_description": "Steel work radiator Komatsu D85ESS"}, update_modified=False)
	if not frappe.db.exists("Raw Material List", job):
		d = frappe.get_doc({"doctype": "Raw Material List", "job": job})
		for i, (code, cut, dt) in enumerate([("S-482", 0.75, "2026-11-23"), ("S-544", 0.25, None), ("S-465", 0.75, None), ("S-544", 0.25, "2026-11-23")], 1):
			d.append("items", {"line_item": i, "part_no": code, "cut_size": cut, "uom": "Litre", "date": dt})
		d.insert()


def _fill_work_order(job):
	"""ISC 'Work Order - By Production' values for the job, on ERPNext's Work Order (values from Work Order Production.pdf)."""
	wo = frappe.db.get_value("Work Order", {"job_number": job})
	if not wo or frappe.db.get_value("Work Order", wo, "wo_date"):
		return
	frappe.db.set_value("Work Order", wo, {
		"wo_date": "2026-11-06", "wo_done_by": "Administrator", "wo_customer": "ISC STOCK BGR", "dispatch_date_required": "2026-11-27",
		"wo_item_description": "FABRICATION STEEL WORK", "wo_equipment": "DOZER", "wo_make": "KOMATSU", "wo_model": "D85ESS",
		"isc_part_number": f"61181B/{FG}", "wo_revision": 0, "wo_sales_person": "-", "cust_contact_name": "-",
		"reason_for_release": "WO FROM CUSTOMER SUPPORT", "wo_paint_colour": "N/A", "direct_purchase_from": "N/A", "po_out_to_suppliers": "N/A",
		"wo_final_packaging": "PLYWOOD BOX", "wo_final_transport": "N/A", "availability_required": "Limit", "availability_limit_date": "2026-11-27",
		"office_work_order": job if frappe.db.exists("Office Work Order", job) else None,
		"basic_instruction": "#FABRICATION : PLEASE FABRICATE 1 X EA STEEL WORK RADIATOR AS PER ENGINEERING DESIGN\n#PACKAGING : PLEASE CRATE MAKING PLYWOOD BOX AS PER SIZE THIS JOB",
	}, update_modified=False)
	if not frappe.db.exists("Production WO Work Description", {"parent": wo, "parenttype": "Work Order"}):
		row = frappe.get_doc({"doctype": "Production WO Work Description", "parent": wo, "parenttype": "Work Order", "parentfield": "work_descriptions",
			"idx": 1, "job_type": "Fabrication", "job": job, "make": "Steel Frame", "model": "Komatsu D85ESS", "date_commenced": "2026-11-06",
			"date_completed": "2026-11-20", "completed_by": "Lini", "date_complete": "2026-11-20", "work_carried_out": "\n".join(WORK_LINES)})
		row.name = frappe.generate_hash(length=10)
		row.db_insert()


def _sync_logbook_series():
	"""Logbooks created with a typed-in number do not move the naming counter; keep the counter at the highest existing job number,
	otherwise the next auto number collides ("Logbook 18885 already exists")."""
	nums = [int(n) for n in frappe.get_all("Logbook", pluck="name") if str(n).isdigit()]
	if not nums:
		return
	if frappe.db.sql("select name from `tabSeries` where name = ''"):
		frappe.db.sql("update `tabSeries` set current = greatest(current, %s) where name = ''", max(nums))
	else:
		frappe.db.sql("insert into `tabSeries` (name, current) values ('', %s)", max(nums))


def _try_submit(doc):
	try:
		doc.submit()
	except Exception as e:  # e.g. approval workflow controls submission
		print(f"{doc.doctype} {doc.name} left as draft: {e}")


def _item(code, name, rate, group):
	if frappe.db.exists("Item", code):
		return
	frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": name, "description": name, "item_group": group,
		"stock_uom": "Litre" if code in ("S-482", "S-544", "S-465") else "Nos", "is_stock_item": 1, "valuation_rate": rate, "standard_rate": rate}).insert()
