import frappe

# custom Production Work Order field -> field of ERPNext's Work Order
FIELD_MAP = {
	"wo_date": "wo_date", "wo_done_by": "wo_done_by", "customer": "wo_customer", "dispatch_date_required": "dispatch_date_required",
	"item_description": "wo_item_description", "equipment": "wo_equipment", "make": "wo_make", "model": "wo_model",
	"isc_part_number": "isc_part_number", "revision": "wo_revision", "sales_person": "wo_sales_person", "cust_contact_name": "cust_contact_name",
	"reason_for_release": "reason_for_release", "basic_instruction": "basic_instruction", "special_instruction": "special_instruction",
	"paint_colour": "wo_paint_colour", "direct_purchase_from": "direct_purchase_from", "po_out_to_suppliers": "po_out_to_suppliers",
	"purchased_goods_expected_date": "purchased_goods_expected_date", "final_packaging_type": "wo_final_packaging",
	"final_transport_type": "wo_final_transport", "availability_required": "availability_required",
	"availability_limit_date": "availability_limit_date", "office_work_order": "office_work_order",
}


def execute():
	"""ERPNext's own Work Order is now the Production Work Order. Copy whatever the custom 'Production Work Order' doctype holds
	onto the Work Order of the same job, then remove the custom doctype. Nothing is deleted unless every record was moved."""
	if not frappe.db.exists("DocType", "Production Work Order"):
		return
	if frappe.db.table_exists("Production Work Order"):
		records = frappe.db.sql("select * from `tabProduction Work Order`", as_dict=True)
		targets, no_target = {}, []
		for p in records:
			wo = frappe.db.get_value("Work Order", {"job_number": p.job}) or p.get("manufacturing_work_order")
			if wo and frappe.db.exists("Work Order", wo):
				targets[p.name] = wo
			else:
				no_target.append(p.name)
		if no_target:
			frappe.throw("Production Work Order(s) for job {0} have no ERPNext Work Order yet. Create the Work Order for each job "
				"(or delete these records) and run bench migrate again; nothing was removed.".format(", ".join(no_target)))

		for p in records:
			wo = targets[p.name]
			cur = frappe.db.get_value("Work Order", wo, list(FIELD_MAP.values()), as_dict=True)
			vals = {}
			for pf, wf in FIELD_MAP.items():
				old, new = p.get(pf), cur.get(wf)
				if old not in (None, "") and (new in (None, "") or (new == "N/A" and old != "N/A")):
					vals[wf] = old
			if vals:
				frappe.db.set_value("Work Order", wo, vals, update_modified=False)
			if not frappe.db.exists("Production WO Work Description", {"parent": wo, "parenttype": "Work Order"}):
				for r in frappe.db.sql("select * from `tabProduction WO Work Description` where parent=%s and parenttype='Production Work Order' order by idx",
						p.name, as_dict=True):
					row = frappe.get_doc({**{k: v for k, v in r.items() if k not in ("name", "parent", "parenttype", "parentfield")},
						"doctype": "Production WO Work Description", "parent": wo, "parenttype": "Work Order", "parentfield": "work_descriptions"})
					row.name = frappe.generate_hash(length=10)
					row.db_insert()

	# links, shortcuts and print formats that pointed at the custom doctype
	for cf in ("Work Order-production_work_order",):
		if frappe.db.exists("Custom Field", cf):
			frappe.delete_doc("Custom Field", cf, force=1, ignore_permissions=True)
	frappe.db.delete("Workspace Shortcut", {"link_to": "Production Work Order"})
	if frappe.db.exists("Workspace", "Manufacturing"):
		import json
		content = json.loads(frappe.db.get_value("Workspace", "Manufacturing", "content") or "[]")
		content = [b for b in content if b.get("data", {}).get("shortcut_name") != "Production Work Order"]
		frappe.db.set_value("Workspace", "Manufacturing", "content", json.dumps(content), update_modified=False)
	if frappe.db.exists("Print Format", "ISC Work Order (Production)"):
		frappe.delete_doc("Print Format", "ISC Work Order (Production)", force=1, ignore_permissions=True)
	if frappe.db.exists("Print Format", "ISC Production Work Order"):  # keep it: it now belongs to Work Order
		frappe.db.set_value("Print Format", "ISC Production Work Order", "doc_type", "Work Order")

	frappe.db.delete("Production WO Work Description", {"parenttype": "Production Work Order"})
	frappe.delete_doc("DocType", "Production Work Order", force=1, ignore_permissions=True)
	frappe.db.sql_ddl("drop table if exists `tabProduction Work Order`")
	frappe.db.commit()
