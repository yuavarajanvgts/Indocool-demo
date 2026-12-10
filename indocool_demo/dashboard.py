"""Server-side helpers for the Indocool Demo workspace dashboard."""
import frappe
from frappe.utils import getdate, nowdate

# Logbook statuses that mean the job is no longer open
CLOSED_STATUSES = (
	"Finished", "Finished - Not Stored", "Finished - ISC Stock", "Finished - Warranty", "Finished - Others",
	"Lost", "Lost - writen off", "Transferred To New J/n",
)


@frappe.whitelist()
def overdue_jobs(filters=None):
	"""Number card: open jobs whose Job Date + Est. Dispatch Days is already in the past."""
	rows = frappe.db.sql(
		"""select name from `tabLogbook`
		where status not in %(closed)s
			and ifnull(est_dispatch_days, 0) > 0
			and date_add(log_date, interval est_dispatch_days day) < %(today)s
		order by log_date limit 200""",
		{"closed": CLOSED_STATUSES, "today": getdate(nowdate())},
	)
	names = [r[0] for r in rows]
	return {
		"value": len(names),
		"fieldtype": "Int",
		"route": ["List", "Logbook"],
		"route_options": {"name": ["in", names]} if names else {},
	}
