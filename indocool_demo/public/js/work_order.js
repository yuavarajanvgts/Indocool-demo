// ISC "Work Order - By Production" fields on ERPNext's standard Work Order
frappe.ui.form.on("Work Order", {
	job_number(frm) {
		if (!frm.doc.job_number) return;
		frappe.db.get_value("Logbook", frm.doc.job_number, ["stock_code", "isc_part_no"]).then((r) => {
			const lb = r.message || {};
			if (lb.stock_code && !frm.doc.production_item) frm.set_value("production_item", lb.stock_code);
			if (!frm.doc.isc_part_number) {
				frm.set_value("isc_part_number", [lb.isc_part_no, lb.stock_code].filter(Boolean).join("/"));
			}
		});
		// the Office Work Order has the same number as the job: it supplies sales person, paint, packaging, transport
		frappe.db.exists("Office Work Order", frm.doc.job_number).then((ex) => {
			if (ex && !frm.doc.office_work_order) frm.set_value("office_work_order", frm.doc.job_number);
		});
	},
	// new Work Description row: start from the job, make and model of this Work Order
	work_descriptions_add(frm, cdt, cdn) {
		frappe.model.set_value(cdt, cdn, { job: frm.doc.job_number, make: frm.doc.wo_make, model: frm.doc.wo_model });
	},
});
