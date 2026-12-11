import frappe
from frappe.model.document import Document
from frappe.utils import flt


class BlueSheet(Document):
	def autoname(self):
		self.name = f"BS-{self.job}"

	def validate(self):
		if not self.branch_location:
			self.branch_location = "Bogor"
		if not self.items:
			self.populate_from_job()
		self.compute()

	def before_submit(self):
		self.final_by = frappe.session.user
		self.final_on = frappe.utils.today()

	@frappe.whitelist()
	def populate_from_job(self):
		"""Fill the material lines from the job's Engineering Package pick list
		(falls back to the job's BOM items). Unit cost = item valuation rate; the
		PR/PO No is taken from a Purchase Order raised for the job + item, if any."""
		self.items = []
		for item_code, qty, uom in self._job_materials():
			self.append("items", {
				"item_code": item_code,
				"description": frappe.db.get_value("Item", item_code, "item_name"),
				"actual_used_qty": flt(qty),
				"scrap_percent": 0,
				"uom": uom or frappe.db.get_value("Item", item_code, "stock_uom"),
				"ref_name": self._po_for(item_code),
				"issued_by": frappe.session.user,
			})
		self.compute()
		return len(self.items)

	def compute(self):
		total_qty = 0.0
		grand_total = 0.0
		for m in self.items:
			m.unit_cost = flt(frappe.db.get_value("Item", m.item_code, "valuation_rate"))
			m.total_qty = flt(m.actual_used_qty) * (1 + flt(m.scrap_percent) / 100.0)
			m.total_cost = flt(m.total_qty) * flt(m.unit_cost)
			total_qty += flt(m.total_qty)
			grand_total += flt(m.total_cost)
		self.total_qty = total_qty
		self.sub_total = grand_total
		self.grand_total = grand_total
		self.total_usd = (grand_total / flt(self.exchange_rate)) if flt(self.exchange_rate) else 0

	def _po_for(self, item_code):
		return frappe.db.get_value(
			"Purchase Order Item",
			{"item_code": item_code, "docstatus": 1, "parent": ["in",
				frappe.get_all("Purchase Order", {"job_number": self.job, "docstatus": 1}, pluck="name") or [""]]},
			"parent",
		)

	def _job_materials(self):
		ep = frappe.get_all(
			"Engineering Package", filters={"job": self.job},
			fields=["name"], order_by="docstatus desc, modified desc", limit=1,
		)
		if ep:
			rows = [(p.item_code, p.qty, p.uom) for p in frappe.get_doc("Engineering Package", ep[0].name).pick_list if p.item_code]
			if rows:
				return rows
		bom = self._job_bom()
		if bom:
			return [(i.item_code, i.qty, i.uom) for i in frappe.get_doc("BOM", bom).items]
		return []

	def _job_bom(self):
		stock_code = frappe.db.get_value("Logbook", self.job, "stock_code")
		if not stock_code:
			return None
		return (
			frappe.db.get_value("BOM", {"item": stock_code, "is_active": 1, "is_default": 1}, "name")
			or frappe.db.get_value("BOM", {"item": stock_code, "is_active": 1}, "name")
		)
