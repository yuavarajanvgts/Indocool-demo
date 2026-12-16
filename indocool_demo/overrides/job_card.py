import frappe
from frappe.utils import flt
from erpnext.manufacturing.doctype.job_card.job_card import JobCard


class ISCJobCard(JobCard):
	"""ISC: the Job Card is only a status + quantity acknowledgement — not a live timer,
	and not where labour is attributed. Labour is recorded on the Daily Time Sheet, which
	mirrors *clean employee rows* (employee / from / to / minutes) into ``time_logs``.

	So the card must never fabricate a time log of its own:

	  * "Start Job"    -> sets ``custom_started`` (status becomes Work In Progress). No row.
	  * "Complete Job" -> records ``custom_completed_qty`` and submits. No row.

	This keeps ``time_logs`` holding only real employee timesheet records. Everything else
	about the Job Card behaves exactly as standard ERPNext."""

	def validate_time_logs(self, save=False):
		super().validate_time_logs(save=save)
		# The completed quantity is acknowledged on the card itself, not carried on a
		# fabricated employee-less time log. Apply it after the standard recompute (which
		# sums completed_qty across the clean employee rows — normally 0 for labour rows).
		if flt(self.get("custom_completed_qty")):
			self.total_completed_qty = flt(
				self.custom_completed_qty, self.precision("total_completed_qty")
			)

	def validate_time_logs_present(self):
		# A card can be completed as a pure quantity acknowledgement before (or without)
		# any labour has been logged against it, so don't force a time log to exist at
		# submit — and, crucially, never fabricate an employee-less one to satisfy it.
		return

	def set_status(self, update_status=False):
		super().set_status(update_status=False)
		# A started-but-not-yet-logged card still has no time logs, so the standard logic
		# leaves it "Open". Reflect the "Start Job" click as Work In Progress.
		if (
			self.docstatus == 0
			and self.get("custom_started")
			and self.status in ("Open", "Material Transferred", "Partially Transferred")
		):
			self.status = "Work In Progress"
		if update_status:
			self.db_set("status", self.status)
