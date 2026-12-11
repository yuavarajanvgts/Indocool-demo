import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

# Over/Under is flagged when actual differs from estimate by more than this.
VARIANCE_THRESHOLD_PCT = 5.0


class JobSummary(Document):
	def autoname(self):
		# Conditional prefix (EJS for Estimate, FJS for Final) -> needs a method,
		# the Naming tab's expression cannot switch on another field.
		prefix = "FJS" if self.summary_type == "Final" else "EJS"
		self.name = f"{prefix}-{self.job}"

	def validate(self):
		self.compute_costs()
		if self.summary_type == "Final":
			self.build_variance()
		else:
			self.cost_variance = []
			self.total_variance = 0

	def before_submit(self):
		self.approved_by = frappe.session.user

	# ---- costing -----------------------------------------------------------

	def compute_costs(self):
		self.material_cost = self._material_cost()
		self.labour_hours, self.labour_cost = self._labour()
		self.total_cost = (
			flt(self.material_cost) + flt(self.labour_cost) + flt(self.freight) + flt(self.other_cost)
		)
		self.profit = flt(self.sell_price) - flt(self.total_cost)
		self.profit_pct = (flt(self.profit) / flt(self.sell_price) * 100) if flt(self.sell_price) else 0

	def _material_cost(self):
		# Estimate = planned cost (Engineering Package pick list / BOM items x valuation rate).
		# Final    = ACTUAL cost, so the variance compares plan vs actual:
		#   1. sum of the job's Blue Sheet grand totals, else
		#   2. stock consumed by the job's Manufacture Stock Entries, else
		#   3. the planned cost (with a warning - there is no actual to compare against).
		if self.summary_type == "Final":
			actual = self._blue_sheet_material_cost()
			if actual is not None:
				return actual
			consumed = self._consumed_material_cost()
			if consumed is not None:
				return consumed
			frappe.msgprint(
				_("No Blue Sheet or consumed stock found for job {0} - material cost uses the planned cost, so no real variance can be shown.").format(self.job),
				indicator="orange", alert=True,
			)
		return self._planned_material_cost()

	def _blue_sheet_material_cost(self):
		"""Sum of Blue Sheet grand totals for the job (same filter as the Material Cost per Job chart)."""
		rows = frappe.get_all("Blue Sheet", filters={"job": self.job, "docstatus": ["<", 2]}, fields=["grand_total"])
		return sum(flt(r.grand_total) for r in rows) if rows else None

	def _planned_material_cost(self):
		total = 0.0
		for item_code, qty in self._planned_material_rows():
			total += flt(qty) * flt(frappe.db.get_value("Item", item_code, "valuation_rate"))
		return total

	def _planned_material_rows(self):
		ep = frappe.get_all(
			"Engineering Package", filters={"job": self.job},
			fields=["name"], order_by="docstatus desc, modified desc", limit=1,
		)
		if ep:
			rows = [(p.item_code, p.qty) for p in frappe.get_doc("Engineering Package", ep[0].name).pick_list if p.item_code]
			if rows:
				return rows
		bom = self._job_bom()
		if bom:
			return [(i.item_code, i.qty) for i in frappe.get_doc("BOM", bom).items]
		return []

	def _consumed_material_cost(self):
		wo = self._work_order()
		if not wo:
			return None
		entries = frappe.get_all(
			"Stock Entry",
			filters={"work_order": wo, "purpose": "Manufacture", "docstatus": 1},
			pluck="name",
		)
		if not entries:
			return None
		total = 0.0
		for se in entries:
			for d in frappe.get_doc("Stock Entry", se).items:
				# consumed raw material = issued out of a source warehouse, not received
				if d.s_warehouse and not d.t_warehouse:
					total += flt(d.amount) or (flt(d.qty) * flt(d.valuation_rate))
		return total

	def _labour(self):
		"""Return (hours, cost). Estimate = planned op time. Final = manual time cards
		(Daily Time Sheet) if any exist, else actual job-card time, else planned."""
		wo = self._work_order()
		if self.summary_type == "Final":
			hours, cost = self._timecard_labour()
			if hours:
				return hours, cost
			if wo:
				hours, cost = self._actual_labour(wo)
				if hours:
					return hours, cost
		return self._planned_labour(wo)

	def _timecard_labour(self):
		"""Labour logged against this job on submitted Daily Time Sheets (the client's source)."""
		rows = frappe.get_all(
			"Daily Time Sheet Entry",
			filters={"job": self.job, "docstatus": 1, "parenttype": "Daily Time Sheet"},
			fields=["minutes", "amount"],
		)
		minutes = sum(flt(r.minutes) for r in rows)
		cost = sum(flt(r.amount) for r in rows)
		if minutes:
			return minutes / 60.0, cost
		return 0, 0

	def _planned_labour(self, wo):
		hours = cost = 0.0
		ops = []
		if wo:
			ops = [(o.workstation, o.time_in_mins) for o in frappe.get_doc("Work Order", wo).operations]
		if not ops:
			bom = self._job_bom()
			if bom:
				ops = [(o.workstation, o.time_in_mins) for o in frappe.get_doc("BOM", bom).operations]
		for ws, mins in ops:
			h = flt(mins) / 60.0
			hours += h
			cost += h * flt(frappe.db.get_value("Workstation", ws, "hour_rate"))
		return hours, cost

	def _actual_labour(self, wo):
		hours = cost = 0.0
		cards = frappe.get_all(
			"Job Card", filters={"work_order": wo, "docstatus": ["<", 2]},
			fields=["workstation", "total_time_in_mins"],
		)
		for c in cards:
			h = flt(c.total_time_in_mins) / 60.0
			hours += h
			cost += h * flt(frappe.db.get_value("Workstation", c.workstation, "hour_rate"))
		return hours, cost

	# ---- variance (Final only) --------------------------------------------

	def build_variance(self):
		est = frappe.get_value(
			"Job Summary", f"EJS-{self.job}",
			["material_cost", "labour_cost", "freight", "other_cost", "total_cost"],
			as_dict=True,
		)
		if not est:
			self.cost_variance = []
			self.total_variance = 0
			frappe.msgprint(
				_("No Estimate (EJS-{0}) found - create the Estimate first to see the variance.").format(self.job),
				indicator="orange", alert=True,
			)
			return
		lines = [
			("Material", est.material_cost, self.material_cost),
			("Labour", est.labour_cost, self.labour_cost),
			("Freight", est.freight, self.freight),
			("Other", est.other_cost, self.other_cost),
			("Total", est.total_cost, self.total_cost),
		]
		self.cost_variance = []
		for category, estimated, actual in lines:
			variance = flt(actual) - flt(estimated)
			pct = (variance / flt(estimated) * 100) if flt(estimated) else (100 if variance else 0)
			if pct > VARIANCE_THRESHOLD_PCT:
				status = "Over"
			elif pct < -VARIANCE_THRESHOLD_PCT:
				status = "Under"
			else:
				status = "On Target"
			self.append("cost_variance", {
				"category": category, "estimated": flt(estimated), "actual": flt(actual),
				"variance": variance, "status": status,
			})
		self.total_variance = flt(self.total_cost) - flt(est.total_cost)

	# ---- helpers -----------------------------------------------------------

	def _work_order(self):
		rows = frappe.get_all(
			"Work Order", filters={"job_number": self.job, "docstatus": ["<", 2]},
			fields=["name"], order_by="docstatus desc, modified desc", limit=1,
		)
		return rows[0].name if rows else None

	def _job_bom(self):
		stock_code = frappe.db.get_value("Logbook", self.job, "stock_code")
		if not stock_code:
			return None
		return (
			frappe.db.get_value("BOM", {"item": stock_code, "is_active": 1, "is_default": 1}, "name")
			or frappe.db.get_value("BOM", {"item": stock_code, "is_active": 1}, "name")
		)
