function set_default_bom(frm, force) {
	if (!frm.doc.item) return;
	if (frm.doc.bom && !force) return;
	// Auto-select the default (else any active) BOM for the finished item
	frappe.db.get_value("BOM", { item: frm.doc.item, is_active: 1, is_default: 1 }, "name").then((r) => {
		if (r.message && r.message.name) {
			frm.set_value("bom", r.message.name);
			return;
		}
		frappe.db.get_value("BOM", { item: frm.doc.item, is_active: 1 }, "name").then((r2) => {
			if (r2.message && r2.message.name) frm.set_value("bom", r2.message.name);
		});
	});
}

frappe.ui.form.on("Engineering Package", {
	onload(frm) {
		indocool_demo.hide_used_jobs(frm);
	},
	refresh(frm) {
		if (frm.doc.__islocal) return;
		frm.add_custom_button(__("Check Availability (Step 9)"), () => {
			frm.call("check_availability").then((r) => {
				frappe.show_alert({
					message: r.message ? __("All pick-list material is available") : __("Some material is short"),
					indicator: r.message ? "green" : "orange",
				});
				frm.reload_doc();
			});
		}, __("Section Head"));
		frm.add_custom_button(__("Create MR - Stock Transfer (Step 10)"), () => {
			frm.call("create_transfer_mr").then((r) => {
				if (r.message) frappe.set_route("Form", "Material Request", r.message);
			});
		}, __("Section Head"));
		if (frm.doc.docstatus == 1) {
			frm.add_custom_button(__("Create Production Work Order (Step 7)"), () => {
				frappe.db.get_value("Work Order", { job_number: frm.doc.job }, "name").then((r) => {
					const name = r.message && r.message.name;
					if (name) frappe.set_route("Form", "Work Order", name);
					else frappe.new_doc("Work Order", { job_number: frm.doc.job, production_item: frm.doc.item, bom_no: frm.doc.bom });
				});
			}, __("PPC"));
		}
	},
	job(frm) {
		if (frm.doc.job && !frm.doc.item) {
			frappe.db.get_value("Logbook", frm.doc.job, "stock_code").then((r) => {
				if (r.message && r.message.stock_code) {
					frm.set_value("item", r.message.stock_code).then(() => set_default_bom(frm));
				}
			});
		}
	},
	item(frm) {
		set_default_bom(frm, true);
	},
	bom(frm) {
		if (!frm.doc.bom || (frm.doc.pick_list || []).length) return;
		frappe.db.get_doc("BOM", frm.doc.bom).then((bom) => {
			(bom.items || []).forEach((i) => {
				frm.add_child("pick_list", {
					item_code: i.item_code, description: i.item_name, qty: i.qty, uom: i.uom,
					section_warehouse: i.source_warehouse,
				});
			});
			frm.refresh_field("pick_list");
		});
	},
});
