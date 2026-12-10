import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, today

# state the document is LEAVING -> sign-off fields filled by the user who moved it on
SIGNOFF = {
	"Draft": ("admin_by", "admin_on"),
	"Pending Sales Approval": ("sales_by", "sales_on"),
	"Pending Inventory": ("inventory_by", "inventory_on"),
	"Pending Final Authorisation": ("final_by", "final_on"),
}


class BlueSheet(Document):
	"""SOP 7 step 3: compile the MR / PR / PO of one job into a costed material sheet.
	Feeds the Job Summary (materials) and records what was stocked out for the job."""

	def validate(self):
		self.calculate_totals()
		self.set_signoff()
		if not flt(self.exchange_rate):
			self.exchange_rate = get_usd_rate()
		self.total_usd = flt(self.grand_total) / flt(self.exchange_rate) if flt(self.exchange_rate) > 0 else 0

	def before_submit(self):
		if not self.items:
			frappe.throw(_("Blue Sheet has no materials."))

	def calculate_totals(self):
		qty = total = 0.0
		for r in self.items:
			r.total_cost = flt(r.total_qty) * flt(r.unit_cost)
			qty += flt(r.total_qty)
			total += r.total_cost
		self.total_qty = qty
		self.sub_total = total
		self.grand_total = total  # no adjustments on this sheet yet

	def set_signoff(self):
		before = self.get_doc_before_save()
		old = before.get("workflow_state") if before else None
		if old and old != self.get("workflow_state") and old in SIGNOFF:
			by, on = SIGNOFF[old]
			self.set(by, frappe.session.user)
			self.set(on, today())


@frappe.whitelist()
def get_materials(job):
	"""Rows for the Materials table of a Blue Sheet, collected from submitted documents of one job.

	Returns a list of dicts with the child-table fieldnames (ref_doctype, ref_name, item_code, description,
	total_qty, uom, unit_cost, total_cost, issued_by).
	"""
	if not job:
		return []
	frappe.has_permission("Logbook", "read", job, throw=True)

	work_orders = frappe.get_all("Work Order", filters={"job_number": job, "docstatus": 1}, pluck="name")
	mrs = frappe.get_all("Material Request", filters={"job_number": job, "docstatus": 1}, pluck="name")
	rows, seen = [], set()  # seen = Stock Entry Detail rows already taken, so a row is never counted twice

	# a) Work Orders -> Stock Entries -> consumed raw-material rows (never the finished item).
	#    "Manufacture" consumes what "Material Transfer for Manufacture" already moved out, so it is only
	#    used for work orders that have no transfer entry (otherwise the cost would be doubled).
	if work_orders:
		moved = set(frappe.get_all("Stock Entry", filters={"work_order": ["in", work_orders],
			"purpose": "Material Transfer for Manufacture", "docstatus": 1}, pluck="work_order"))
		rows += _stock_rows("se.work_order in %(wo)s and se.purpose = 'Material Transfer for Manufacture'",
			{"wo": work_orders}, seen)
		if set(work_orders) - moved:
			rows += _stock_rows("se.work_order in %(wo)s and se.purpose = 'Manufacture'",
				{"wo": list(set(work_orders) - moved)}, seen)

	# b) Material Requests -> Stock Entries made against them: Material Issue or Material Transfer
	if mrs:
		rows += _stock_rows("sed.material_request in %(mr)s and se.purpose in ('Material Issue', 'Material Transfer')",
			{"mr": mrs}, seen)

	# c) Purchase Orders -> NON-stock items (stock items are counted when they are issued/transferred), found by
	#    the PO's own Job # or through the Material Request of the PO line. One row per PO line, so no duplicates.
	for p in frappe.db.sql(
		"""select poi.name, poi.parent, poi.item_code, poi.item_name, poi.qty, poi.uom, poi.base_rate, po.owner
		from `tabPurchase Order Item` poi
		join `tabPurchase Order` po on po.name = poi.parent
		join `tabItem` i on i.name = poi.item_code
		where po.docstatus = 1 and i.is_stock_item = 0
			and (po.job_number = %(job)s or poi.material_request in %(mr)s)
		order by po.transaction_date, po.creation, poi.idx""", {"job": job, "mr": mrs or [""]}, as_dict=True):
		rows.append(dict(ref_doctype="Purchase Order", ref_name=p.parent, item_code=p.item_code, description=p.item_name,
			total_qty=flt(p.qty), uom=p.uom, unit_cost=flt(p.base_rate), issued_by=p.owner))

	return _merge(rows)


def _stock_rows(condition, values, seen):
	"""Submitted Stock Entry rows matching `condition`: raw material only (source warehouse set, not a finished item)."""
	out = []
	for d in frappe.db.sql(
		f"""select sed.name, sed.parent, sed.item_code, sed.item_name, sed.qty, sed.uom, sed.basic_rate,
			sed.valuation_rate, se.owner
		from `tabStock Entry Detail` sed join `tabStock Entry` se on se.name = sed.parent
		where se.docstatus = 1 and ifnull(sed.is_finished_item, 0) = 0 and ifnull(sed.s_warehouse, '') != ''
			and {condition}
		order by se.posting_date, se.creation, sed.idx""", values, as_dict=True):
		if d.name in seen:
			continue
		seen.add(d.name)
		out.append(dict(ref_doctype="Stock Entry", ref_name=d.parent, item_code=d.item_code, description=d.item_name,
			total_qty=flt(d.qty), uom=d.uom, unit_cost=flt(d.basic_rate) or flt(d.valuation_rate), issued_by=d.owner))
	return out


def _merge(rows):
	"""One line per item_code + source document + rate; quantities are added up."""
	merged = {}
	for r in rows:
		key = (r["item_code"], r["ref_doctype"], r["ref_name"], flt(r["unit_cost"]))
		if key in merged:
			merged[key]["total_qty"] += r["total_qty"]
		else:
			merged[key] = dict(r)
	out = list(merged.values())
	for r in out:
		r["total_cost"] = flt(r["total_qty"]) * flt(r["unit_cost"])
	return out


def get_usd_rate():
	try:
		from erpnext.setup.utils import get_exchange_rate

		company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value("Global Defaults", "default_company")
		return flt(get_exchange_rate("USD", frappe.get_cached_value("Company", company, "default_currency")))
	except Exception:
		return 0
