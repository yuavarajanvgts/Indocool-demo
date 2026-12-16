import frappe
from frappe import _

from indocool_demo.time_dashboard import period_start

GROUPS = {"Operation": "operation", "Employee": "employee", "Job": "job"}
# group key (what a click filters on) and the name shown for it
KEY_SQL = {"operation": "ifnull(e.operation, '')", "employee": "p.employee", "job": "ifnull(e.job, '')"}
NAME_SQL = {
	"operation": "ifnull(nullif(e.operation, ''), 'Not set')",
	"employee": "ifnull(nullif(p.employee_name, ''), p.employee)",
	"job": "ifnull(nullif(e.job, ''), 'Not set')",
}


def execute(filters=None):
	filters = frappe._dict(filters or {})
	conditions, values = ["p.docstatus = 1"], {}
	start = period_start(filters.get("period") or "Last 30 Days")
	if start:
		conditions.append("p.date >= %(start)s")
		values["start"] = start
	for field, column in (("operation", "e.operation"), ("employee", "p.employee"), ("job", "e.job")):
		if filters.get(field):
			conditions.append(f"{column} = %({field})s")
			values[field] = filters.get(field)
	where = " and ".join(conditions)
	group_by = GROUPS.get(filters.get("group_by"))
	return summary(group_by, where, values) if group_by else detail(where, values)


def detail(where, values):
	columns = [
		{"label": _("Date"), "fieldname": "date", "fieldtype": "Date", "width": 100},
		{"label": _("Time Sheet"), "fieldname": "sheet", "fieldtype": "Link", "options": "Daily Time Sheet", "width": 130},
		{"label": _("Employee"), "fieldname": "employee_name", "fieldtype": "Data", "width": 160},
		{"label": _("Job"), "fieldname": "job", "fieldtype": "Link", "options": "Logbook", "width": 90},
		{"label": _("Operation"), "fieldname": "operation", "fieldtype": "Link", "options": "Operation", "width": 140},
		{"label": _("From"), "fieldname": "from_time", "fieldtype": "Datetime", "width": 150},
		{"label": _("To"), "fieldname": "to_time", "fieldtype": "Datetime", "width": 150},
		{"label": _("Hours"), "fieldname": "hours", "fieldtype": "Float", "precision": 2, "width": 80},
	]
	data = frappe.db.sql(
		f"""select p.date, p.name as sheet, p.employee_name, e.job, e.operation, e.from_time, e.to_time,
			round(ifnull(e.minutes, 0) / 60, 2) as hours
		from `tabDaily Time Sheet Entry` e inner join `tabDaily Time Sheet` p on p.name = e.parent
		where {where} order by p.date desc, p.name, e.idx""",
		values,
		as_dict=True,
	)
	message = _("Each row is one time entry. Set Group By to Operation, Employee or Job for the ranked totals.")
	return columns, data, message


def summary(group_by, where, values):
	label = {"operation": _("Operation"), "employee": _("Employee"), "job": _("Job")}[group_by]
	columns = [
		{"label": label, "fieldname": "group_name", "fieldtype": "Data", "width": 220},
		{"label": _("Entries"), "fieldname": "entries", "fieldtype": "Int", "width": 90},
		{"label": _("Hours"), "fieldname": "hours", "fieldtype": "Float", "precision": 2, "width": 90},
		{"label": _("Avg Hours / Entry"), "fieldname": "avg_hours", "fieldtype": "Float", "precision": 2, "width": 140},
		{"label": _("Share of Time"), "fieldname": "share", "fieldtype": "Percent", "precision": 1, "width": 120},
	]
	data = frappe.db.sql(
		f"""select {KEY_SQL[group_by]} as group_key, max({NAME_SQL[group_by]}) as group_name, count(*) as entries,
			round(sum(ifnull(e.minutes, 0)) / 60, 2) as hours
		from `tabDaily Time Sheet Entry` e inner join `tabDaily Time Sheet` p on p.name = e.parent
		where {where} group by group_key having hours > 0 order by hours desc""",
		values,
		as_dict=True,
	)
	total = sum(r.hours for r in data) or 1
	for r in data:
		r.avg_hours = round(r.hours / r.entries, 2)
		r.share = round(r.hours * 100 / total, 1)
	chart = {
		"data": {"labels": [r.group_name for r in data], "datasets": [{"name": _("Hours"), "values": [r.hours for r in data]}]},
		"type": "bar",
	}
	message = _("Click a {0} to see its time entries.").format(label.lower())
	return columns, data, message, chart
