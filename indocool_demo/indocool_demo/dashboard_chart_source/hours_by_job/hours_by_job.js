frappe.provide("frappe.dashboards.chart_sources");

frappe.dashboards.chart_sources["Hours by Job"] = {
	method: "indocool_demo.indocool_demo.dashboard_chart_source.hours_by_job.hours_by_job.get",
	filters: [
		{
			fieldname: "period",
			label: __("Period"),
			fieldtype: "Select",
			options: "Last 7 Days\nLast 30 Days\nThis Month\nThis Year\nAll Time",
			default: "Last 30 Days",
		},
	],
};
