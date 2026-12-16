"""Data for the Operation Time Dashboard (hours logged on submitted Daily Time Sheets). Read-only: it never writes to any doctype."""
import frappe
from frappe.utils import add_days, getdate, nowdate

PERIODS = {"Last 7 Days": 7, "Last 30 Days": 30}
REPORT_ROUTE = ["query-report", "Operation Time"]


def period_start(period=None):
	"""First day of a period (None = all time). Unknown names fall back to the last 30 days."""
	today = getdate(nowdate())
	if period == "All Time":
		return None
	if period == "Today":
		return today
	if period == "This Month":
		return today.replace(day=1)
	if period == "This Year":
		return today.replace(month=1, day=1)
	return add_days(today, -(PERIODS.get(period, 30) - 1))


def hours_by(group_by, period=None, limit=None):
	"""Hours on submitted Daily Time Sheets grouped by "operation", "employee" or "job", biggest first."""
	column = {
		"operation": "ifnull(nullif(e.operation, ''), 'Not set')",
		"employee": "ifnull(nullif(p.employee_name, ''), p.employee)",
		"job": "ifnull(nullif(e.job, ''), 'Not set')",
	}[group_by]
	start = period_start(period)
	return frappe.db.sql(
		f"""select {column} as name, round(sum(ifnull(e.minutes, 0)) / 60, 2) as hours
		from `tabDaily Time Sheet Entry` e inner join `tabDaily Time Sheet` p on p.name = e.parent
		where p.docstatus = 1 {"and p.date >= %(start)s" if start else ""}
		group by name having hours > 0 order by hours desc {f"limit {int(limit)}" if limit else ""}""",
		{"start": start},
		as_dict=True,
	)


def _card(value, fieldtype, period, group_by):
	"""A number card whose click opens the Operation Time report with the same period, grouped by what the card counts."""
	return {"value": value or 0, "fieldtype": fieldtype, "route": REPORT_ROUTE, "route_options": {"period": period, "group_by": group_by}}


def _hours_card(period, group_by="Operation"):
	start = period_start(period)
	row = frappe.db.sql(
		"""select round(sum(ifnull(e.minutes, 0)) / 60, 1) from `tabDaily Time Sheet Entry` e
		inner join `tabDaily Time Sheet` p on p.name = e.parent
		where p.docstatus = 1 and p.date >= %s and p.date <= %s""",
		(start, getdate(nowdate())),
	)
	return _card(row[0][0], "Float", period, group_by)


@frappe.whitelist()
def hours_today(filters=None):
	return _hours_card("Today")


@frappe.whitelist()
def hours_logged(filters=None):
	return _hours_card("Last 30 Days")


@frappe.whitelist()
def operations_worked(filters=None):
	return _card(len(hours_by("operation", "Last 30 Days")), "Int", "Last 30 Days", "Operation")


@frappe.whitelist()
def employees_logged(filters=None):
	return _card(len(hours_by("employee", "Last 30 Days")), "Int", "Last 30 Days", "Employee")


def top_with_others(rows, keep=10, label="Others"):
	"""The biggest `keep` rows, and the rest added up as one "Others (n more)" row, so a long list stays readable."""
	if len(rows) <= keep:
		return rows
	rest = rows[keep:]
	return rows[:keep] + [frappe._dict(name=f"{label} ({len(rest)} more)", hours=round(sum(r.hours for r in rest), 2))]
