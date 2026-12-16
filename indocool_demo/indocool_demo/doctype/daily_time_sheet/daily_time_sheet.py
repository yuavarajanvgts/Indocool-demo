import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, get_datetime, time_diff_in_seconds

# Job Card statuses that mean the operation has actually been started ("Start Job"
# clicked). Time can only be logged against a process that has been started.
STARTED_JOB_CARD_STATUSES = ("Work In Progress", "On Hold", "Completed")


class DailyTimeSheet(Document):
	def validate(self):
		total_minutes = 0.0
		for e in self.entries:
			if not (e.from_time and e.to_time):
				frappe.throw(_("Row {0}: From Time and To Time are required.").format(e.idx))
			if get_datetime(e.to_time) <= get_datetime(e.from_time):
				frappe.throw(_("Row {0}: To Time must be after From Time.").format(e.idx))
			e.minutes = int(round(time_diff_in_seconds(e.to_time, e.from_time) / 60.0))
			wo = self._work_order(e.job)
			self._validate_operation_on_wo(e, wo)
			self._validate_process_started(e)
			total_minutes += flt(e.minutes)
		self.total_hours = total_minutes / 60.0

	def _validate_process_started(self, e):
		"""Block logging time against a process whose Job Card has not been started.
		The operator must click "Start Job" on the Job Card first."""
		if not (e.job and e.operation):
			return
		jc = self._job_card_for(e)
		if not jc:
			frappe.throw(
				_("Row {0}: The process {1} for job {2} has not been started yet — there is no Job Card for it.").format(
					e.idx, e.operation, e.job
				)
			)
		status = frappe.db.get_value("Job Card", jc, "status")
		if status not in STARTED_JOB_CARD_STATUSES:
			frappe.throw(
				_("Row {0}: The process {1} is not started. Start Job Card {2} (click “Start Job”) before logging time against it.").format(
					e.idx, e.operation, jc
				)
			)

	# --- Job Card Time Log sync ------------------------------------------------
	# On submit, each labour entry is mirrored into the matching operation's Job Card
	# as a Time Log row (employee / from time / to time / minutes). On cancel the rows
	# this sheet created are removed again. Rows are tagged with the custom
	# `daily_time_sheet` field (see setup.py) so cancel can find and clean them up.

	def on_submit(self):
		self.sync_job_card_time_logs()

	def on_cancel(self):
		self.remove_job_card_time_logs()

	def sync_job_card_time_logs(self):
		"""Append each entry to its Job Card as a Time Log row, using the From/To
		times recorded on the entry."""
		rows_by_card = {}
		for e in self.entries:
			jc = self._job_card_for(e)
			if not jc:
				continue
			rows_by_card.setdefault(jc, []).append(
				{
					"employee": self.employee,
					"from_time": e.from_time,
					"to_time": e.to_time,
					"time_in_mins": flt(e.minutes),
					"daily_time_sheet": self.name,
				}
			)
		for jc, rows in rows_by_card.items():
			self._write_time_logs(jc, rows)

	def remove_job_card_time_logs(self):
		"""Delete the Time Logs this sheet created and refresh each Job Card's total."""
		cards = set()
		for row in frappe.get_all(
			"Job Card Time Log", filters={"daily_time_sheet": self.name}, fields=["name", "parent"]
		):
			frappe.db.delete("Job Card Time Log", {"name": row.name})
			cards.add(row.parent)
		for jc in cards:
			self._recalc_job_card_total(jc)

	def _job_card_for(self, e):
		"""The Job Card for this entry's job + process (operation), if one exists."""
		wo = self._work_order(e.job)
		if not (wo and e.operation):
			return None
		return frappe.db.get_value(
			"Job Card",
			{"work_order": wo.name, "operation": e.operation, "docstatus": ["<", 2]},
			"name",
			order_by="creation asc",
		)

	def _write_time_logs(self, jc, rows):
		"""Insert the Time Log rows into the Job Card and update its total time.

		Works whether the Job Card is still a draft or already submitted: the rows are
		written directly and the total recomputed, so a submitted card isn't re-validated."""
		doc = frappe.get_doc("Job Card", jc)
		for r in rows:
			child = doc.append("time_logs", r)
			child.docstatus = doc.docstatus
			child.db_update()
		self._recalc_job_card_total(doc)

	def _recalc_job_card_total(self, jc):
		from erpnext.manufacturing.doctype.job_card.job_card import get_workstation_minutes

		doc = jc if isinstance(jc, Document) else frappe.get_doc("Job Card", jc)
		total = flt(get_workstation_minutes(doc.time_logs), doc.precision("total_time_in_mins"))
		doc.db_set("total_time_in_mins", total)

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

