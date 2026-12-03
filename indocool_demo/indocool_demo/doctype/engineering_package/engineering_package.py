import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, now_datetime
from erpnext.stock.utils import get_latest_stock_qty


class EngineeringPackage(Document):
	def validate(self):
		if not self.drawings:
			frappe.msgprint(_("No drawings attached yet."), indicator="orange")

	def before_submit(self):
		# SOP step 6: release package to PPC
		if not self.pick_list:
			frappe.throw(_("Pick list is empty. Add raw material / consumables before releasing."))
		self.released_by = frappe.session.user
		self.released_on = now_datetime()

	@frappe.whitelist()
	def check_availability(self):
		"""SOP step 9: is all pick-list material available in the section warehouse?"""
		all_ok = True
		for row in self.pick_list:
			row.available_qty = flt(get_latest_stock_qty(row.item_code, row.section_warehouse))
			row.available = 1 if row.available_qty >= flt(row.qty) else 0
			all_ok = all_ok and bool(row.available)
		if self.docstatus == 0:
			self.save()
		else:
			for row in self.pick_list:
				row.db_update()
		return all_ok

	@frappe.whitelist()
	def create_transfer_mr(self):
		"""SOP step 10: Material Request (stock transfer) main WH -> section WH for short items."""
		self.check_availability()
		short = [r for r in self.pick_list if not r.available and not r.material_request]
		if not short:
			frappe.throw(_("Nothing to request. All items are available or already requested."))
		company = frappe.db.get_single_value("Global Defaults", "default_company")
		main_wh = frappe.db.get_value("Warehouse", {"warehouse_name": "Stores", "company": company})
		mr = frappe.new_doc("Material Request")
		mr.material_request_type = "Material Transfer"
		mr.company = company
		mr.job_number = self.job
		mr.mr_reason = "Stock Transfer"
		mr.transaction_date = frappe.utils.today()
		mr.schedule_date = frappe.utils.today()
		for r in short:
			mr.append("items", {
				"item_code": r.item_code,
				"qty": flt(r.qty) - flt(r.available_qty),
				"uom": r.uom,
				"warehouse": r.section_warehouse,
				"from_warehouse": main_wh,
				"schedule_date": frappe.utils.today(),
			})
		mr.insert()
		for r in short:
			r.db_set("material_request", mr.name)
		return mr.name
