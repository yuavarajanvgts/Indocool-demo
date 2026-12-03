import frappe
from frappe.model.document import Document


class Logbook(Document):
	"""SOP step 3: the job number is the name of the Logbook entry (5 digits).
	Every later document (Office WO, Engineering Package, Work Order, MR) links to this number."""

	def before_save(self):
		self.job_number = self.name or self.job_number

	def after_insert(self):
		self.db_set("job_number", self.name)
