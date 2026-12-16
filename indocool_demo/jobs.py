"""Helpers for the Job Number pickers."""
import frappe

# Doctypes that allow only one record per job (named by the job, or BS-<job>), and the field holding it.
ONE_PER_JOB = {
	"Office Work Order": "job",
	"Engineering Package": "job",
	"Raw Material List": "job",
	"Blue Sheet": "job",
}


@frappe.whitelist()
def used_jobs(doctype):
	"""Jobs that already have a record of `doctype`, so its Job Number picker can leave them out."""
	field = ONE_PER_JOB.get(doctype)
	if not field:
		frappe.throw(frappe._("{0} is not limited to one record per job.").format(doctype))
	frappe.has_permission(doctype, "create", throw=True)
	return frappe.get_all(doctype, filters={field: ["is", "set"]}, pluck=field)
