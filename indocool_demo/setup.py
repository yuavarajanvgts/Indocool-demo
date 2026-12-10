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
	setup_blue_sheet_workflow()
	setup_print_formats()
	seed_letter_head()
	frappe.db.commit()


def seed_letter_head():
	# seed once; don't overwrite if a real logo was swapped in later via branding.set_logo
	if not frappe.db.exists("Letter Head", "Indocool"):
		from indocool_demo import branding
		branding.setup_letter_head()


CUSTOM_FIELDS = {
	"Work Order": [  # Streamlined: just link the ISC job + carry the one special instruction onto ERPNext's Work Order
		# Job Number sits at the very top (above Item to Manufacture): the user selects it first, and it drives the production item
		dict(fieldname='job_number', fieldtype='Link', insert_after='naming_series', label='Job Number', options='Logbook', reqd=1, in_standard_filter=1),
		# Office Work Order in the second column of the top section (under Allow Alternative Item)
		dict(fieldname='office_work_order', fieldtype='Link', insert_after='allow_alternative_item', label='Office Work Order', options='Office Work Order'),
		dict(fieldname='isc_sec_special', fieldtype='Section Break', insert_after='office_work_order', label='Special Instruction'),
		dict(fieldname='special_instruction', fieldtype='Text', insert_after='isc_sec_special', label='Special Instruction'),
	],
	"Purchase Order": [  # copied from the Material Request it is raised from (see events.py); read by the Blue Sheet
		dict(fieldname="job_number", fieldtype="Link", options="Logbook", label="Job #", insert_after="naming_series",
			in_list_view=1, in_standard_filter=1, search_index=1),
	],
	"Material Request": [
		dict(fieldname="job_number", fieldtype="Link", options="Logbook", label="Job Number", insert_after="naming_series", reqd=0, in_standard_filter=1),
		dict(fieldname="section_head", fieldtype="Link", options="User", label="Section Head", insert_after="job_number", default="__user"),
		# Hidden "Material Request Sheet" section (print support). Placed AFTER the standard first-section
		# fields so the hidden section doesn't swallow Purpose / Company / Transaction Date / Required By / Price List.
		dict(fieldname="mr_sheet_sec", fieldtype="Section Break", label="Material Request Sheet", insert_after="buying_price_list", hidden=1),
		dict(fieldname="mr_customer", fieldtype="Link", options="Customer", label="Customer", insert_after="mr_sheet_sec", fetch_from="job_number.customer"),
		dict(fieldname="mr_description", fieldtype="Data", label="Description", insert_after="mr_customer"),
		dict(fieldname="mr_department", fieldtype="Select", label="Department", insert_after="mr_description",
			options="\nWorkshop/Production\nSales/Marketing\nEngineering\nOffice/QHSE"),
		dict(fieldname="mr_cb", fieldtype="Column Break", insert_after="mr_department"),
		dict(fieldname="mr_branch_location", fieldtype="Data", label="Indocool Branch Location", insert_after="mr_cb", default="Bogor"),
		dict(fieldname="mr_allocation", fieldtype="Select", label="Allocation", insert_after="mr_branch_location", options="JN\nSTOCK", default="JN"),
	],
}


# Obsolete / streamlined-away custom fields to drop on every migrate so every site
# (including colleagues' after a pull) is pruned to the lean field set. Fixture sync
# never deletes removed entries, so the cleanup must be explicit here.
REMOVED_FIELDS = {
	"Work Order": [
		# old section layout / removed Issued To table / dropped ISC Work Order section wrapper
		"production_work_order", "indocool_wo_sec", "indocool_wo_cb", "wo_sec_issued", "issued_to_depts",
		"wo_sec_instr", "wo_sec_purchase", "wo_cb_purchase", "isc_wo_tab",
		# streamlined away (data now lives on Logbook / Office Work Order)
		"isc_sec_details", "wo_date", "wo_done_by", "wo_customer", "dispatch_date_required", "wo_item_description",
		"wo_equipment", "wo_make", "wo_model", "isc_part_number", "isc_cb1", "wo_revision", "wo_sales_person",
		"cust_contact_name", "isc_sec_reason", "reason_for_release", "isc_sec_basic", "basic_instruction",
		"isc_sec_purchase", "wo_paint_colour", "direct_purchase_from", "po_out_to_suppliers",
		"purchased_goods_expected_date", "wo_final_packaging", "wo_final_transport", "isc_cb2",
		"availability_required", "availability_limit_date", "isc_sec_note", "wo_note", "isc_sec_workdesc",
		"work_descriptions", "isc_sec_links",
	],
	"Material Request": [
		"mr_signoff_sec", "mr_approval_name", "mr_approval_date", "mr_so_cb1", "mr_procurement_name",
		"mr_procurement_date", "mr_so_cb2", "mr_inventory_name", "mr_inventory_date", "mr_reason",
	],
	"Material Request Item": [
		"size_specification", "issue_qty", "date_request", "section_head_name", "warehouse_name",
		"warehouse_sign", "supervisor_name", "supervisor_sign", "name_transfer_to_bs",
	],
}


def remove_old_work_order_fields():
	"""Drop obsolete / streamlined-away custom fields so every site matches the lean field set."""
	for dt, fields in REMOVED_FIELDS.items():
		for fn in fields:
			name = f"{dt}-{fn}"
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
	# Customer: name by expression CUS-.####.  (CUS-0001, CUS-0002, ...)
	# erpnext's Customer.autoname uses the naming_series field unless cust_master_name == "Customer Name"
	frappe.db.set_single_value("Selling Settings", "cust_master_name", "Naming Series")
	make_property_setter("Customer", "naming_series", "options", "CUS-.####.", "Text")
	make_property_setter("Customer", "naming_series", "default", "CUS-.####.", "Text")
	# Show the customer's name (title field) in Customer link fields instead of the raw CUS-#### id
	make_property_setter("Customer", None, "show_title_field_in_link", "1", "Check", for_doctype=True)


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


def setup_blue_sheet_workflow():
	"""Blue Sheet sign-off chain (as printed on the sheet): Administration -> Sales Approval -> Inventory -> Final Authorisation."""
	name = "Indocool Blue Sheet Approval"
	for s, style in [("Draft", "Warning"), ("Pending Sales Approval", "Primary"), ("Pending Inventory", "Primary"),
			("Pending Final Authorisation", "Primary"), ("Authorised", "Success")]:
		if not frappe.db.exists("Workflow State", s):
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": s, "style": style}).insert(ignore_permissions=True)
	for a in ["Submit to Sales", "Approve Sales", "Release Stock", "Authorise"]:
		if not frappe.db.exists("Workflow Action Master", a):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": a}).insert(ignore_permissions=True)
	if frappe.db.exists("Workflow", name):
		return
	frappe.get_doc({
		"doctype": "Workflow", "workflow_name": name, "document_type": "Blue Sheet", "is_active": 1,
		"workflow_state_field": "workflow_state", "send_email_alert": 0,
		"states": [
			{"state": "Draft", "doc_status": "0", "allow_edit": "Office Admin"},
			{"state": "Pending Sales Approval", "doc_status": "0", "allow_edit": "Customer Support"},
			{"state": "Pending Inventory", "doc_status": "0", "allow_edit": "Warehouse"},
			{"state": "Pending Final Authorisation", "doc_status": "0", "allow_edit": "Production Manager"},
			{"state": "Authorised", "doc_status": "1", "allow_edit": "Production Manager"},
		],
		"transitions": [
			{"state": "Draft", "action": "Submit to Sales", "next_state": "Pending Sales Approval", "allowed": "Office Admin"},
			{"state": "Pending Sales Approval", "action": "Approve Sales", "next_state": "Pending Inventory", "allowed": "Customer Support"},
			{"state": "Pending Inventory", "action": "Release Stock", "next_state": "Pending Final Authorisation", "allowed": "Warehouse"},
			{"state": "Pending Final Authorisation", "action": "Authorise", "next_state": "Authorised", "allowed": "Production Manager"},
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
.isc{font-family:Arial;font-size:10.5px}.isc table{width:100%;border-collapse:collapse;margin-bottom:4px}
.isc td,.isc th{border:1px solid #000;padding:3px 5px;vertical-align:top}.isc h3{text-align:center;border:2px solid #000;margin:0 0 4px;padding:6px}
.isc .lbl{width:34%;font-weight:600}.isc .sec{background:#eee;font-weight:700}.isc .c{text-align:center}
.isc .ft{font-size:9px;font-style:italic;border:0;padding-top:6px;color:#333}.isc small{color:#555}
.isc .bc{text-align:center;margin-top:10px}.isc .bc small{display:block;font-size:9px;color:#666;margin-top:2px}</style>"""

# Reusable Jinja checkbox + footer note
CHK = "{% macro chk(v) %}{{ '&#9745;' if v else '&#9744;' }}{% endmacro %}"
NOTE = ('<div class="ft">Note: All direct-purchased coolers or components must be weighed; net &amp; packaged '
	'weights given to Engineering. Net and gross weights written on Work Description. Final packaged weight '
	'print-out stapled to the Blank sheet in Dispatch Docs.</div>')


def setup_print_formats():
	# --- Office Work Order (by Customer Support): detail pulled from the linked Job (Logbook) ---
	_pf("ISC Office Work Order", "Office Work Order", STYLE + CHK + """
{% set lb = frappe.db.get_value("Logbook", doc.job, ["customer","equipment","make","model","isc_part_no","stock_code"], as_dict=True) or {} %}
<div class="isc"><h3>ISC WORK ORDER PRODUCTION - BY CUSTOMER SUPPORT (Rev {{ doc.revision or 0 }})</h3>
<table style="border:0"><tr>
<td style="border:0;width:56%;vertical-align:top;padding:0 4px 0 0"><table>
<tr><td class="lbl">Customer Name</td><td>{{ doc.customer_name or '' }}</td></tr>
<tr><td class="lbl">Customer Number</td><td>{{ doc.customer_number or '' }}</td></tr>
<tr><td class="lbl">Customer PO Number</td><td>{{ doc.customer_po_number or 'N/A' }}</td></tr>
<tr><td class="lbl">Location</td><td>{{ doc.location or '' }}</td></tr>
<tr><td class="lbl">Sales Person</td><td>{{ doc.sales_person or 'N/A' }}</td></tr>
<tr><td class="lbl">Job Number</td><td><b style="font-size:15px">{{ doc.job or '' }}</b></td></tr>
<tr><td class="lbl">Order Description</td><td>{{ chk(doc.od_supply) }} Supply &nbsp;&nbsp; {{ chk(doc.od_fabrication) }} Fabrication<br>{{ chk(doc.od_component) }} Component (Rad, OC, AC) &nbsp;&nbsp; {{ chk(doc.od_part) }} Part (Seal, Rad Cap, Tube)</td></tr>
<tr><td class="lbl">Equipment</td><td>{{ lb.equipment or '' }}</td></tr>
<tr><td class="lbl">Make</td><td>{{ lb.make or '' }}</td></tr>
<tr><td class="lbl">Model</td><td>{{ lb.model or '' }}</td></tr>
<tr><td class="lbl">ISC Part Number</td><td>{{ lb.isc_part_no or '' }}</td></tr>
<tr><td class="lbl">ISC Stock Code</td><td>{{ lb.stock_code or '' }}</td></tr>
</table></td>
<td style="border:0;width:44%;vertical-align:top"><table>
<tr><td class="lbl">WO Date</td><td>{{ doc.get_formatted('wo_date') if doc.wo_date else '' }}</td></tr>
<tr><td class="lbl">WO Done By</td><td>{{ doc.wo_done_by or '' }}</td></tr></table>
<table><tr class="sec c"><td>Issued To</td><td>Name</td><td>Initial</td><td>Date Completed</td></tr>
{% for r in ['C/S','Admin','Production','Engineering','Finance'] %}<tr><td>{{ r }}</td><td></td><td></td><td></td></tr>{% endfor %}</table>
<table><tr class="sec"><td colspan="2">Delivery Required</td></tr>
<tr><td>{{ chk(doc.delivery_required=='Same Day') }} Same Day</td><td>{{ chk(doc.delivery_required=='Next Day') }} Next Day</td></tr>
<tr><td>{{ chk(doc.delivery_required=='Limit') }} Limit {{ doc.get_formatted('delivery_limit_date') if doc.delivery_limit_date else '' }}</td><td>{{ chk(doc.delivery_required=='No Limit') }} No Limit</td></tr></table>
</td></tr></table>
<table><tr class="sec"><td>Job Instruction</td></tr><tr><td style="height:70px">{{ doc.job_instruction or '' }}</td></tr></table>
<table><tr class="sec"><td colspan="2">Special Instruction</td></tr>
<tr><td class="lbl">Engineering</td><td>{{ doc.engineering_instruction or '' }}</td></tr>
<tr><td class="lbl">Production</td><td>{{ doc.production_instruction or '' }}</td></tr></table>
<table><tr><td class="lbl">Term of Payment</td><td>{{ doc.term_of_payment or 'N/A' }}</td></tr>
<tr><td class="lbl">Paint Colour</td><td>{{ doc.paint_colour or '' }}</td></tr>
<tr><td class="lbl">Final Packaging Type</td><td>{{ doc.final_packaging_type or '' }}</td></tr>
<tr><td class="lbl">Final Transport Type</td><td>{{ doc.final_transport_type or 'N/A' }}</td></tr>
<tr><td class="lbl">Delivery Point</td><td>{{ doc.delivery_point or 'N/A' }}</td></tr></table>
""" + NOTE + "</div>")

	# --- Production Work Order (standard Work Order): detail pulled from Logbook + the linked Office WO ---
	_pf("ISC Production Work Order", "Work Order", STYLE + CHK + """
{% set lb = frappe.db.get_value("Logbook", doc.job_number, ["customer","equipment","make","model","isc_part_no","stock_code","description","priority"], as_dict=True) or {} %}
{% set owo = (frappe.db.get_value("Office Work Order", doc.office_work_order, ["paint_colour","final_packaging_type","final_transport_type","sales_person","delivery_required","delivery_limit_date","wo_done_by"], as_dict=True) or {}) if doc.office_work_order else {} %}
<div class="isc"><h3>ISC WORK ORDER - BY PRODUCTION</h3>
<table style="border:0"><tr>
<td style="border:0;width:56%;vertical-align:top;padding:0 4px 0 0"><table>
<tr><td class="lbl">Work Order Date</td><td>{{ doc.get_formatted('creation') }}</td></tr>
<tr><td class="lbl">Work Order Done By</td><td>{{ owo.wo_done_by or doc.owner }}</td></tr>
<tr><td class="lbl">Job Number / Stock Code No.</td><td><b style="font-size:15px">{{ doc.job_number or '' }}</b></td></tr>
<tr><td class="lbl">Customer</td><td>{{ frappe.db.get_value("Customer", lb.customer, "customer_name") or lb.customer or '' }}</td></tr>
<tr><td class="lbl">Dispatch Date Required</td><td>{{ owo.delivery_limit_date or '' }}</td></tr>
<tr><td class="lbl">Item Description</td><td>{{ doc.item_name or lb.description or '' }}</td></tr>
<tr><td class="lbl">Equipment</td><td>{{ lb.equipment or '' }}</td></tr>
<tr><td class="lbl">Make</td><td>{{ lb.make or '' }}</td></tr>
<tr><td class="lbl">Model</td><td>{{ lb.model or '' }}</td></tr>
<tr><td class="lbl">ISC Part Number / Stock Code</td><td>{{ lb.isc_part_no or '' }}{% if lb.stock_code %} / {{ lb.stock_code }}{% endif %}</td></tr>
</table></td>
<td style="border:0;width:44%;vertical-align:top"><table>
<tr><td class="lbl">Sales Person</td><td>{{ owo.sales_person or '-' }}</td></tr>
<tr><td class="lbl">Cust Contact Name</td><td>-</td></tr></table>
<table><tr class="sec c"><td>Issued To</td><td>Name</td><td>Init.</td><td>Date Distrib.</td><td>Date Compl.</td></tr>
{% for r in ['PPC','Fabrication','Assembly','Service','Packaging','Procurement','Logistics','Inventory','Warehouse','Coolant'] %}<tr><td>{{ r }}</td><td></td><td></td><td></td><td></td></tr>{% endfor %}</table>
</td></tr></table>
<table><tr class="sec"><td>Reason for Release Work Order</td></tr><tr><td style="height:28px">WO FROM CUSTOMER SUPPORT {{ doc.office_work_order or '' }}</td></tr></table>
<table><tr class="sec"><td>Basic / Special Instruction</td></tr><tr><td style="height:55px">{{ doc.special_instruction or '' }}</td></tr></table>
<table><tr class="sec"><th colspan="4">Work Description / Operations</th></tr><tr class="sec"><th>Operation</th><th>Workstation</th><th>Time (min)</th><th>Date Completed</th></tr>
{% for o in doc.operations %}<tr><td>{{ o.operation }}</td><td>{{ o.workstation }}</td><td>{{ o.time_in_mins }}</td><td></td></tr>{% endfor %}</table>
<table><tr class="sec"><th colspan="4">Required Material</th></tr><tr class="sec"><th>Stock Code</th><th>Description</th><th>Qty</th><th>Source Warehouse</th></tr>
{% for i in doc.required_items %}<tr><td>{{ i.item_code }}</td><td>{{ i.item_name }}</td><td>{{ i.required_qty }}</td><td>{{ i.source_warehouse or '' }}</td></tr>{% endfor %}</table>
<table style="border:0"><tr>
<td style="border:0;width:56%;vertical-align:top;padding:0 4px 0 0"><table>
<tr><td class="lbl">Paint Colour</td><td>{{ owo.paint_colour or 'N/A' }}</td></tr>
<tr><td class="lbl">Final Packaging Type</td><td>{{ owo.final_packaging_type or 'N/A' }}</td></tr>
<tr><td class="lbl">Final Transport Type</td><td>{{ owo.final_transport_type or 'N/A' }}</td></tr></table></td>
<td style="border:0;width:44%;vertical-align:top"><table>
<tr class="sec c"><td colspan="2">Availability Required</td></tr>
<tr><td>{{ chk(lb.priority in ['Urgent','P1']) }} Urgent - Work Through</td><td></td></tr>
<tr><td>{{ chk(owo.delivery_required=='Same Day') }} Same Day</td><td></td></tr>
<tr><td>{{ chk(owo.delivery_required=='Next Day') }} Next Day</td><td></td></tr>
<tr><td>{{ chk(owo.delivery_required=='Limit') }} Limit</td><td>{{ owo.delivery_limit_date or '' }}</td></tr>
<tr><td>{{ chk(owo.delivery_required=='No Limit') }} No Limit</td><td></td></tr></table></td>
</tr></table>
""" + NOTE + "</div>")

	# --- Engineering Package pick list (with job-number barcode) ---
	_pf("ISC Pick List", "Engineering Package", STYLE + """<div class="isc"><h3>PICK LIST - NON RAW MATERIAL / NON STOCK ITEM</h3>
<table><tr><td class="lbl">Job Number</td><td>{{ doc.job }}</td><td class="lbl">Customer</td><td>{{ frappe.db.get_value("Customer", doc.customer, "customer_name") or doc.customer or '' }}</td></tr>
<tr><td class="lbl">Finished Item</td><td>{{ doc.item }}</td><td class="lbl">BOM</td><td>{{ doc.bom }}</td></tr></table>
<table><tr class="sec"><th>No.</th><th>Stock Code</th><th>Description</th><th>Request</th><th>UOM</th><th>Section WH</th><th>Issue</th><th>Sign</th></tr>
{% for r in doc.pick_list %}<tr><td>{{ loop.index }}</td><td>{{ r.item_code }}</td><td>{{ r.description }}</td><td>{{ r.qty }}</td><td>{{ r.uom }}</td><td>{{ r.section_warehouse }}</td><td></td><td></td></tr>{% endfor %}</table>
<table><tr class="sec"><th colspan="3">Drawings</th></tr>{% for d in doc.drawings %}<tr><td>{{ d.drawing_no }}</td><td>{{ d.description }}</td><td>{{ d.drawing_file or '' }}</td></tr>{% endfor %}</table>
<div class="bc">{{ code128_barcode(doc.name) | safe }}<small>Scan &rarr; {{ doc.name }}</small></div></div>""")

	_pf("ISC Logbook Job Label", "Logbook", STYLE + """<div class="isc"><h3>JOB LOGBOOK LABEL</h3>
<table><tr><td class="lbl">Job Number</td><td><b style="font-size:20px">{{ doc.job_number }}</b></td><td class="lbl">Date</td><td>{{ doc.get_formatted('log_date') }}</td></tr>
<tr><td class="lbl">Customer</td><td>{{ frappe.db.get_value("Customer", doc.customer, "customer_name") or doc.customer or '' }}</td><td class="lbl">Status</td><td>{{ doc.status }}</td></tr>
<tr><td class="lbl">Job Type</td><td>{{ doc.job_type }}</td><td class="lbl">Priority</td><td>{{ doc.priority or '' }}</td></tr>
<tr><td class="lbl">Location</td><td colspan="3">{{ doc.isc_location or '' }}</td></tr>
<tr><td class="sec" colspan="4">Work Description</td></tr><tr><td colspan="4" style="height:40px">{{ doc.description or '' }}</td></tr>
<tr><td class="lbl">Equipment</td><td>{{ doc.equipment or '' }}</td><td class="lbl">Make / Model</td><td>{{ doc.make or '' }} / {{ doc.model or '' }}</td></tr>
<tr><td class="lbl">ISC Part No</td><td>{{ doc.isc_part_no or '' }}</td><td class="lbl">Stock Code</td><td>{{ doc.stock_code or '' }}</td></tr></table>
<div style="text-align:center;margin-top:16px;">{{ code128_barcode(doc.name) | safe }}<div style="font-size:9px;color:#666;margin-top:2px;">Scan &rarr; {{ doc.name }}</div></div>
</div>""")

	_pf("ISC Material Request Sheet", "Material Request", STYLE + """<div class="isc"><h3>MATERIAL REQUEST SHEET</h3>
<table><tr><td class="lbl">MR No.</td><td><b>{{ doc.name }}</b></td><td class="lbl">Job Number</td><td>{{ doc.job_number or '' }}</td></tr>
<tr><td class="lbl">Purpose</td><td>{{ doc.material_request_type }}</td><td class="lbl">Date</td><td>{{ doc.get_formatted('transaction_date') }}</td></tr></table>
<table><tr class="sec"><th>No</th><th>Stock Code</th><th>Description</th><th>Request</th><th>Issue</th><th>UOM</th><th>From WH</th><th>To WH</th></tr>
{% for i in doc.items %}<tr><td>{{ loop.index }}</td><td>{{ i.item_code }}</td><td>{{ i.item_name }}</td><td>{{ i.qty }}</td><td></td><td>{{ i.uom }}</td><td>{{ i.from_warehouse or '' }}</td><td>{{ i.warehouse or '' }}</td></tr>{% endfor %}</table>
<table><tr class="sec c"><td>Approval Manager</td><td>Procurement</td><td>Inventory Control</td></tr><tr><td style="height:50px">{{ doc.workflow_state or '' }}</td><td></td><td></td></tr></table>
<div class="bc">{{ code128_barcode(doc.name) | safe }}<small>Scan &rarr; {{ doc.name }}</small></div></div>""")

	# --- Job Summary (costing sheet): Estimate / Final, with variance on Final ---
	_pf("ISC Job Summary", "Job Summary", STYLE + CHK + """<div class="isc">
<table style="border:0"><tr>
<td style="border:0;width:60%"><b style="font-size:13px">Branch Location: {{ doc.branch_location or 'Bogor' }}</b></td>
<td style="border:0;width:40%;text-align:right">{{ chk(doc.summary_type=='Estimate') }} Estimate &nbsp; {{ chk(doc.summary_type=='Final') }} Final</td>
</tr></table>
<h3>JOB SUMMARY &nbsp; Job No.: {{ doc.job }}</h3>
<table>
<tr><td class="lbl">Customer</td><td>{{ frappe.db.get_value("Customer", doc.customer, "customer_name") or doc.customer or '' }}</td><td class="lbl">Job Category</td><td>{{ doc.job_category or '' }}</td></tr>
<tr><td class="lbl">Description</td><td colspan="3">{{ doc.description or '' }}</td></tr></table>
<table><tr class="sec"><th style="width:50%">Costing (Rp)</th><th>Amount</th></tr>
<tr><td class="lbl">Material Cost</td><td>{{ doc.get_formatted('material_cost') }}</td></tr>
<tr><td class="lbl">Labour Cost ({{ '%.2f'|format(doc.labour_hours or 0) }} hrs)</td><td>{{ doc.get_formatted('labour_cost') }}</td></tr>
<tr><td class="lbl">Freight</td><td>{{ doc.get_formatted('freight') }}</td></tr>
<tr><td class="lbl">Other Cost</td><td>{{ doc.get_formatted('other_cost') }}</td></tr>
<tr class="sec"><td>Total Cost</td><td>{{ doc.get_formatted('total_cost') }}</td></tr>
<tr><td class="lbl">Sell Price</td><td>{{ doc.get_formatted('sell_price') }}</td></tr>
<tr><td class="lbl">Profit (Profit %: {{ '%.2f'|format(doc.profit_pct or 0) }} %)</td><td>{{ doc.get_formatted('profit') }}</td></tr></table>
{% if doc.summary_type=='Final' and doc.cost_variance %}
<table><tr class="sec"><th>Estimate vs Actual</th><th>Estimated</th><th>Actual</th><th>Variance</th><th>Status</th></tr>
{% for r in doc.cost_variance %}<tr><td class="lbl">{{ r.category }}</td><td>{{ r.get_formatted('estimated') }}</td><td>{{ r.get_formatted('actual') }}</td><td>{{ r.get_formatted('variance') }}</td><td>{{ r.status }}</td></tr>{% endfor %}</table>
{% endif %}
<table><tr><td class="lbl">Prepared by</td><td>{{ doc.prepared_by or '' }}</td><td class="lbl">Prepared Date</td><td>{{ doc.get_formatted('prepared_date') if doc.prepared_date else '' }}</td><td class="lbl">Approved by</td><td>{{ doc.approved_by or '' }}</td></tr></table>
<div class="ft">Note: Sell Price excludes 11% PPN Tax. Any category &plusmn;5% off the estimate must be reported to management.</div>
</div>""")

	# --- Blue Sheet Extra (SOP 7): job material cost sheet, same layout as ISC-CD-10116-Rev10 ---
	_pf("ISC Blue Sheet", "Blue Sheet", STYLE + CHK + """<style>.bsx table{table-layout:fixed}.bsx td,.bsx th{border:1px solid #000!important;color:#000;word-wrap:break-word}.bsx th{background:#d9d9d9;font-weight:700;text-align:center;vertical-align:middle}.bsx .lbl{width:auto;background:#f2f2f2}.bsx .r{text-align:right}.bsx td{white-space:nowrap}.bsx td:nth-child(3){white-space:normal}.bsx .sec{background:#d9d9d9}</style>
<div class="isc bsx"><h3>BLUE SHEET EXTRA &nbsp; <small>Branch: {{ doc.branch_location }} &nbsp; Revision: {{ doc.revision or 0 }}</small></h3>
<table><colgroup><col style="width:19%"><col style="width:31%"><col style="width:19%"><col style="width:31%"></colgroup>
<tr><td class="lbl">JOB #</td><td><b style="font-size:15px;color:#c00">{{ doc.job }}</b></td><td class="lbl">Company</td><td>{{ frappe.db.get_value('Customer', doc.customer, 'customer_name') or doc.customer or '' }}</td></tr>
<tr><td class="lbl">Job Type</td><td>{{ doc.job_type or '' }}</td><td class="lbl">Make / Model</td><td>{{ doc.make or '' }} {{ doc.model or '' }}</td></tr>
<tr><td class="lbl">Item Description</td><td colspan="3">{{ doc.item_description or '' }}{% if doc.isc_part_no %} &nbsp; <b>ISC PN: {{ doc.isc_part_no }}</b>{% endif %}</td></tr>
<tr><td class="lbl">Date Blue Sheet Completed</td><td>{{ doc.get_formatted('date_completed') }}</td><td class="lbl">Date Dispatch</td><td>{{ doc.date_dispatch or 'TBA' }}</td></tr></table>
<table><colgroup><col style="width:16%"><col style="width:11%"><col style="width:19%"><col style="width:7%"><col style="width:6%"><col style="width:7%"><col style="width:11%"><col style="width:11%"><col style="width:6%"><col style="width:6%"></colgroup><tr class="sec c"><th>PR/PO No</th><th>Part No / Stock Code</th><th>Material Description</th><th>Actual Used Qty</th><th>Scrap %</th><th>Total Qty</th><th>Unit Cost</th><th>Total Cost</th><th>UOM</th><th>I</th></tr>
<tr><td colspan="10" class="sec">Material Cost at {{ doc.branch_location }}</td></tr>
{% for r in doc.items %}<tr><td>{{ r.ref_name or '' }}</td><td>{{ r.item_code }}</td><td>{{ r.description or '' }}</td><td class="r">{{ r.actual_used_qty or '' }}</td><td class="r">{{ r.scrap_percent or '' }}</td><td class="r">{{ r.total_qty }}</td><td class="r">{{ r.get_formatted('unit_cost') }}</td><td class="r">{{ r.get_formatted('total_cost') }}</td><td>{{ r.uom }}</td><td>{{ frappe.get_fullname(r.issued_by)[:2] if r.issued_by else '' }}</td></tr>{% endfor %}
<tr class="sec"><td colspan="5" class="r">Sub Total</td><td class="r">{{ doc.total_qty }}</td><td></td><td class="r">{{ doc.get_formatted('sub_total') }}</td><td colspan="2" class="r">USD {{ '%.2f'|format(doc.total_usd or 0) }}</td></tr>
<tr class="sec"><td colspan="5" class="r">GRAND TOTAL</td><td class="r">{{ doc.total_qty }}</td><td></td><td class="r">{{ doc.get_formatted('grand_total') }}</td><td colspan="2" class="r">USD {{ '%.2f'|format(doc.total_usd or 0) }}</td></tr></table>
<table style="width:45%;margin-left:55%;table-layout:auto"><tr><td>Rate Rp / 1 USD</td><td class="r">{{ '{:,.2f}'.format(doc.exchange_rate or 0) }}</td></tr></table>
<table><colgroup><col style="width:25%"><col style="width:25%"><col style="width:25%"><col style="width:25%"></colgroup><tr class="sec c"><td>INVENTORY</td><td>ADMINISTRATION</td><td>SALES APPROVAL</td><td>FINAL AUTHORISATION</td></tr>
<tr><td style="height:46px">Name: {{ frappe.get_fullname(doc.inventory_by) if doc.inventory_by else '' }}<br>Date: {{ doc.get_formatted('inventory_on') if doc.inventory_on else '' }}</td>
<td>Name: {{ frappe.get_fullname(doc.admin_by) if doc.admin_by else '' }}<br>Date: {{ doc.get_formatted('admin_on') if doc.admin_on else '' }}</td>
<td>Name: {{ frappe.get_fullname(doc.sales_by) if doc.sales_by else '' }}<br>Date: {{ doc.get_formatted('sales_on') if doc.sales_on else '' }}</td>
<td>Name: {{ frappe.get_fullname(doc.final_by) if doc.final_by else '' }}<br>Date: {{ doc.get_formatted('final_on') if doc.final_on else '' }}</td></tr></table>
<div class="ft">Doc # ISC-CD-10116-Rev10 &nbsp; Legend: I = Initial Person Stock Out Inventory</div></div>""")
