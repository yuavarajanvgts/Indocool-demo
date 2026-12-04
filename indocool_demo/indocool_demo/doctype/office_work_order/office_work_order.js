frappe.ui.form.on("Office Work Order", {
	refresh(frm) {
		if (frm.doc.docstatus == 1) {
			frm.add_custom_button(__("Print"), () => {
				frappe.set_route("print", frm.doctype, frm.docname);
			});
		}
	},
});
