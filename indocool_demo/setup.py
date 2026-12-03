"""Idempotent customisation for the Indocool SOP 1 prototype. Runs on install & every migrate."""
import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields
from frappe.custom.doctype.property_setter.property_setter import make_property_setter

ROLES = ["Customer Support", "Office Admin", "Production Manager", "PPC", "Section Head", "Engineering", "Warehouse", "Procurement"]


def create_roles():
	for r in ROLES:
		if not frappe.db.exists("Role", r):
			frappe.get_doc({"doctype": "Role", "role_name": r, "desk_access": 1}).insert(ignore_permissions=True)


def after_install():
	after_migrate()


def after_migrate():
	create_roles()
	remove_project_customisation()
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	setup_naming()
	setup_mr_workflow()
	setup_print_formats()
	frappe.db.commit()


CUSTOM_FIELDS = {
	"Material Request": [
		dict(fieldname="job_number", fieldtype="Link", options="Logbook", label="Job Number", insert_after="naming_series", reqd=0, in_standard_filter=1),
		dict(fieldname="mr_reason", fieldtype="Select", label="MR Purpose", insert_after="job_number",
			options="\nStock Transfer\nStock Outbound\nProcurement", in_standard_filter=1),
		dict(fieldname="section_head", fieldtype="Link", options="User", label="Section Head", insert_after="mr_reason", default="__user"),
	],
	"Work Order": [
		dict(fieldname="indocool_wo_sec", fieldtype="Section Break", label="Indocool", insert_after="project"),
		dict(fieldname="job_number", fieldtype="Link", options="Logbook", label="Job Number", insert_after="indocool_wo_sec", in_standard_filter=1),
		dict(fieldname="office_work_order", fieldtype="Link", options="Office Work Order", label="Office Work Order", insert_after="job_number"),
		dict(fieldname="dispatch_date_required", fieldtype="Date", label="Dispatch Date Required", insert_after="office_work_order"),
		dict(fieldname="indocool_wo_cb", fieldtype="Column Break", insert_after="dispatch_date_required"),
		dict(fieldname="wo_done_by", fieldtype="Link", options="User", label="WO Done By", insert_after="indocool_wo_cb", default="__user"),
		dict(fieldname="special_instruction", fieldtype="Small Text", label="Basic / Special Instruction", insert_after="wo_done_by"),
	],
}


def remove_project_customisation():
	"""Job Tracker (Project) was dropped: the Logbook entry is the job number."""
	for fn in ["indocool_sec", "job_status", "job_type", "requested_by", "indocool_cb", "equipment", "make", "model", "isc_part_no", "stock_code"]:
		name = f"Project-{fn}"
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, force=1)
	for ps in frappe.get_all("Property Setter", filters={"doc_type": "Project", "field_name": "naming_series"}, pluck="name"):
		frappe.delete_doc("Property Setter", ps, force=1)


def setup_naming():
	# Job number: 5 digits, no prefix.  MR: MR-0001
	make_property_setter("Material Request", "naming_series", "options", "MR-.####", "Text")
	make_property_setter("Material Request", "naming_series", "default", "MR-.####", "Text")


def setup_mr_workflow():
	"""SOP step 13: Production Manager approves every MR (transfer or outbound)."""
	name = "Indocool MR Approval"
	for s, style in [("Draft", "Warning"), ("Pending Approval", "Primary"), ("Approved", "Success"), ("Rejected", "Danger")]:
		if not frappe.db.exists("Workflow State", s):
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": s, "style": style}).insert(ignore_permissions=True)
	for a in ["Request Approval", "Approve", "Reject"]:
		if not frappe.db.exists("Workflow Action Master", a):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": a}).insert(ignore_permissions=True)
	if frappe.db.exists("Workflow", name):
		return
	frappe.get_doc({
		"doctype": "Workflow", "workflow_name": name, "document_type": "Material Request", "is_active": 1,
		"workflow_state_field": "workflow_state", "send_email_alert": 0,
		"states": [
			{"state": "Draft", "doc_status": "0", "allow_edit": "Section Head"},
			{"state": "Pending Approval", "doc_status": "0", "allow_edit": "Production Manager"},
			{"state": "Approved", "doc_status": "1", "allow_edit": "Production Manager"},
			{"state": "Rejected", "doc_status": "0", "allow_edit": "Section Head"},
		],
		"transitions": [
			{"state": "Draft", "action": "Request Approval", "next_state": "Pending Approval", "allowed": "Section Head"},
			{"state": "Pending Approval", "action": "Approve", "next_state": "Approved", "allowed": "Production Manager"},
			{"state": "Pending Approval", "action": "Reject", "next_state": "Rejected", "allowed": "Production Manager"},
			{"state": "Rejected", "action": "Request Approval", "next_state": "Pending Approval", "allowed": "Section Head"},
		],
	}).insert(ignore_permissions=True)


def _pf(name, doctype, html):
	if frappe.db.exists("Print Format", name):
		frappe.db.set_value("Print Format", name, "html", html)
		return
	frappe.get_doc({"doctype": "Print Format", "name": name, "doc_type": doctype, "module": "Indocool Demo", "standard": "No",
		"custom_format": 1, "print_format_type": "Jinja", "html": html}).insert(ignore_permissions=True)


STYLE = """<style>
.isc{font-family:Arial;font-size:11px}.isc table{width:100%;border-collapse:collapse}
.isc td,.isc th{border:1px solid #000;padding:4px 6px;vertical-align:top}.isc h3{text-align:center;border:2px solid #000;margin:0;padding:6px}
.isc .lbl{width:18%;font-weight:600}.isc .sec{background:#eee;font-weight:700}</style>"""


def setup_print_formats():
	_pf("ISC Office Work Order", "Office Work Order", STYLE + """<div class="isc"><h3>ISC WORK ORDER PRODUCTION - BY CUSTOMER SUPPORT</h3>
<table><tr><td class="lbl">Customer</td><td>{{ doc.customer }}</td><td class="lbl">WO Date</td><td>{{ doc.get_formatted('wo_date') }}</td></tr>
<tr><td class="lbl">Customer PO</td><td>{{ doc.customer_po_number or 'N/A' }}</td><td class="lbl">WO Done By</td><td>{{ doc.wo_done_by }}</td></tr>
<tr><td class="lbl">Location</td><td>{{ doc.location }}</td><td class="lbl">Order Description</td><td>{{ doc.order_description }}</td></tr>
<tr><td class="lbl">Job Number</td><td><b style="font-size:16px">{{ doc.job }}</b></td><td class="lbl">Delivery Required</td><td>{{ doc.delivery_required }} {{ doc.delivery_limit_date or '' }}</td></tr>
<tr><td class="lbl">Equipment</td><td>{{ doc.equipment }}</td><td class="lbl">Make / Model</td><td>{{ doc.make }} / {{ doc.model }}</td></tr>
<tr><td class="lbl">ISC Part Number</td><td>{{ doc.isc_part_number }}</td><td class="lbl">ISC Stock Code</td><td>{{ doc.isc_stock_code }}</td></tr>
<tr><td class="sec" colspan="4">Job Instruction</td></tr><tr><td colspan="4" style="height:60px">{{ doc.job_instruction or '' }}</td></tr>
<tr><td class="sec" colspan="4">Special Instruction</td></tr>
<tr><td class="lbl">Engineering</td><td colspan="3">{{ doc.engineering_instruction or '' }}</td></tr>
<tr><td class="lbl">Production</td><td colspan="3">{{ doc.production_instruction or '' }}</td></tr>
<tr><td class="lbl">Term of Payment</td><td>{{ doc.term_of_payment or 'N/A' }}</td><td class="lbl">Paint Colour</td><td>{{ doc.paint_colour or '' }}</td></tr>
<tr><td class="lbl">Final Packaging</td><td>{{ doc.final_packaging_type or '' }}</td><td class="lbl">Transport / Delivery Pt</td><td>{{ doc.final_transport_type or 'N/A' }} / {{ doc.delivery_point or 'N/A' }}</td></tr></table>
</div>""")

	_pf("ISC Production Work Order", "Work Order", STYLE + """<div class="isc"><h3>ISC WORK ORDER - BY PRODUCTION</h3>
<table><tr><td class="lbl">Work Order Date</td><td>{{ doc.get_formatted('creation') }}</td><td class="lbl">Work Order Done By</td><td>{{ doc.wo_done_by }}</td></tr>
<tr><td class="lbl">Job Number</td><td><b style="font-size:16px">{{ doc.job_number }}</b></td><td class="lbl">Dispatch Date Required</td><td>{{ doc.dispatch_date_required or '' }}</td></tr>
<tr><td class="lbl">Item</td><td>{{ doc.production_item }} - {{ doc.item_name }}</td><td class="lbl">Qty</td><td>{{ doc.qty }}</td></tr>
<tr><td class="lbl">Reason for Release</td><td colspan="3">WO FROM CUSTOMER SUPPORT {{ doc.office_work_order or '' }}</td></tr>
<tr><td class="sec" colspan="4">Basic / Special Instruction</td></tr><tr><td colspan="4" style="height:60px">{{ doc.special_instruction or '' }}</td></tr></table>
<br><table><tr><th colspan="4">Operations / Workstations</th></tr><tr><th>Operation</th><th>Workstation</th><th>Time (min)</th><th>Date Completed</th></tr>
{% for o in doc.operations %}<tr><td>{{ o.operation }}</td><td>{{ o.workstation }}</td><td>{{ o.time_in_mins }}</td><td></td></tr>{% endfor %}</table>
<br><table><tr><th colspan="4">Required Material</th></tr><tr><th>Stock Code</th><th>Description</th><th>Qty</th><th>Source Warehouse</th></tr>
{% for i in doc.required_items %}<tr><td>{{ i.item_code }}</td><td>{{ i.item_name }}</td><td>{{ i.required_qty }}</td><td>{{ i.source_warehouse }}</td></tr>{% endfor %}</table></div>""")

	_pf("ISC Pick List", "Engineering Package", STYLE + """<div class="isc"><h3>PICK LIST - NON RAW MATERIAL / NON STOCK ITEM</h3>
<table><tr><td class="lbl">Job Number</td><td>{{ doc.job }}</td><td class="lbl">Customer</td><td>{{ doc.customer }}</td></tr>
<tr><td class="lbl">Finished Item</td><td>{{ doc.item }}</td><td class="lbl">BOM</td><td>{{ doc.bom }}</td></tr></table><br>
<table><tr><th>No.</th><th>Stock Code</th><th>Description</th><th>Request</th><th>UOM</th><th>Section WH</th><th>Issue</th><th>Sign</th></tr>
{% for r in doc.pick_list %}<tr><td>{{ loop.index }}</td><td>{{ r.item_code }}</td><td>{{ r.description }}</td><td>{{ r.qty }}</td><td>{{ r.uom }}</td><td>{{ r.section_warehouse }}</td><td></td><td></td></tr>{% endfor %}</table>
<br><table><tr><th colspan="3">Drawings</th></tr>{% for d in doc.drawings %}<tr><td>{{ d.drawing_no }}</td><td>{{ d.description }}</td><td>{{ d.drawing_file or '' }}</td></tr>{% endfor %}</table></div>""")

	_pf("ISC Material Request Sheet", "Material Request", STYLE + """<div class="isc"><h3>MATERIAL REQUEST SHEET</h3>
<table><tr><td class="lbl">MR No.</td><td><b>{{ doc.name }}</b></td><td class="lbl">Job Number</td><td>{{ doc.job_number }}</td></tr>
<tr><td class="lbl">Purpose</td><td>{{ doc.mr_reason or doc.material_request_type }}</td><td class="lbl">Date</td><td>{{ doc.get_formatted('transaction_date') }}</td></tr></table><br>
<table><tr><th>No</th><th>Stock Code</th><th>Description</th><th>Request</th><th>Issue</th><th>UOM</th><th>From WH</th><th>To WH</th></tr>
{% for i in doc.items %}<tr><td>{{ loop.index }}</td><td>{{ i.item_code }}</td><td>{{ i.item_name }}</td><td>{{ i.qty }}</td><td></td><td>{{ i.uom }}</td><td>{{ i.from_warehouse or '' }}</td><td>{{ i.warehouse or '' }}</td></tr>{% endfor %}</table>
<br><table><tr><th>Approval Manager</th><th>Procurement</th><th>Inventory Control</th></tr><tr><td style="height:50px">{{ doc.workflow_state }}</td><td></td><td></td></tr></table></div>""")
