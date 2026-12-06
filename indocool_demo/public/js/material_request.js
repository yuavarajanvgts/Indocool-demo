// ISC: when a Job Number is selected and the items table is still empty,
// auto-populate the items from the job (Engineering Package pick list, else the finished-item BOM).
frappe.ui.form.on("Material Request", {
	job_number(frm) {
		if (!frm.doc.job_number) return;
		// don't overwrite a table the user has already filled
		const has_items = (frm.doc.items || []).some((r) => r.item_code);
		if (has_items) return;

		frappe.call({
			method: "indocool_demo.api.mr_items_for_job",
			args: { job: frm.doc.job_number },
			freeze: true,
			freeze_message: __("Loading items from job…"),
			callback(r) {
				const rows = r.message || [];
				if (!rows.length) {
					frappe.show_alert({ message: __("No items found for this job"), indicator: "orange" });
					return;
				}
				frm.clear_table("items");
				rows.forEach((d) => {
					const row = frm.add_child("items", {
						item_code: d.item_code,
						qty: d.qty,
						schedule_date: frm.doc.schedule_date || frappe.datetime.nowdate(),
					});
					if (d.uom) row.uom = d.uom;
					if (d.warehouse) row.warehouse = d.warehouse;
				});
				frm.refresh_field("items");
				frappe.show_alert({
					message: __("Loaded {0} item(s) from job {1}", [rows.length, frm.doc.job_number]),
					indicator: "green",
				});
			},
		});
	},
});
