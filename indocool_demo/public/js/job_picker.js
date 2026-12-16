// Job Number pickers: leave out jobs that already have a record, for doctypes that allow only one per job
// (Office Work Order, Engineering Package, Raw Material List, Blue Sheet). Picking one gave "already exists".
frappe.provide("indocool_demo");

indocool_demo.hide_used_jobs = function (frm, fieldname = "job") {
	let used = [];
	frm.set_query(fieldname, () => ({
		filters: used.length ? { name: ["not in", used] } : {},
	}));
	frappe
		.xcall("indocool_demo.jobs.used_jobs", { doctype: frm.doctype })
		.then((jobs) => {
			// A saved record keeps its own job selectable.
			used = (jobs || []).filter((j) => j !== frm.doc[fieldname]);
		});
};
