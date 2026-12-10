import frappe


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
	"""Estimated vs actual cost per category, summed over all submitted Final Job Summaries."""
	rows = frappe.db.sql(
		"""select cv.category, sum(cv.estimated) as estimated, sum(cv.actual) as actual
		from `tabJob Summary Cost Variance` cv
		inner join `tabJob Summary` js on js.name = cv.parent
		where js.docstatus = 1 and js.summary_type = 'Final'
		group by cv.category order by cv.category""",
		as_dict=True,
	)
	return {
		"labels": [r.category for r in rows],
		"datasets": [
			{"name": "Estimated", "values": [r.estimated or 0 for r in rows]},
			{"name": "Actual", "values": [r.actual or 0 for r in rows]},
		],
	}
