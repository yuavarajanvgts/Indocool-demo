frappe.ui.form.on("Logbook", {
	refresh(frm) {
		if (frm.is_new()) return;
		const job = frm.doc.name;
		frm.add_custom_button(__("Office Work Order (Step 4)"), () => {
			frappe.call("indocool_demo.api.create_office_wo", { job }).then((r) =>
				frappe.set_route("Form", "Office Work Order", r.message));
		}, __("Job Flow"));
		frm.add_custom_button(__("Engineering Package (Step 6)"), () => {
			frappe.db.exists("Engineering Package", job).then((ex) => {
				if (ex) frappe.set_route("Form", "Engineering Package", job);
				else frappe.new_doc("Engineering Package", { job, item: frm.doc.stock_code });
			});
		}, __("Job Flow"));
		frm.add_custom_button(__("Production Work Order (Step 7)"), () => {
			frappe.new_doc("Work Order", { job_number: job, production_item: frm.doc.stock_code });
		}, __("Job Flow"));
		frm.add_custom_button(__("Material Request (Step 10/12)"), () => {
			frappe.new_doc("Material Request", { job_number: job });
		}, __("Job Flow"));
		if (!(frm.doc.status || "").startsWith("Finished")) {
			frm.add_custom_button(__("Collect & Complete Job (Step 16-17)"), () => {
				frappe.call("indocool_demo.api.complete_job", { job }).then(() => frm.reload_doc());
			}, __("Job Flow"));
		}
		frm.dashboard.add_comment(__("Documents of this job: see Connections below"), "blue", true);
	},
});
