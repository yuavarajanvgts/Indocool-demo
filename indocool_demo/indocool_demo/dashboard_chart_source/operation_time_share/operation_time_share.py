import frappe

from indocool_demo.time_dashboard import hours_by


@frappe.whitelist()
def get(
	chart_name=None,
	chart=None,
	no_cache=None,
	filters=None,
	from_date=None,
	to_date=None,
	timespan=None,
	time_interval=None,
	heatmap_year=None,
):
	"""Operation Time Share: hours on submitted Daily Time Sheets for the chosen period (default last 30 days)."""
	period = (frappe.parse_json(filters) or {}).get("period") or "Last 30 Days"
	rows = hours_by("operation", period)
	return {"labels": [r.name for r in rows], "datasets": [{"name": "Hours", "values": [r.hours for r in rows]}]}
