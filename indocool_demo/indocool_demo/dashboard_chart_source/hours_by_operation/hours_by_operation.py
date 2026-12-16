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
	"""Hours by Operation: hours on submitted Daily Time Sheets for the chosen period (default last 30 days)."""
	period = (frappe.parse_json(filters) or {}).get("period") or "Last 30 Days"
	rows = hours_by("operation", period)
	# Longest third = High (red), shortest third = Low (green), the rest Medium (amber): the heavy and the quick operations stand out.
	n = len(rows)
	third = max(1, -(-n // 3)) if n else 0
	tiers = {"High": [], "Medium": [], "Low": []}
	for i, r in enumerate(rows):
		tier = "High" if i < third else "Low" if i >= n - third and n > 2 else "Medium"
		for name in tiers:
			tiers[name].append(r.hours if name == tier else 0)
	return {"labels": [r.name for r in rows], "datasets": [{"name": t, "values": v} for t, v in tiers.items()]}
