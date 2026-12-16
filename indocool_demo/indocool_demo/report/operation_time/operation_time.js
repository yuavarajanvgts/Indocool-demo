frappe.query_reports["Operation Time"] = {
	filters: [
		{
			fieldname: "period",
			label: __("Period"),
			fieldtype: "Select",
			options: "Today\nLast 7 Days\nLast 30 Days\nThis Month\nThis Year\nAll Time",
			default: "Last 30 Days",
		},
		{
			fieldname: "group_by",
			label: __("Group By"),
			fieldtype: "Select",
			options: "Operation\nEmployee\nJob\nNone (every entry)",
			default: "Operation",
		},
		{ fieldname: "operation", label: __("Operation"), fieldtype: "Link", options: "Operation" },
		{ fieldname: "employee", label: __("Employee"), fieldtype: "Link", options: "Employee" },
		{ fieldname: "job", label: __("Job"), fieldtype: "Link", options: "Logbook" },
	],

	// In the ranked totals, the name is a link: click it to see that operation's (employee's, job's) time entries.
	formatter(value, row, column, data, default_formatter) {
		const group = (frappe.query_report.get_filter_value("group_by") || "").split(" ")[0];
		if (column.fieldname === "group_name" && ["Operation", "Employee", "Job"].includes(group) && data && data.group_key) {
			return `<a class="ot-drill" data-group="${group.toLowerCase()}" data-value="${frappe.utils.escape_html(data.group_key)}">${frappe.utils.escape_html(data.group_name)}</a>`;
		}
		return default_formatter(value, row, column, data);
	},

	onload(report) {
		report.page.wrapper.off("click.ot").on("click.ot", "a.ot-drill", function (e) {
			e.preventDefault();
			const { group, value } = $(this).data();
			const filter = { group_by: "None (every entry)" };
			filter[group] = value; // operation / employee / job
			report.set_filter_value(filter);
			report.refresh();
		});
	},
};
