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
	remove_old_work_order_fields()
	create_custom_fields(CUSTOM_FIELDS, ignore_validate=True)
	setup_naming()
	setup_mr_workflow()
	setup_print_formats()
	seed_letter_head()
	frappe.db.commit()


def seed_letter_head():
	# seed once; don't overwrite if a real logo was swapped in later via branding.set_logo
	if not frappe.db.exists("Letter Head", "Indocool"):
		from indocool_demo import branding
		branding.setup_letter_head()


CUSTOM_FIELDS = {
	"Work Order": [  # the ISC "Work Order - By Production" form, as a tab of ERPNext's own Work Order
		dict(fieldname='isc_wo_tab', fieldtype='Tab Break', insert_after='required_items', label='ISC Work Order'),
		dict(fieldname='isc_sec_details', fieldtype='Section Break', insert_after='isc_wo_tab', label='Work Order Details'),
		dict(fieldname='wo_date', fieldtype='Date', insert_after='isc_sec_details', label='Work Order Date', reqd=1, default='Today'),
		dict(fieldname='wo_done_by', fieldtype='Link', insert_after='wo_date', label='Work Order Done By', options='User', default='__user'),
		dict(fieldname='job_number', fieldtype='Link', insert_after='wo_done_by', label='Job Number / Stock Code No.', options='Logbook', reqd=1, in_standard_filter=1),
		dict(fieldname='wo_customer', fieldtype='Link', insert_after='job_number', label='Customer', options='Customer', fetch_from='job_number.customer', fetch_if_empty=1),
		dict(fieldname='dispatch_date_required', fieldtype='Date', insert_after='wo_customer', label='Dispatch Date Required'),
		dict(fieldname='wo_item_description', fieldtype='Data', insert_after='dispatch_date_required', label='Item Description', fetch_from='job_number.description', fetch_if_empty=1),
		dict(fieldname='wo_equipment', fieldtype='Data', insert_after='wo_item_description', label='Equipment', fetch_from='job_number.equipment', fetch_if_empty=1),
		dict(fieldname='wo_make', fieldtype='Data', insert_after='wo_equipment', label='Make', fetch_from='job_number.make', fetch_if_empty=1),
		dict(fieldname='wo_model', fieldtype='Data', insert_after='wo_make', label='Model', fetch_from='job_number.model', fetch_if_empty=1),
		dict(fieldname='isc_part_number', fieldtype='Data', insert_after='wo_model', label='ISC Part Number / Stock Code'),
		dict(fieldname='isc_cb1', fieldtype='Column Break', insert_after='isc_part_number'),
		dict(fieldname='wo_revision', fieldtype='Int', insert_after='isc_cb1', label='Rev (Fill in: 0,1,2, etc)', default='0'),
		dict(fieldname='wo_sales_person', fieldtype='Data', insert_after='wo_revision', label='Sales Person', fetch_from='office_work_order.sales_person', fetch_if_empty=1),
		dict(fieldname='cust_contact_name', fieldtype='Data', insert_after='wo_sales_person', label='Cust Contact Name'),
		dict(fieldname='isc_sec_reason', fieldtype='Section Break', insert_after='cust_contact_name', label='Reason for Release Work Order'),
		dict(fieldname='reason_for_release', fieldtype='Small Text', insert_after='isc_sec_reason', label='Reason for Release Work Order', default='WO FROM CUSTOMER SUPPORT'),
		dict(fieldname='isc_sec_basic', fieldtype='Section Break', insert_after='reason_for_release', label='Basic Instructions'),
		dict(fieldname='basic_instruction', fieldtype='Text', insert_after='isc_sec_basic', label='Basic Instructions'),
		dict(fieldname='isc_sec_special', fieldtype='Section Break', insert_after='basic_instruction', label='Special Instruction'),
		dict(fieldname='special_instruction', fieldtype='Text', insert_after='isc_sec_special', label='Special Instruction'),
		dict(fieldname='isc_sec_purchase', fieldtype='Section Break', insert_after='special_instruction', label='Paint, Purchasing & Packaging'),
		dict(fieldname='wo_paint_colour', fieldtype='Data', insert_after='isc_sec_purchase', label='Paint Colour', default='N/A', fetch_from='office_work_order.paint_colour', fetch_if_empty=1),
		dict(fieldname='direct_purchase_from', fieldtype='Data', insert_after='wo_paint_colour', label='Direct Purchase from', default='N/A'),
		dict(fieldname='po_out_to_suppliers', fieldtype='Data', insert_after='direct_purchase_from', label='Purchase Order # out to suppliers', default='N/A'),
		dict(fieldname='purchased_goods_expected_date', fieldtype='Date', insert_after='po_out_to_suppliers', label='Purchased Goods expected Date'),
		dict(fieldname='wo_final_packaging', fieldtype='Data', insert_after='purchased_goods_expected_date', label='Final Packaging Type suit Transport', default='N/A', fetch_from='office_work_order.final_packaging_type', fetch_if_empty=1),
		dict(fieldname='wo_final_transport', fieldtype='Data', insert_after='wo_final_packaging', label='Final Transport Type', default='N/A', fetch_from='office_work_order.final_transport_type', fetch_if_empty=1),
		dict(fieldname='isc_cb2', fieldtype='Column Break', insert_after='wo_final_transport'),
		dict(fieldname='availability_required', fieldtype='Select', insert_after='isc_cb2', label='Availability Required', options='\\nUrgent - Work Through\\nSame Day\\nNext Day\\nLimit\\nNo Limit'),
		dict(fieldname='availability_limit_date', fieldtype='Date', insert_after='availability_required', label='Limit Date', depends_on="eval:doc.availability_required=='Limit'"),
		dict(fieldname='isc_sec_note', fieldtype='Section Break', insert_after='availability_limit_date', label='Note'),
		dict(fieldname='wo_note', fieldtype='Small Text', insert_after='isc_sec_note', label='Note', read_only=1, default='All Direct purchase cooler or components must be weighed, net weight and packaged weights given to Engineering also. Net and gross weights written on Work Description. Final packaged weight print out stapled to Blank sheet in Dispatch Docs.'),
		dict(fieldname='isc_sec_workdesc', fieldtype='Section Break', insert_after='wo_note', label='Work Description'),
		dict(fieldname='work_descriptions', fieldtype='Table', insert_after='isc_sec_workdesc', label='Work Description', options='Production WO Work Description', allow_on_submit=1),
		dict(fieldname='isc_sec_links', fieldtype='Section Break', insert_after='work_descriptions', label='Links', collapsible=1),
		dict(fieldname='office_work_order', fieldtype='Link', insert_after='isc_sec_links', label='Office Work Order', options='Office Work Order'),
	],
	"Material Request": [
		dict(fieldname="job_number", fieldtype="Link", options="Logbook", label="JN (Job Number)", insert_after="naming_series", reqd=0, in_standard_filter=1),
		dict(fieldname="mr_reason", fieldtype="Select", label="MR Purpose", insert_after="job_number",
			options="\nStock Transfer\nStock Outbound\nProcurement", in_standard_filter=1),
		dict(fieldname="section_head", fieldtype="Link", options="User", label="Section Head", insert_after="mr_reason", default="__user"),
		dict(fieldname="mr_sheet_sec", fieldtype="Section Break", label="Material Request Sheet", insert_after="section_head", hidden=1),
		dict(fieldname="mr_customer", fieldtype="Link", options="Customer", label="Customer", insert_after="mr_sheet_sec", fetch_from="job_number.customer"),
		dict(fieldname="mr_description", fieldtype="Data", label="Description", insert_after="mr_customer"),
		dict(fieldname="mr_department", fieldtype="Select", label="Department", insert_after="mr_description",
			options="\nWorkshop/Production\nSales/Marketing\nEngineering\nOffice/QHSE"),
		dict(fieldname="mr_cb", fieldtype="Column Break", insert_after="mr_department"),
		dict(fieldname="mr_branch_location", fieldtype="Data", label="Indocool Branch Location", insert_after="mr_cb", default="Bogor"),
		dict(fieldname="mr_allocation", fieldtype="Select", label="Allocation", insert_after="mr_branch_location", options="JN\nSTOCK", default="JN"),
		dict(fieldname="mr_signoff_sec", fieldtype="Section Break", label="Approvals", insert_after="mr_allocation", collapsible=1, hidden=1),
		dict(fieldname="mr_approval_name", fieldtype="Data", label="Approval Manager - Name", insert_after="mr_signoff_sec"),
		dict(fieldname="mr_approval_date", fieldtype="Date", label="Approval Manager - Date", insert_after="mr_approval_name"),
		dict(fieldname="mr_so_cb1", fieldtype="Column Break", insert_after="mr_approval_date"),
		dict(fieldname="mr_procurement_name", fieldtype="Data", label="Procurement - Name", insert_after="mr_so_cb1"),
		dict(fieldname="mr_procurement_date", fieldtype="Date", label="Procurement - Date", insert_after="mr_procurement_name"),
		dict(fieldname="mr_so_cb2", fieldtype="Column Break", insert_after="mr_procurement_date"),
		dict(fieldname="mr_inventory_name", fieldtype="Data", label="Inventory Control - Name", insert_after="mr_so_cb2"),
		dict(fieldname="mr_inventory_date", fieldtype="Date", label="Inventory Control - Date", insert_after="mr_inventory_name"),
	],
	"Material Request Item": [
		dict(fieldname="size_specification", fieldtype="Data", label="Size & Specification", insert_after="description"),
		dict(fieldname="issue_qty", fieldtype="Float", label="Issue Qty", insert_after="qty"),
		dict(fieldname="date_request", fieldtype="Date", label="Date Request", insert_after="schedule_date"),
		dict(fieldname="section_head_name", fieldtype="Data", label="Section Head (Name)", insert_after="date_request"),
		dict(fieldname="warehouse_name", fieldtype="Data", label="Warehouse - Name", insert_after="section_head_name"),
		dict(fieldname="warehouse_sign", fieldtype="Data", label="Warehouse - Sign", insert_after="warehouse_name"),
		dict(fieldname="supervisor_name", fieldtype="Data", label="Supervisor - Name", insert_after="warehouse_sign"),
		dict(fieldname="supervisor_sign", fieldtype="Data", label="Supervisor - Sign", insert_after="supervisor_name"),
		dict(fieldname="name_transfer_to_bs", fieldtype="Data", label="Name Transfer to BS (Initial)", insert_after="supervisor_sign"),
	],
}


OLD_WO_FIELDS = ["production_work_order", "indocool_wo_sec", "indocool_wo_cb", "wo_sec_issued", "issued_to_depts", "wo_sec_instr", "wo_sec_purchase", "wo_cb_purchase"]


def remove_old_work_order_fields():
	"""Drop obsolete Work Order custom fields (old section layout and the removed Issued To table)."""
	for fn in OLD_WO_FIELDS:
		name = f"Work Order-{fn}"
		if frappe.db.exists("Custom Field", name):
			frappe.delete_doc("Custom Field", name, force=1)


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


# Custom (Jinja) print formats don't inherit the letter head automatically the way
# standard formats do, so inject it explicitly at the top and the footer at the bottom.
LH_HEADER = '{% if letter_head and not no_letterhead %}<div class="letter-head" style="margin-bottom:10px;">{{ letter_head }}</div>{% endif %}'
LH_FOOTER = '{% if footer and not no_letterhead %}<div class="letter-head-footer" style="margin-top:14px;">{{ footer }}</div>{% endif %}'


def _pf(name, doctype, html):
	html = LH_HEADER + html + LH_FOOTER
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
<table style="border:0"><tr><td style="border:0;text-align:right"><img src="{{ office_wo_qr(doc.name) }}" style="height:90px" alt="QR"><br><small>Scan to open Office WO {{ doc.name }}</small></td></tr></table>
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

	_pf("ISC Logbook Job Label", "Logbook", STYLE + """<div class="isc"><h3>JOB LOGBOOK LABEL</h3>
<table><tr><td class="lbl">Job Number</td><td><b style="font-size:20px">{{ doc.job_number }}</b></td><td class="lbl">Date</td><td>{{ doc.get_formatted('log_date') }}</td></tr>
<tr><td class="lbl">Customer</td><td>{{ doc.customer }}</td><td class="lbl">Status</td><td>{{ doc.job_status }}</td></tr>
<tr><td class="lbl">Job Type</td><td>{{ doc.job_type }}</td><td class="lbl">Priority</td><td>{{ doc.priority or '' }}</td></tr>
<tr><td class="lbl">PIC</td><td>{{ doc.pic or '' }}</td><td class="lbl">Location</td><td>{{ doc.isc_location or '' }}</td></tr>
<tr><td class="sec" colspan="4">Work Description</td></tr><tr><td colspan="4" style="height:40px">{{ doc.description or '' }}</td></tr>
<tr><td class="lbl">Equipment</td><td>{{ doc.equipment or '' }}</td><td class="lbl">Make / Model</td><td>{{ doc.make or '' }} / {{ doc.model or '' }}</td></tr>
<tr><td class="lbl">ISC Part No</td><td>{{ doc.isc_part_no or '' }}</td><td class="lbl">Stock Code</td><td>{{ doc.stock_code or '' }}</td></tr></table>
<div style="text-align:center;margin-top:16px;">{{ code128_barcode(doc.job_number) | safe }}<div style="font-size:9px;color:#666;margin-top:2px;">Scan &rarr; Job No. {{ doc.job_number }}</div></div>
</div>""")

	_pf("ISC Material Request Sheet", "Material Request", STYLE + """<div class="isc"><h3>MATERIAL REQUEST SHEET</h3>
<table><tr><td class="lbl">MR No.</td><td><b>{{ doc.name }}</b></td><td class="lbl">Job Number</td><td>{{ doc.job_number }}</td></tr>
<tr><td class="lbl">Purpose</td><td>{{ doc.mr_reason or doc.material_request_type }}</td><td class="lbl">Date</td><td>{{ doc.get_formatted('transaction_date') }}</td></tr></table><br>
<table><tr><th>No</th><th>Stock Code</th><th>Description</th><th>Request</th><th>Issue</th><th>UOM</th><th>From WH</th><th>To WH</th></tr>
{% for i in doc.items %}<tr><td>{{ loop.index }}</td><td>{{ i.item_code }}</td><td>{{ i.item_name }}</td><td>{{ i.qty }}</td><td></td><td>{{ i.uom }}</td><td>{{ i.from_warehouse or '' }}</td><td>{{ i.warehouse or '' }}</td></tr>{% endfor %}</table>
<br><table><tr><th>Approval Manager</th><th>Procurement</th><th>Inventory Control</th></tr><tr><td style="height:50px">{{ doc.workflow_state }}</td><td></td><td></td></tr></table></div>""")
