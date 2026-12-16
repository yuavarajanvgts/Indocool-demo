frappe.ui.form.on("Office Work Order", {
	onload(frm) {
		indocool_demo.hide_used_jobs(frm);
	},
	refresh(frm) {
		if (frm.doc.docstatus == 1) {
			frm.add_custom_button(__("Print"), () => {
				frappe.set_route("print", frm.doctype, frm.docname);
			});
		}
	},
	job(frm) {
		// On Job Number select: read the customer (CUS-####) from the Logbook,
		// then show the customer's NAME in customer_name and the id in customer_number.
		if (!frm.doc.job) {
			frm.set_value("customer_name", null);
			frm.set_value("customer_number", null);
			return;
		}
		frappe.db.get_value("Logbook", frm.doc.job, "customer").then((r) => {
			const cust = r.message && r.message.customer; // customer id, e.g. CUS-0001
			if (!cust) {
				frm.set_value("customer_name", null);
				frm.set_value("customer_number", null);
				return;
			}
			frm.set_value("customer_number", cust);
			frappe.db.get_value("Customer", cust, "customer_name").then((r2) => {
				frm.set_value("customer_name", (r2.message && r2.message.customer_name) || cust);
			});
		});
	},
});
