frappe.ui.form.on("Daily Time Sheet", {
	refresh(frm) {
		// Process dropdown lists only the operations on the row's job's Work Order
		// (the job's actual Job Card processes), so time can't be logged against an
		// operation that isn't part of the job.
		frm.set_query("operation", "entries", (doc, cdt, cdn) => {
			const row = locals[cdt][cdn];
			return {
				query: "indocool_demo.api.job_operations",
				filters: { job: row.job || "" },
			};
		});
	},
});

frappe.ui.form.on("Daily Time Sheet Entry", {
	job(frm, cdt, cdn) {
		// Clear a stale process when the job changes (it may not belong to the new job's WO).
		const row = locals[cdt][cdn];
		if (row.operation) {
			frappe.model.set_value(cdt, cdn, "operation", null);
		}
	},
});
