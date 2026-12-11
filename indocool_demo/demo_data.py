"""Master data for the Indocool (ISC) SOP 1 prototype.

MASTERS ONLY - no transactional records (no Logbook job, no Stock Entry/opening
stock, no Work Order, no Material Request). Those are created live during the demo.

The data mirrors ISC's real heat-exchanger / radiator fabrication business
(items, codes and rates are taken from the job 18882 sample documents and extended
with the raw material, consumables and finished goods ISC actually works with).

Run:  bench --site indocool.demo execute indocool_demo.demo_data.load
Wipe: bench --site indocool.demo execute indocool_demo.demo_data.unload
"""
import frappe
from frappe.utils import flt

# ---------------------------------------------------------------------------
# Reference data (relevant to ISC - Bogor heat exchanger specialist)
# ---------------------------------------------------------------------------

UOMS = ["Sheet"]  # Nos / Litre / Set / Meter / Kg already ship with ERPNext

TERRITORY = "Indonesia"

# Section "container" warehouses - one per workshop section (welding, machining, ...)
SECTION_WAREHOUSES = ["Welding Store", "Machining Store", "Painting Store", "Bending Store", "Assembly Store"]

# Functional departments for the Logbook "PIC" link (SOP 1 swimlanes).
# Kept set for ISC: Customer Service, Engineering, Production, Purchase,
# Accounts, Management. Only Engineering is missing from ERPNext defaults.
DEPARTMENTS = ["Engineering"]
# Standard departments ERPNext auto-creates that ISC does not need for SOP 1.
DEPARTMENTS_REMOVE = ["Dispatch", "Human Resources", "Legal", "Marketing",
	"Operations", "Quality Management", "Research & Development", "Sales"]

# ISC branches / operating locations. "Indocool" (the company-name Location
# group) is auto-created with the company; branches are added under it and the
# Logbook location field is filtered to this group's children.
LOCATION_GROUP = "Indocool"
BRANCHES = ["ISC Office & Workshop", "Jakarta", "Balikpapan", "Sangatta", "Batam"]

# Shop-floor operations & their workstations (hour rate in company currency)
OPERATIONS = [
	("Plasma Cutting", 120000),
	("Bending", 90000),
	("Machining", 110000),
	("Welding", 100000),
	("Brazing", 130000),
	("Painting", 80000),
	("Assembly", 70000),
	("Pressure Testing", 95000),
]

SUPPLIERS = [
	("Krakatau Steel, PT", "Raw Material"),            # carbon steel plate / pipe / bar
	("Indah Logam Copper & Brass, PT", "Raw Material"),  # copper tube, brass fin strip
	("Sigma Coatings Indonesia, PT", "Hardware"),        # primer, thinner, epoxy
	("Mitra Fastener Nusantara, PT", "Hardware"),        # bolts, NPT sockets, filler neck
	("Nusantara Welding Supply, CV", "Hardware"),        # MIG wire, argon, brazing rod
	("Sentra Seal & Gasket, CV", "Hardware"),            # gaskets, seals
]

# Short keys so items can point at a supplier
SUP = {
	"steel": "Krakatau Steel, PT",
	"copper": "Indah Logam Copper & Brass, PT",
	"paint": "Sigma Coatings Indonesia, PT",
	"fastener": "Mitra Fastener Nusantara, PT",
	"welding": "Nusantara Welding Supply, CV",
	"seal": "Sentra Seal & Gasket, CV",
}

CUSTOMERS = [
	"ISC STOCK BGR",                      # internal stock jobs (in-house build to stock)
	"United Tractors, PT",                # Komatsu dealer
	"Pamapersada Nusantara, PT",          # mining contractor
	"Trakindo Utama, PT",                 # Caterpillar dealer
	"Bukit Makmur Mandiri Utama, PT",     # mining contractor (BUMA)
]

# code, name, stock_uom, item_group, valuation_rate, section_warehouse, supplier_key
ITEMS = [
	# --- Raw Material ---
	("S-3363", "Filler Neck, Flange Type C/S Size: 5 mm x D84 mm suit Komatsu PC 800", "Nos", "Raw Material", 1000, "Welding Store", "fastener"),
	("S-3361", "Block Mod Kit C/S Size: 20 mm Thick x D84 mm suit Komatsu D375A-5", "Set", "Raw Material", 2000, "Welding Store", "fastener"),
	("S-575", "1/2 in NPT C/S Socket #3000 psi", "Nos", "Raw Material", 3300, "Welding Store", "fastener"),
	("S-312", "M6 x 15 mm x 1.0 pitch Hexagonal Socket Head Bolt Electroplated", "Nos", "Raw Material", 2500, "Welding Store", "fastener"),
	("RM-CSP-05", "Carbon Steel Plate 5 mm (1220 x 2440)", "Sheet", "Raw Material", 850000, "Machining Store", "steel"),
	("RM-CSP-10", "Carbon Steel Plate 10 mm (1220 x 2440)", "Sheet", "Raw Material", 1600000, "Machining Store", "steel"),
	("RM-CUT-19", "Copper Tube D19 mm x 0.7 mm", "Meter", "Raw Material", 65000, "Machining Store", "copper"),
	("RM-BRS-015", "Brass Fin Strip 0.15 mm", "Kg", "Raw Material", 120000, "Machining Store", "copper"),
	("RM-CSPIPE-2", "Carbon Steel Pipe 2 in Sch40", "Meter", "Raw Material", 95000, "Bending Store", "steel"),
	("RM-RBAR-12", "Round Bar D12 mm C/S", "Meter", "Raw Material", 28000, "Machining Store", "steel"),
	# --- Consumable ---
	("S-482", "Acrylic Grey Primer Sigmarine 28", "Litre", "Consumable", 5421, "Painting Store", "paint"),
	("S-544", "Acrylic Thinner Sigma 21-06", "Litre", "Consumable", 44355, "Painting Store", "paint"),
	("S-465", "Sigma Epoxy Thinner 91-92", "Litre", "Consumable", 9700, "Painting Store", "paint"),
	("CM-MIGW-08", "MIG Welding Wire ER70S-6 D0.8 mm", "Kg", "Consumable", 35000, "Welding Store", "welding"),
	("CM-ARGON", "Argon Shielding Gas Cylinder", "Nos", "Consumable", 450000, "Welding Store", "welding"),
	("CM-BRAZE-45", "Silver Brazing Rod 45%", "Kg", "Consumable", 2200000, "Welding Store", "welding"),
	("CM-GSKT-2", "Gasket Sheet Non-Asbestos 2 mm", "Sheet", "Consumable", 180000, "Assembly Store", "seal"),
	# --- Products (finished goods, built in house) ---
	("S-2769-135", "ISC Stock - Steel Work Radiator suit Komatsu D85ESS-2", "Nos", "Products", 0, None, None),
	("FG-RTRAD-PC800", "Removable Tube Radiator suit Komatsu PC800", "Nos", "Products", 0, None, None),
	("FG-OILCLR-D375", "Oil Cooler Assembly suit Komatsu D375A-5", "Nos", "Products", 0, None, None),
	("FG-JWCELL-3516", "Jacket Water Cell suit CAT 3516", "Nos", "Products", 0, None, None),
]

# finished_item -> (components [(code, qty, section)], operations [(op, mins)])
BOMS = {
	"S-2769-135": (
		[("S-3363", 1, "Welding Store"), ("S-3361", 1, "Welding Store"), ("S-312", 6, "Welding Store"),
		 ("S-575", 1, "Welding Store"), ("S-482", 0.75, "Painting Store"), ("S-544", 0.5, "Painting Store"),
		 ("S-465", 0.75, "Painting Store")],
		[("Bending", 60), ("Welding", 120), ("Painting", 90)],
	),
	"FG-RTRAD-PC800": (
		[("RM-CUT-19", 40, "Machining Store"), ("RM-BRS-015", 8, "Machining Store"), ("RM-CSP-05", 1, "Machining Store"),
		 ("S-575", 2, "Welding Store"), ("CM-MIGW-08", 2, "Welding Store"), ("CM-ARGON", 1, "Welding Store"),
		 ("S-482", 1, "Painting Store"), ("S-544", 0.6, "Painting Store")],
		[("Machining", 180), ("Welding", 150), ("Brazing", 120), ("Painting", 90), ("Pressure Testing", 60)],
	),
}


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------

def load():
	company = frappe.db.get_single_value("Global Defaults", "default_company") or frappe.defaults.get_global_default("company")
	abbr = frappe.db.get_value("Company", company, "abbr")
	parent_wh = f"All Warehouses - {abbr}"

	# The demo exercises the manufacturing job flow, not accounting; run without
	# perpetual-inventory GL so stock entries don't need CoA account mapping the demo
	# chart of accounts isn't set up for. (Stock quantities still track fully.)
	if frappe.db.get_value("Company", company, "enable_perpetual_inventory"):
		frappe.db.set_value("Company", company, "enable_perpetual_inventory", 0)

	_uoms()
	_territory()
	_warehouses(company, parent_wh)
	_departments(company)
	_locations()
	_operations()
	_suppliers()
	_customers()
	for code, name, uom, group, rate, _wh, sup_key in ITEMS:
		_item(company, abbr, code, name, uom, group, rate, SUP.get(sup_key))
	_boms(company, abbr)

	frappe.db.commit()
	print("Masters loaded for company:", company)


def _uoms():
	for u in UOMS:
		if not frappe.db.exists("UOM", u):
			frappe.get_doc({"doctype": "UOM", "uom_name": u}).insert(ignore_permissions=True)


def _territory():
	if not frappe.db.exists("Territory", TERRITORY):
		frappe.get_doc({"doctype": "Territory", "territory_name": TERRITORY,
			"parent_territory": "All Territories", "is_group": 0}).insert(ignore_permissions=True)


def _warehouses(company, parent_wh):
	for w in SECTION_WAREHOUSES:
		if not frappe.db.exists("Warehouse", f"{w} - {frappe.db.get_value('Company', company, 'abbr')}"):
			frappe.get_doc({"doctype": "Warehouse", "warehouse_name": w,
				"parent_warehouse": parent_wh, "company": company, "is_group": 0}).insert(ignore_permissions=True)


def _departments(company):
	for d in DEPARTMENTS:
		if not frappe.db.exists("Department", {"department_name": d, "company": company}):
			frappe.get_doc({"doctype": "Department", "department_name": d,
				"parent_department": "All Departments", "company": company}).insert(ignore_permissions=True)
	for d in DEPARTMENTS_REMOVE:
		nm = frappe.db.get_value("Department", {"department_name": d, "company": company})
		if nm:
			frappe.delete_doc("Department", nm, force=1, ignore_permissions=True)


def _locations():
	if not frappe.db.exists("Location", LOCATION_GROUP):
		frappe.get_doc({"doctype": "Location", "location_name": LOCATION_GROUP,
			"is_group": 1}).insert(ignore_permissions=True)
	for b in BRANCHES:
		if not frappe.db.exists("Location", b):
			frappe.get_doc({"doctype": "Location", "location_name": b, "is_group": 0,
				"parent_location": LOCATION_GROUP}).insert(ignore_permissions=True)


def _operations():
	# Workstation.hour_rate is read-only and recomputed as the sum of its workstation_costs
	# rows, so the labour rate is seeded there (a bare hour_rate= is reset to 0 on save).
	# operating_component is a mandatory master link.
	if not frappe.db.exists("Workstation Operating Component", "Labour"):
		frappe.get_doc({"doctype": "Workstation Operating Component", "component_name": "Labour"}).insert(ignore_permissions=True)
	for op, rate in OPERATIONS:
		if not frappe.db.exists("Operation", op):
			frappe.get_doc({"doctype": "Operation", "name": op}).insert(ignore_permissions=True)
		if not frappe.db.exists("Workstation", op):
			frappe.get_doc({"doctype": "Workstation", "workstation_name": op,
				"workstation_costs": [{"operating_component": "Labour", "operating_cost": rate}]}).insert(ignore_permissions=True)
		elif not flt(frappe.db.get_value("Workstation", op, "hour_rate")):
			ws = frappe.get_doc("Workstation", op)
			ws.set("workstation_costs", [{"operating_component": "Labour", "operating_cost": rate}])
			ws.save(ignore_permissions=True)


def _suppliers():
	for name, group in SUPPLIERS:
		if not frappe.db.exists("Supplier", name):
			frappe.get_doc({"doctype": "Supplier", "supplier_name": name, "supplier_group": group,
				"supplier_type": "Company", "country": "Indonesia"}).insert(ignore_permissions=True)


def _customers():
	# dedupe by customer_name (the record is named by series -> CUS-####), so re-seeding
	# never creates an old-named duplicate alongside the renamed CUS-#### record.
	for name in CUSTOMERS:
		if not frappe.db.exists("Customer", {"customer_name": name}):
			frappe.get_doc({"doctype": "Customer", "customer_name": name, "customer_group": "Commercial",
				"territory": TERRITORY, "customer_type": "Company"}).insert(ignore_permissions=True)


def _item(company, abbr, code, name, uom, group, rate, supplier):
	if frappe.db.exists("Item", code):
		return
	is_fg = group == "Products"
	defaults = {"company": company,
		"default_warehouse": f"Finished Goods - {abbr}" if is_fg else f"Stores - {abbr}"}
	if supplier:
		defaults["default_supplier"] = supplier
	frappe.get_doc({
		"doctype": "Item", "item_code": code, "item_name": name[:140], "description": name,
		"item_group": group, "stock_uom": uom, "is_stock_item": 1,
		"valuation_rate": rate, "standard_rate": rate,
		"default_material_request_type": "Manufacture" if is_fg else "Purchase",
		"item_defaults": [defaults],
	}).insert(ignore_permissions=True)


def _boms(company, abbr):
	for fg, (components, operations) in BOMS.items():
		if frappe.db.exists("BOM", {"item": fg, "is_active": 1}):
			continue
		bom = frappe.new_doc("BOM")
		bom.item = fg
		bom.quantity = 1
		bom.company = company
		bom.with_operations = 1
		bom.transfer_material_against = "Work Order"
		bom.rate_of_materials_based_on = "Valuation Rate"
		for code, qty, section in components:
			bom.append("items", {"item_code": code, "qty": qty, "source_warehouse": f"{section} - {abbr}"})
		for op, mins in operations:
			bom.append("operations", {"operation": op, "workstation": op, "time_in_mins": mins})
		bom.insert(ignore_permissions=True)
		bom.submit()
		# Populate each operation's hour_rate from its workstation so the labour rate
		# lives on the BOM operation (the Daily Time Sheet reads it from the BOM).
		bom.update_cost(update_hour_rate=True)


# ---------------------------------------------------------------------------
# Teardown (handy while iterating on the prototype)
# ---------------------------------------------------------------------------

def unload():
	"""Remove the demo masters (BOMs first, then items, then reference data)."""
	for fg in BOMS:
		for b in frappe.get_all("BOM", filters={"item": fg}, pluck="name"):
			doc = frappe.get_doc("BOM", b)
			if doc.docstatus == 1:
				doc.cancel()
			frappe.delete_doc("BOM", b, force=1)
	for code, *_ in ITEMS:
		if frappe.db.exists("Item", code):
			frappe.delete_doc("Item", code, force=1)
	for name, _g in SUPPLIERS:
		if frappe.db.exists("Supplier", name):
			frappe.delete_doc("Supplier", name, force=1)
	for name in CUSTOMERS:
		if frappe.db.exists("Customer", name):
			frappe.delete_doc("Customer", name, force=1)
	company = frappe.db.get_single_value("Global Defaults", "default_company")
	for b in BRANCHES:  # leave the "Indocool" group (auto-created with the company)
		if frappe.db.exists("Location", b):
			frappe.delete_doc("Location", b, force=1)
	for d in DEPARTMENTS:
		nm = frappe.db.get_value("Department", {"department_name": d, "company": company})
		if nm:
			frappe.delete_doc("Department", nm, force=1)
	frappe.db.commit()
	print("Demo masters removed.")
