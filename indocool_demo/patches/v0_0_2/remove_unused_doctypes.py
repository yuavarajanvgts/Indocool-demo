import frappe

REMOVED = ["Blue Sheet", "Blue Sheet Item", "Job Summary", "Office WO Issued To", "Production WO Issued To"]
PRINT_FORMATS = ["ISC Blue Sheet", "ISC Job Summary"]


def execute():
	"""Blue Sheet, Job Summary and the 'Issued To' tables were dropped from the app: remove them (and their data) from existing sites."""
	for pf in PRINT_FORMATS:
		if frappe.db.exists("Print Format", pf):
			frappe.delete_doc("Print Format", pf, force=1, ignore_permissions=True)
	for dt in REMOVED:
		if frappe.db.exists("DocType", dt):
			frappe.delete_doc("DocType", dt, force=1, ignore_permissions=True)
	for dt in REMOVED:  # delete_doc leaves the tables of file-based doctypes behind
		frappe.db.sql_ddl(f"drop table if exists `tab{dt}`")
	frappe.db.commit()
