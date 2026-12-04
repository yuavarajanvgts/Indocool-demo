import frappe

REMOVED = ["Work Description", "Work Description Line", "Production WO Work Line"]


def execute():
	"""Runs after move_work_description_into_pwo: the standalone Work Description doctypes are no longer part of the app."""
	if frappe.db.exists("Print Format", "ISC Work Description"):
		frappe.delete_doc("Print Format", "ISC Work Description", force=1, ignore_permissions=True)
	for dt in REMOVED:
		if frappe.db.exists("DocType", dt):
			frappe.delete_doc("DocType", dt, force=1, ignore_permissions=True)
	for dt in REMOVED:  # delete_doc leaves the tables of file-based doctypes behind
		frappe.db.sql_ddl(f"drop table if exists `tab{dt}`")
	frappe.db.commit()
