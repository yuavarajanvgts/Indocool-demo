frappe.ui.form.on("Blue Sheet", {
	onload(frm) {
		indocool_demo.hide_used_jobs(frm);
	},
	refresh(frm) {
		if (!frm.doc.__islocal && frm.doc.docstatus === 0) {
			frm.add_custom_button(__("Populate from Job"), () => {
				frm.call("populate_from_job").then(() => {
					frm.reload_doc();
					frappe.show_alert({ message: __("Materials loaded from the job"), indicator: "green" });
				});
			});
		}
	},
});
