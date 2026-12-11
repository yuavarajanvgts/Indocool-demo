import frappe

# Blue Sheet and Job Summary were later reinstated, so they are NOT removed here anymore.
REMOVED = ["Office WO Issued To", "Production WO Issued To"]
PRINT_FORMATS = []


def execute():
	"""The 'Issued To' child tables were dropped from the app: remove them from existing sites.
	(Blue Sheet and Job Summary are reinstated elsewhere, so they are intentionally kept.)"""
	for pf in PRINT_FORMATS:
		if frappe.db.exists("Print Format", pf):
			frappe.delete_doc("Print Format", pf, force=1, ignore_permissions=True)
	for dt in REMOVED:
		if frappe.db.exists("DocType", dt):
			frappe.delete_doc("DocType", dt, force=1, ignore_permissions=True)
	for dt in REMOVED:  # delete_doc leaves the tables of file-based doctypes behind
		frappe.db.sql_ddl(f"drop table if exists `tab{dt}`")
	frappe.db.commit()
