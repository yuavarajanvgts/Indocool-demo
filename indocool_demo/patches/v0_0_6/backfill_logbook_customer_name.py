import frappe


def execute():
	"""Logbook got a Customer Name field (fetched from the customer). Fill it for the jobs that already exist."""
	frappe.reload_doc("indocool_demo", "doctype", "logbook")
	frappe.db.sql(
		"""update `tabLogbook` l join `tabCustomer` c on c.name = l.customer
		set l.customer_name = c.customer_name
		where ifnull(l.customer_name, '') = ''"""
	)
