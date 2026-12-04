# generated
import frappe
from frappe.model.document import Document
from frappe.utils import flt


class RawMaterialList(Document):
	def validate(self):
		for i, r in enumerate(self.items, 1):
			r.line_item = r.line_item or i
