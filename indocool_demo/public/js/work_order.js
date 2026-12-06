// ISC "Work Order - By Production" fields on ERPNext's standard Work Order
frappe.ui.form.on("Work Order", {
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
