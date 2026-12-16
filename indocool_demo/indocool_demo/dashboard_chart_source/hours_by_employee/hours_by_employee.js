frappe.provide("frappe.dashboards.chart_sources");

frappe.dashboards.chart_sources["Hours by Employee"] = {
	method: "indocool_demo.indocool_demo.dashboard_chart_source.hours_by_employee.hours_by_employee.get",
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
