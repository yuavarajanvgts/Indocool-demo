import frappe
from frappe.model.document import Document


class OfficeWorkOrder(Document):
	# SOP step 5 "Distribute copy WO" = print the document (see Print Format "ISC Office Work Order").
	def validate(self):
		if not any([self.od_supply, self.od_fabrication, self.od_component, self.od_part]):
			frappe.throw("Tick at least one Order Description (Supply / Fabrication / Component / Part).")
