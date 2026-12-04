import frappe
from frappe.utils import now

OLD_PWO_COLUMNS = ["cooler_description", "date_commenced", "date_completed_wd", "completed_by", "signature", "date_complete",
	"is_service", "is_fabrication"]


def execute():
	"""One row in Production Work Order > Work Description for every old standalone Work Description record
	(and for work details that were typed straight into the old Production Work Order fields). Direct inserts, so
	submitted Production Work Orders work too."""
	if not (frappe.db.table_exists("Production Work Order") and frappe.db.table_exists("Production WO Work Description")):
		return

	old_wd = {}
	if frappe.db.table_exists("Work Description"):
		for w in frappe.db.sql("select * from `tabWork Description`", as_dict=True):
			lines = []
			if frappe.db.table_exists("Work Description Line"):
				lines = frappe.db.sql_list("select description from `tabWork Description Line` where parent=%s order by idx", w.name)
			w["lines"] = [x for x in lines if x]
			old_wd[w.job] = w

	cols = [c for c in OLD_PWO_COLUMNS if frappe.db.has_column("Production Work Order", c)]
	has_old_lines = frappe.db.table_exists("Production WO Work Line")

	for p in frappe.db.sql("select name, job, docstatus, make, model from `tabProduction Work Order`", as_dict=True):
		if frappe.db.exists("Production WO Work Description", {"parent": p.name, "parenttype": "Production Work Order"}):
			continue  # already moved

		row = {}
		wd = old_wd.get(p.job)
		if wd:
			row = {"job_type": wd.job_type, "make": wd.make, "model": wd.model, "cooler_description": wd.cooler_description,
				"date_commenced": wd.date_commenced, "date_completed": wd.date_completed, "completed_by": wd.completed_by,
				"signature": wd.signature, "date_complete": wd.date_complete, "work_carried_out": "\n".join(wd.lines)}

		# work details typed into the old Production Work Order fields -> fill whatever the Work Description did not have
		old = frappe.db.sql(f"select {', '.join('`%s`' % c for c in cols)} from `tabProduction Work Order` where name=%s", p.name, as_dict=True)[0] if cols else {}
		lines = frappe.db.sql_list("select description from `tabProduction WO Work Line` where parent=%s and parenttype='Production Work Order' order by idx", p.name) if has_old_lines else []
		mapped = {"cooler_description": old.get("cooler_description"), "date_commenced": old.get("date_commenced"),
			"date_completed": old.get("date_completed_wd"), "completed_by": old.get("completed_by"), "signature": old.get("signature"),
			"date_complete": old.get("date_complete"), "work_carried_out": "\n".join(x for x in lines if x)}
		if old.get("is_service") and not old.get("is_fabrication"):
			mapped["job_type"] = "Service"
		elif old.get("is_fabrication"):
			mapped["job_type"] = "Fabrication"
		has_old = any(mapped.get(k) for k in ("cooler_description", "date_commenced", "date_completed", "completed_by", "signature",
			"date_complete", "work_carried_out"))
		if not wd and not has_old:
			continue
		for k, v in mapped.items():
			if v and not row.get(k):
				row[k] = v

		row.setdefault("job_type", "Fabrication")
		row["job"] = p.job
		row["make"] = row.get("make") or p.make
		row["model"] = row.get("model") or p.model
		child = frappe.get_doc({"doctype": "Production WO Work Description", "parent": p.name, "parenttype": "Production Work Order",
			"parentfield": "work_descriptions", "idx": 1, **row})
		child.name = frappe.generate_hash(length=10)
		child.owner = child.modified_by = "Administrator"
		child.creation = child.modified = now()
		child.docstatus = p.docstatus
		child.db_insert()
	frappe.db.commit()
