// Operation Time dashboard: click a bar (or donut slice) to open the matching time entries in the Operation Time report.
// Frappe's charts do not pass clicks on to the page, but the hover tooltip is an ordinary element naming the bar under the
// pointer, so a click reads that name and opens the report filtered to it.
(() => {
	const CHARTS = {
		"Hours by Operation": "operation",
		"Operation Time Share": "operation",
		"Hours by Employee": "employee",
		"Top Jobs by Hours": "job",
	};
	const PERIOD = "Last 30 Days"; // what the charts show until their Period filter is changed

	const style = document.createElement("style");
	style.textContent = Object.keys(CHARTS)
		.map((name) => `.widget[data-widget-name="${name}"] svg { cursor: pointer; }`)
		.join("\n");
	document.head.appendChild(style);

	// The bar's name: the tooltip's heading, or for a donut the slice's name.
	function hovered_name() {
		const tip = document.querySelector('[data-slot="chart-tooltip"]');
		if (!tip) return null;
		const heading = tip.querySelector(".text-ink-gray-5");
		const text = ((heading && heading.textContent) || "").trim();
		if (text) return text;
		const first = tip.querySelector(".truncate");
		return first ? first.textContent.trim() : null;
	}

	function open_report(kind, value) {
		const options = { period: PERIOD, group_by: "None (every entry)" };
		options[kind] = value;
		frappe.set_route("query-report", "Operation Time", options);
	}

	function drill(kind, name) {
		if (kind !== "employee") return open_report(kind, name);
		// The chart shows the employee's name; the report filters on the employee ID.
		frappe.db.get_value("Employee", { employee_name: name }, "name").then((r) => {
			const id = r.message && r.message.name;
			if (id) open_report("employee", id);
			else frappe.show_alert({ message: __("Could not find employee {0}", [name]), indicator: "orange" });
		});
	}

	document.addEventListener("click", (e) => {
		const target = e.target;
		const widget = target && target.closest && target.closest(".widget[data-widget-name]");
		if (!widget || !target.closest("svg")) return;
		const kind = CHARTS[widget.dataset.widgetName];
		if (!kind) return;
		const name = hovered_name();
		if (!name || name === "Not set" || /^Others \(/.test(name)) return; // nothing single to open
		drill(kind, name);
	});

	window.indocool_chart_drill = { hovered_name, drill }; // for testing
})();
