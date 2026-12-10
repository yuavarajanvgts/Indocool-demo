frappe.provide("frappe.dashboards.chart_sources");

frappe.dashboards.chart_sources["Estimated vs Actual Cost"] = {
	method: "indocool_demo.indocool_demo.dashboard_chart_source.estimated_vs_actual_cost.estimated_vs_actual_cost.get",
	filters: [],
};
