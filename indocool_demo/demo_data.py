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
	frappe.db.commit()


def _item(code, name, rate, group):
	if frappe.db.exists("Item", code):
		return
	frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": name, "description": name, "item_group": group,
		"stock_uom": "Litre" if code in ("S-482", "S-544", "S-465") else "Nos", "is_stock_item": 1, "valuation_rate": rate, "standard_rate": rate}).insert()
