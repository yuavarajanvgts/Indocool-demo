const BS_METHOD = "indocool_demo.indocool_demo.doctype.blue_sheet.blue_sheet.get_materials";

frappe.ui.form.on("Blue Sheet", {
	// Materials are fetched ONLY when the Job # is changed (a new sheet, or the user picks another job).
	// Opening/refreshing a saved Blue Sheet never fires this, so saved or hand-edited rows are left alone.
	job(frm) {
		if (!frm.doc.job) {
			frm.clear_table("items");
			frm.refresh_field("items");
			bs_totals(frm);
			return;
		}
		bs_fetch_materials(frm);
	},

	exchange_rate: (frm) => bs_totals(frm),
});

frappe.ui.form.on("Blue Sheet Item", {
	total_qty: (frm, cdt, cdn) => bs_row_total(frm, cdt, cdn),
	unit_cost: (frm, cdt, cdn) => bs_row_total(frm, cdt, cdn),
	items_remove: (frm) => bs_totals(frm),
});

function bs_fetch_materials(frm) {
	const job = frm.doc.job;
	frappe.call({
		method: BS_METHOD,
		args: { job },
		freeze: true,
		freeze_message: __("Fetching materials..."),
	}).then((r) => {
		if (frm.doc.job !== job) return; // the user changed the job while this was loading
		const rows = r.message || [];
		frm.clear_table("items"); // replaced silently, no confirmation
		rows.forEach((row) => frm.add_child("items", row));
		frm.refresh_field("items");
		bs_totals(frm);
		if (rows.length) {
			frappe.show_alert({ message: __("{0} materials fetched", [rows.length]), indicator: "green" }, 3);
		} else {
			frappe.show_alert({ message: __("No materials found for Job {0}", [job]), indicator: "orange" }, 5);
		}
	});
}

function bs_row_total(frm, cdt, cdn) {
	const row = locals[cdt][cdn];
	frappe.model.set_value(cdt, cdn, "total_cost", flt(row.total_qty) * flt(row.unit_cost));
	bs_totals(frm);
}

function bs_totals(frm) {
	let total = 0, qty = 0;
	(frm.doc.items || []).forEach((r) => {
		r.total_cost = flt(r.total_qty) * flt(r.unit_cost);
		total += r.total_cost;
		qty += flt(r.total_qty);
	});
	const usd = flt(frm.doc.exchange_rate) > 0 ? total / flt(frm.doc.exchange_rate) : 0;
	frm.set_value({ total_qty: qty, sub_total: total, grand_total: total, total_usd: usd });
	frm.refresh_field("items");
}
