import frappe


def execute():
	"""Purchase Orders created before the Job # field existed: take it from the Material Request of their items."""
	frappe.reload_doc("buying", "doctype", "purchase_order")
	if not frappe.db.has_column("Purchase Order", "job_number"):
		# the Job # custom field ships as a fixture, which normally syncs after patches run
		from frappe.utils.fixtures import sync_fixtures

		sync_fixtures(app="indocool_demo")
	for po in frappe.get_all("Purchase Order", filters={"job_number": ["is", "not set"]}, pluck="name"):
		mrs = frappe.get_all("Purchase Order Item", filters={"parent": po, "material_request": ["is", "set"]},
			pluck="material_request", distinct=True)
		if not mrs:
			continue
		jobs = {j for j in frappe.get_all("Material Request", filters={"name": ["in", mrs]}, pluck="job_number") if j}
		if len(jobs) == 1:
			frappe.db.set_value("Purchase Order", po, "job_number", jobs.pop(), update_modified=False)
