// ISC "Work Order - By Production" fields on ERPNext's standard Work Order
frappe.ui.form.on("Work Order", {
	refresh(frm) {
		isc_render_material_availability(frm);
	},

	job_number(frm) {
		if (!frm.doc.job_number) return;
		// pull the finished item from the job's stock code
		frappe.db.get_value("Logbook", frm.doc.job_number, "stock_code").then((r) => {
			const lb = r.message || {};
			if (lb.stock_code && !frm.doc.production_item) frm.set_value("production_item", lb.stock_code);
		});
		// the Office Work Order shares the job number: auto-link it
		frappe.db.exists("Office Work Order", frm.doc.job_number).then((ex) => {
			if (ex && !frm.doc.office_work_order) frm.set_value("office_work_order", frm.doc.job_number);
		});
	},
});

// Show, per required item, the required qty, qty on hand in the WIP warehouse, and qty on
// hand in that row's source warehouse — so the user can decide per item whether to raise a
// Material Request (purchase) or a Stock Entry (transfer for manufacture). Read-only panel,
// rendered above the Required Items grid; it changes no document data.
function isc_render_material_availability(frm) {
	const grid_field = frm.fields_dict.required_items;
	if (!grid_field) return;

	// Clean up any previous render so a refresh doesn't stack panels.
	grid_field.$wrapper.find(".isc-availability").remove();

	if (frm.is_new() || !(frm.doc.required_items || []).length) return;

	frappe.call({
		method: "indocool_demo.api.required_item_availability",
		args: { work_order: frm.doc.name },
		callback(r) {
			const rows = r.message || [];
			if (!rows.length) return;
			grid_field.$wrapper.find(".isc-availability").remove();
			grid_field.$wrapper.prepend(isc_availability_html(rows));
		},
	});
}

function isc_availability_html(rows) {
	const fmt = (v) => frappe.format(v || 0, { fieldtype: "Float", precision: 3 });
	const esc = frappe.utils.escape_html;

	const body = rows
		.map((d, i) => {
			const required = d.required_qty || 0;
			const wip = d.available_qty_at_wip_warehouse || 0;
			const source = d.available_qty_at_source_warehouse || 0;

			// Suggested action: WIP already covers it -> nothing to do; source covers the
			// shortfall -> transfer for manufacture; otherwise a purchase is needed.
			let action, color;
			if (wip >= required) {
				action = __("In WIP");
				color = "green";
			} else if (wip + source >= required) {
				action = __("Stock Entry (Transfer)");
				color = "blue";
			} else {
				action = __("Material Request (Purchase)");
				color = "orange";
			}

			return `
				<tr>
					<td class="text-muted">${i + 1}</td>
					<td>${esc(d.item_code || "")}${
						d.item_name && d.item_name !== d.item_code
							? `<div class="text-muted small">${esc(d.item_name)}</div>`
							: ""
					}</td>
					<td class="text-right">${fmt(required)}</td>
					<td class="text-right">${fmt(wip)}</td>
					<td class="text-right">${fmt(source)}<div class="text-muted small">${esc(
						d.source_warehouse || ""
					)}</div></td>
					<td><span class="indicator-pill ${color}">${action}</span></td>
				</tr>`;
		})
		.join("");

	return `
		<div class="isc-availability form-dashboard-section" style="margin-bottom: 12px;">
			<div class="section-head" style="font-weight:600; margin-bottom:6px;">
				${__("Material Availability")}
				<span class="text-muted small">${__(
					"— required vs. stock on hand, to choose transfer or purchase"
				)}</span>
			</div>
			<table class="table table-bordered" style="margin:0; font-size: var(--text-sm);">
				<thead>
					<tr>
						<th style="width:40px;">${__("No.")}</th>
						<th>${__("Item")}</th>
						<th class="text-right" style="width:110px;">${__("Required Qty")}</th>
						<th class="text-right" style="width:140px;">${__("Qty in WIP Warehouse")}</th>
						<th class="text-right" style="width:160px;">${__("Qty in Source Warehouse")}</th>
						<th style="width:220px;">${__("Suggested Action")}</th>
					</tr>
				</thead>
				<tbody>${body}</tbody>
			</table>
		</div>`;
}
