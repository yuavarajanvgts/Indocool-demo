import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class DailyTimeSheet(Document):
	def validate(self):
		total_minutes = 0.0
		total_cost = 0.0
		for e in self.entries:
			mins = flt(e.minutes)
			if mins <= 0:
				frappe.throw(_("Row {0}: Minutes must be greater than 0.").format(e.idx))
			if mins % 15 != 0:
				frappe.throw(_("Row {0}: Minutes must be in 15-minute increments (15, 30, 45, 60, ...).").format(e.idx))
			wo = self._work_order(e.job)
			self._validate_operation_on_wo(e, wo)
			e.rate = self._operation_rate(wo, e.operation)
			e.amount = mins / 60.0 * flt(e.rate)
			total_minutes += mins
			total_cost += flt(e.amount)
		self.total_hours = total_minutes / 60.0
		self.total_cost = total_cost

	def _work_order(self, job):
		if not job:
			return None
		return frappe.db.get_value(
			"Work Order", {"job_number": job, "docstatus": ["<", 2]},
			["name", "bom_no"], as_dict=True, order_by="modified desc",
		)

	def _validate_operation_on_wo(self, e, wo):
		"""The process must be one of the operations on the job's Work Order (its Job Cards)."""
		if not (e.job and e.operation):
			return
		if not wo:
			frappe.throw(_("Row {0}: Job {1} has no Work Order yet.").format(e.idx, e.job))
		ops = frappe.get_all("Work Order Operation", {"parent": wo.name}, pluck="operation")
		if e.operation not in ops:
			frappe.throw(
				_("Row {0}: {1} is not an operation on Work Order {2} for job {3}.").format(
					e.idx, e.operation, wo.name, e.job
				)
			)

	def _operation_rate(self, wo, operation):
		"""Hourly rate = the operation's hour rate on the job's Work Order BOM
		(falls back to the Work Order operation / workstation rate if the BOM rate is blank)."""
		if not (wo and operation):
			return 0.0
		if wo.bom_no:
			rate = frappe.db.get_value("BOM Operation", {"parent": wo.bom_no, "operation": operation}, "hour_rate")
			if flt(rate):
				return flt(rate)
		row = frappe.db.get_value(
			"Work Order Operation", {"parent": wo.name, "operation": operation},
			["hour_rate", "workstation"], as_dict=True,
		)
		if row:
			return flt(row.hour_rate) or flt(frappe.db.get_value("Workstation", row.workstation, "hour_rate"))
		return 0.0
