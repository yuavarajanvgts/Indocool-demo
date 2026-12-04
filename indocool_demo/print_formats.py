"""Print formats that follow the ISC forms (Indocool_information/Manufacturing Job). Installed on every migrate."""
import frappe

STYLE = """<style>
.isc{font-family:Arial;font-size:11px}.isc table{width:100%;border-collapse:collapse;margin-bottom:6px}
.isc td,.isc th{border:1px solid #000;padding:3px 5px;vertical-align:top}.isc h3{text-align:center;border:2px solid #000;margin:0 0 4px;padding:6px}
.isc .lbl{width:18%;font-weight:600}.isc .sec{background:#eee;font-weight:700}.isc .r{text-align:right}.isc .c{text-align:center}
.isc .nb{border:0}.isc small{color:#444}.isc .ft{font-size:9px;font-style:italic;border:0}</style>"""

CHK = "{% macro chk(v) %}{{ '&#9745;' if v else '&#9744;' }}{% endmacro %}"

FORMATS = {}

FORMATS["ISC Office Work Order"] = ("Office Work Order", STYLE + CHK + """<div class="isc">
<table class="nb"><tr><td class="nb"><h3>ISC WORK ORDER PRODUCTION - BY CUSTOMER SUPPORT REV {{ doc.revision or 0 }} <small>(Fill in: 0,1,2, etc)</small></h3></td>
<td class="nb c" style="width:110px"><img src="{{ office_wo_qr(doc.name) }}" style="height:90px" alt="QR"><br><small>Scan to open Office WO {{ doc.name }}</small></td></tr></table>
<table>
<colgroup><col style="width:19%"><col style="width:31%"><col style="width:19%"><col style="width:31%"></colgroup>
<tr><td class="lbl">Customer Name:</td><td>{{ frappe.db.get_value('Customer', doc.customer, 'customer_name') or doc.customer }}</td><td class="lbl">WO Date:</td><td>{{ doc.get_formatted('wo_date') }}</td></tr>
<tr><td class="lbl">Customer Number:</td><td>{{ doc.customer_number or '' }}</td><td class="lbl">WO Done by:</td><td>{{ frappe.db.get_value('User', doc.wo_done_by, 'full_name') or doc.wo_done_by or '' }}</td></tr>
<tr><td class="lbl">Customer PO Number:</td><td>{{ doc.customer_po_number or 'N/A' }}</td><td class="lbl">Revision:</td><td>{{ doc.revision or 0 }}</td></tr>
<tr><td class="lbl">Location:</td><td>{{ doc.location or '' }}</td><td class="sec" colspan="2">Delivery Required</td></tr>
<tr><td class="lbl">Sales Person:</td><td>{{ doc.sales_person or 'N/A' }}</td><td>Same Day:</td><td>{{ chk(doc.delivery_required == 'Same Day') }}</td></tr>
<tr><td class="lbl">Job Number:</td><td><b style="font-size:16px">{{ doc.job }}</b></td><td>Next Day:</td><td>{{ chk(doc.delivery_required == 'Next Day') }}</td></tr>
<tr><td class="lbl">Order Description:</td><td>{{ chk(doc.od_supply) }} Supply &nbsp; {{ chk(doc.od_fabrication) }} Fabrication<br>{{ chk(doc.od_component) }} Component (Rad, OC, AC, etc.)<br>{{ chk(doc.od_part) }} Part (Seal, Rad Cap, Tube, etc.)</td><td>Limit:</td><td>{{ chk(doc.delivery_required == 'Limit') }} {{ doc.get_formatted('delivery_limit_date') if doc.delivery_limit_date else 'TBA' }}</td></tr>
<tr><td class="lbl">Equipment:</td><td>{{ doc.equipment or '' }}</td><td>No Limit:</td><td>{{ chk(doc.delivery_required == 'No Limit') }}</td></tr>
<tr><td class="lbl">Make:</td><td>{{ doc.make or '' }}</td><td colspan="2"></td></tr>
<tr><td class="lbl">Model:</td><td>{{ doc.model or '' }}</td><td colspan="2"></td></tr>
<tr><td class="lbl">ISC Part Number:</td><td>{{ doc.isc_part_number or '' }}</td><td colspan="2"></td></tr>
<tr><td class="lbl">ISC Stock Code:</td><td>{{ doc.isc_stock_code or '' }}</td><td colspan="2"></td></tr>
<tr><td class="sec" colspan="4">Job Instruction:</td></tr><tr><td colspan="4" style="height:110px">{{ (doc.job_instruction or '')|e }}</td></tr>
<tr><td class="sec" colspan="4">Special Instruction:</td></tr>
<tr><td class="lbl">Engineering :</td><td colspan="3" style="height:60px">{{ doc.engineering_instruction or '' }}</td></tr>
<tr><td class="lbl">Production :</td><td colspan="3" style="height:60px">{{ doc.production_instruction or '' }}</td></tr>
<tr><td class="lbl">Term of Payment:</td><td colspan="3">{{ doc.term_of_payment or 'N/A' }}</td></tr>
<tr><td class="lbl">Paint Colour:</td><td colspan="3">{{ doc.paint_colour or '' }}</td></tr>
<tr><td class="lbl">Final Packaging Type:</td><td colspan="3">{{ doc.final_packaging_type or '' }}</td></tr>
<tr><td class="lbl">Final Transport Type:</td><td colspan="3">{{ doc.final_transport_type or 'N/A' }}</td></tr>
<tr><td class="lbl">Delivery Point:</td><td colspan="3">{{ doc.delivery_point or 'N/A' }}</td></tr>
<tr><td colspan="4"><small>Note: All direct purchased cooler or components must be weighed, net weight and packaged weights given to Engineering also.<br>Net and gross weights written on Work Description.<br>Final packaged weight print out stapled to blank sheet in Dispatch Docs</small></td></tr></table>
<div class="ft">Doc#ISC-CD-WS11041 Rev0 &nbsp; Date#07 Oct 2026</div></div>""")

FORMATS["ISC Production Work Order"] = ("Production Work Order", r"""<style>
@page { size: A4 portrait; margin: 10mm; }
.pwo { font-family: Calibri, Arial, sans-serif; font-size: 10px; color: #000; }
.pwo table { width: 100%; border-collapse: collapse; table-layout: fixed; }
.pwo td, .pwo th { border: 1px solid #000; padding: 0 3px; height: 5.6mm; vertical-align: middle; overflow: hidden; word-wrap: break-word; }
.pwo table.nb { border: 0; }
.pwo .box { border: 3px double #000; padding: 1mm; }
.pwo .title { text-align: center; font-weight: bold; font-size: 12px; }
.pwo .title small { font-size: 8px; font-weight: bold; }
.pwo .lbl { font-weight: bold; }
.pwo .c { text-align: center; }
.pwo .head td, .pwo .head th { font-weight: bold; text-align: center; font-size: 9px; }
.pwo .cb { display: inline-block; width: 9px; height: 9px; line-height: 9px; border: 1px solid #000; text-align: center; font-size: 9px; font-weight: bold; vertical-align: middle; }
.pwo .na { font-weight: bold; text-align: center; }
.pwo .secl { width: 34%; font-weight: bold; }
.pwo .ln td { border: 0; border-bottom: 1px dotted #000; height: 5mm; padding: 0 3px; text-transform: uppercase; }
.pwo table.area { border: 1px solid #000; border-top: 0; border-collapse: separate; border-spacing: 0; }
.pwo .note { font-size: 9px; border: 1px solid #000; padding: 1mm 2mm; }
.pwo .foot { font-size: 9px; font-style: italic; }
.pwo .pg2 { page-break-before: always; }
.pwo .wd td { height: 6.4mm; }
.pwo .rule td { border: 0; border-bottom: 1px solid #000; height: 26px; }
</style>
{% macro cbx(v) %}{% if v %}<span class="cb">&#10003;</span>{% else %}<span class="cb">&nbsp;</span>{% endif %}{% endmacro %}
{% macro dt(v, f) %}{% if v %}{{ frappe.utils.formatdate(v, f) }}{% endif %}{% endmacro %}
{% macro lines(text, total) %}{% set arr = (text or '').replace('\r', '').split('\n') %}{% set n = [arr|length, total]|max %}
<table class="ln area">{% for i in range(n) %}<tr class="ln"><td>{% if i < arr|length %}{{ arr[i]|e }}{% endif %}</td></tr>{% endfor %}</table>{% endmacro %}
<div class="pwo">

<div class="box">
<table class="nb"><tr><td class="title" style="border:0;height:8mm">ISC WORK ORDER - BY PRODUCTION REV {{ doc.revision or 0 }} <small>(Fill in: 0,1,2, etc)</small></td></tr></table>

<table class="nb"><tr>
<td style="width:55%;padding:0;vertical-align:top;border:0">
<table>
<tr><td class="lbl" style="width:55%">Work Order Date</td><td>{{ dt(doc.wo_date, 'dd-mm-yy') }}</td></tr>
<tr><td class="lbl">Work Order Done By</td><td>{% if doc.wo_done_by %}{{ frappe.db.get_value('User', doc.wo_done_by, 'full_name') or doc.wo_done_by }}{% endif %}</td></tr>
<tr><td class="lbl">Job Number / Stock Code No.</td><td>{{ doc.job or '' }}</td></tr>
<tr><td class="lbl">Customer</td><td><b>{{ (doc.customer or '')|upper }}</b></td></tr>
<tr><td class="lbl">Dispatch Date Required</td><td>{{ dt(doc.dispatch_date_required, 'dd-mm-yy') }}</td></tr>
<tr><td class="lbl">Item Description</td><td>{{ (doc.item_description or '')|upper }}</td></tr>
<tr><td class="lbl">Equipment</td><td>{{ doc.equipment or '' }}</td></tr>
<tr><td class="lbl">Make</td><td>{{ doc.make or '' }}</td></tr>
<tr><td class="lbl">Model</td><td>{{ doc.model or '' }}</td></tr>
<tr><td class="lbl">ISC Part Number / Stock Code</td><td>{{ doc.isc_part_number or '' }}</td></tr>
<tr><td>&nbsp;</td><td></td></tr><tr><td>&nbsp;</td><td></td></tr><tr><td>&nbsp;</td><td></td></tr>
</table></td>
<td style="width:45%;padding:0;vertical-align:top;border:0">
<table style="margin-left:-1px">
<tr><td class="lbl" style="width:42%">Sales Person</td><td>{{ doc.sales_person or '-' }}</td></tr>
<tr><td class="lbl">Cust Contact Name</td><td>{{ doc.cust_contact_name or '-' }}</td></tr>
</table></td></tr></table>

<table class="nb" style="margin-top:1mm"><tr><td style="border:1px solid #000;width:34%;font-weight:bold">Reason for Release Work Order</td><td style="border:0"></td></tr></table>
{{ lines(doc.reason_for_release|upper if doc.reason_for_release else '', 4) }}

<table class="nb" style="margin-top:1mm"><tr><td style="border:1px solid #000;width:34%;font-weight:bold">Basic Instructions</td><td style="border:0"></td></tr></table>
{{ lines(doc.basic_instruction|upper if doc.basic_instruction else '', 12) }}

<table class="nb" style="margin-top:1mm"><tr><td style="border:1px solid #000;width:34%;font-weight:bold">Special Instruction</td><td style="border:0"></td></tr></table>
{{ lines(doc.special_instruction|upper if doc.special_instruction else '', 6) }}

<table class="nb" style="margin-top:1mm"><tr>
<td style="width:55%;padding:0;vertical-align:top;border:0">
<table>
<tr><td class="lbl" style="width:55%">Paint Colour</td><td>{{ doc.paint_colour or 'N/A' }}</td></tr>
<tr><td class="lbl">Direct Purchase from</td><td>{{ doc.direct_purchase_from or 'N/A' }}</td></tr>
<tr><td class="lbl">Purchase Order # out to suppliers</td><td>{{ doc.po_out_to_suppliers or 'N/A' }}</td></tr>
<tr><td class="lbl">Purchased Goods expected Date</td><td>{% if doc.purchased_goods_expected_date %}{{ dt(doc.purchased_goods_expected_date, 'dd-mm-yy') }}{% else %}N/A{% endif %}</td></tr>
<tr><td class="lbl">Final Packaging Type suit Transport</td><td>{{ (doc.final_packaging_type or 'N/A')|upper }}</td></tr>
<tr><td class="lbl">Final Transport Type</td><td>{{ doc.final_transport_type or 'N/A' }}</td></tr>
</table></td>
<td style="width:45%;padding:0;vertical-align:top;border:0">
<table style="margin-left:-1px">
<colgroup><col style="width:52%"><col style="width:12%"><col style="width:36%"></colgroup>
<tr class="head"><td colspan="3">Availability Required</td></tr>
{% for o in ['Urgent - Work Through', 'Same Day', 'Next Day', 'Limit', 'No Limit'] %}<tr>
<td>{{ o }}</td><td class="c">{% if doc.availability_required == o %}x{% else %}-{% endif %}</td>
{% if loop.first %}<td rowspan="5" class="c" style="font-size:12px">{{ dt(doc.availability_limit_date, 'dd-MMM') }}</td>{% endif %}
</tr>{% endfor %}
</table></td></tr></table>

<div class="note" style="margin-top:1mm">{% if doc.wo_note %}{{ doc.wo_note|e|replace('\n', '<br>')|safe }}{% else %}Note: All Direct purchase cooler or components must be weighed, net weight and packaged weights given to Engineering also<br>Net and grosss weights written on Work Description.<br>Final packaged weight print out stappeled to Blank sheet in Dispatch Docs{% endif %}</div>
</div>

<table class="nb" style="margin-top:1mm"><tr>
<td class="foot" style="width:60%;border:0;height:12mm">Doc#ISC-CD-WS10226 Rev12<br>Date#12 August 2026</td>
<td style="border:0;text-align:right;height:12mm"><svg width="190" height="44" viewBox="0 0 190 44"><g transform="rotate(-4 95 22)"><text x="95" y="33" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-size="34" font-weight="bold" fill="none" stroke="#e05050" stroke-width="1.2">ORIGINAL</text></g></svg></td>
</tr></table>
</div>

{% for w0 in (doc.work_descriptions or [None]) %}{% set w = w0 or {} %}
<div class="pwo pg2">
<table class="nb"><tr><td style="border:0;text-align:center;font-weight:bold;font-size:16px;height:12mm">WORK DESCRIPTION</td></tr></table>
<table class="nb"><tr><td style="border:0;text-align:center;height:9mm;font-size:12px;font-weight:bold">{{ cbx(w.get('job_type') == 'Service') }} SERVICE &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; {{ cbx(w.get('job_type') == 'Fabrication') }} FABRICATION</td></tr></table>
<table class="wd" style="font-size:11px">
<tr><td class="lbl" style="width:25%">Job Number</td><td>: {{ w.get('job') or doc.job or '' }}</td></tr>
<tr><td class="lbl">Customer</td><td>: {{ doc.customer or '' }}</td></tr>
<tr><td class="lbl">Make</td><td>: {{ w.get('make') or doc.make or '' }}</td></tr>
<tr><td class="lbl">Model</td><td>: {{ w.get('model') or doc.model or '' }}</td></tr>
<tr><td class="lbl">Cooler Description</td><td>: {{ w.get('cooler_description') or '' }}</td></tr>
<tr><td class="lbl">Date Commenced</td><td>: {{ dt(w.get('date_commenced'), 'dd-mm-yyyy') }}</td></tr>
<tr><td class="lbl">Date Completed</td><td>: {{ dt(w.get('date_completed'), 'dd-mm-yyyy') }}</td></tr>
<tr><td colspan="2" style="padding:0">
<div style="font-weight:bold;font-style:italic;padding:1mm 3px;font-size:11px">Work carried Out :</div>
{% set wl = (w.get('work_carried_out') or '').replace('\r', '').split('\n')|select|list %}
<table class="rule">{% for i in range([22, wl|length]|max) %}<tr class="rule"><td>{% if i < wl|length %}{{ wl[i]|e }}{% else %}&nbsp;{% endif %}</td></tr>{% endfor %}</table>
</td></tr>
</table>
{% set sg = w.get('signature') %}
<table style="margin-top:0"><tr>
<td class="lbl" style="width:17%;height:9mm">Completed By:</td><td style="width:22%">: {{ w.get('completed_by') or '' }}</td>
<td class="lbl" style="width:13%">Signature</td><td style="width:22%">{% if sg and 'signature-placeholder' not in sg %}<img src="{{ sg }}" style="height:7mm">{% endif %}</td>
<td class="lbl" style="width:14%">Date Complete</td><td>{{ dt(w.get('date_complete'), 'dd-mm-yyyy') }}</td></tr></table>
<div style="text-align:right;font-size:8px;margin-top:1mm">Page {{ loop.index }} of {{ loop.length }}</div>
</div>
{% endfor %}""")

FORMATS["ISC Pick List"] = ("Engineering Package", STYLE + """<div class="isc"><h3>PICK LIST &nbsp;|&nbsp; NON RAW MATERIAL &nbsp;|&nbsp; NON STOCK ITEM &nbsp;|&nbsp; Attention: {{ doc.attention or 'PROCUREMENT' }}</h3>
<table><tr><td class="lbl">Branch Location</td><td>: {{ doc.branch_location or '' }}</td>
<td class="sec c">Approval Manager</td><td class="sec c">Procurement</td><td class="sec c">Inventory Control</td></tr>
<tr><td class="lbl">Customer</td><td>: {{ doc.customer }}</td><td rowspan="3">Name: {{ doc.approval_manager_name or '' }}<br>Date: {{ doc.get_formatted('approval_manager_date') if doc.approval_manager_date else '' }}<br>Sign: {{ doc.approval_manager_sign or '' }}</td>
<td rowspan="3">Name: {{ doc.procurement_name or '' }}<br>Date: {{ doc.get_formatted('procurement_date') if doc.procurement_date else '' }}<br>Sign: {{ doc.procurement_sign or '' }}</td>
<td rowspan="3">Name: {{ doc.inventory_control_name or '' }}<br>Date: {{ doc.get_formatted('inventory_control_date') if doc.inventory_control_date else '' }}<br>Sign: {{ doc.inventory_control_sign or '' }}</td></tr>
<tr><td class="lbl">Job Number</td><td>: <b>{{ doc.job }}</b></td></tr><tr><td class="lbl">Description</td><td>: {{ doc.job_description or '' }}</td></tr></table>
<table><tr class="sec"><th rowspan="2">No.</th><th rowspan="2">Stock Code</th><th rowspan="2">Description</th><th colspan="2">Size &amp; Spec.</th><th colspan="2">Quantity Request</th><th colspan="2">Quantity Issue</th><th colspan="2">Date</th><th colspan="2">Warehouse</th><th colspan="2">Supervisor</th><th rowspan="2">Name Transfer to Blue Sheet (Initial)</th></tr>
<tr class="sec"><th>Nominal</th><th>unit</th><th>Nominal</th><th>unit</th><th>Nominal</th><th>unit</th><th>Date Req.</th><th>Sec. Head (Name)</th><th>Date</th><th>Sign</th><th>Date</th><th>Sign</th></tr>
{% for r in doc.pick_list %}<tr><td>{{ loop.index }}</td><td>{{ r.item_code }}</td><td>{{ r.description }}</td><td>{{ r.size_nominal or '' }}</td><td>{{ r.size_unit or '' }}</td><td>{{ r.qty }}</td><td>{{ r.uom or '' }}</td><td>{{ r.issue_qty or '' }}</td><td>{{ r.issue_uom or '' }}</td><td>{{ r.get_formatted('date_required') if r.date_required else '' }}</td><td>{{ r.section_head or '' }}</td><td>{{ r.get_formatted('warehouse_date') if r.warehouse_date else '' }}</td><td>{{ r.warehouse_sign or '' }}</td><td>{{ r.get_formatted('supervisor_date') if r.supervisor_date else '' }}</td><td>{{ r.supervisor_sign or '' }}</td><td>{{ r.name_transfer_to_blue_sheet or '' }}</td></tr>{% endfor %}
{% for i in range(7 - (doc.pick_list|length)) if (doc.pick_list|length) < 7 %}<tr><td style="height:22px">&nbsp;</td>{% for k in range(15) %}<td></td>{% endfor %}</tr>{% endfor %}</table>
<table><tr><td style="height:60px"><b>Note :</b> {{ doc.notes or '' }}</td></tr></table>
<table><tr><th colspan="3">Drawings</th></tr>{% for d in doc.drawings %}<tr><td>{{ d.drawing_no }}</td><td>{{ d.description }}</td><td>{{ d.drawing_file or '' }}</td></tr>{% endfor %}</table>
<div class="ft">Doc No.: &nbsp; Date:</div></div>""")

FORMATS["ISC Material Request Sheet"] = ("Material Request", STYLE + CHK + """<div class="isc"><h3>MATERIAL REQUEST SHEET</h3>
<table class="nb"><tr><td class="nb" style="width:55%">Customer : <b>{{ doc.mr_customer or '' }}</b><br>Description : {{ doc.mr_description or '' }}<br>Department :
{{ chk(doc.mr_department == 'Workshop/Production') }} Workshop/Production &nbsp; {{ chk(doc.mr_department == 'Sales/Marketing') }} Sales/Marketing<br>
&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;{{ chk(doc.mr_department == 'Engineering') }} Engineering &nbsp; {{ chk(doc.mr_department == 'Office/QHSE') }} Office/QHSE</td>
<td class="nb">Indocool Branch Location : {{ doc.mr_branch_location or '' }}<br>Allocation : {{ chk(doc.mr_allocation == 'JN') }} JN : <b>{{ doc.job_number or '' }}</b> &nbsp; {{ chk(doc.mr_allocation == 'STOCK') }} STOCK :<br>
<b>MR No. : {{ doc.name }}</b> &nbsp; ({{ doc.mr_reason or doc.material_request_type }})</td></tr></table>
<table><tr class="sec"><th rowspan="2">No</th><th rowspan="2">Stock Code</th><th rowspan="2">Description</th><th rowspan="2">Size &amp; Specification</th><th colspan="2">Quantity</th><th rowspan="2">UOM</th><th colspan="2">Date</th><th colspan="2">Warehouse</th><th colspan="2">Supervisor</th><th rowspan="2">Name Transfer to BS (Initial Name)</th></tr>
<tr class="sec"><th>Request</th><th>Issue</th><th>Date Request</th><th>Section Head (Name)</th><th>Name</th><th>Sign</th><th>Name</th><th>Sign</th></tr>
{% for i in doc.items %}<tr><td>{{ loop.index }}</td><td>{{ i.item_code }}</td><td>{{ i.item_name }}</td><td>{{ i.size_specification or '' }}</td><td>{{ i.qty }}</td><td>{{ i.issue_qty or '' }}</td><td>{{ i.uom }}</td><td>{{ i.get_formatted('date_request') if i.date_request else '' }}</td><td>{{ i.section_head_name or '' }}</td><td>{{ i.warehouse_name or '' }}</td><td>{{ i.warehouse_sign or '' }}</td><td>{{ i.supervisor_name or '' }}</td><td>{{ i.supervisor_sign or '' }}</td><td>{{ i.name_transfer_to_bs or '' }}</td></tr>{% endfor %}
{% for n in range(12 - (doc.items|length)) if (doc.items|length) < 12 %}<tr><td style="height:20px">&nbsp;</td>{% for k in range(13) %}<td></td>{% endfor %}</tr>{% endfor %}</table>
<table style="width:70%"><tr class="sec c"><td>Approval Manager</td><td>Procurement</td><td>Inventory Control</td></tr>
<tr><td>Name : {{ doc.mr_approval_name or '' }}<br>Date : {{ doc.get_formatted('mr_approval_date') if doc.mr_approval_date else '' }}<br>Sign :</td>
<td>Name : {{ doc.mr_procurement_name or '' }}<br>Date : {{ doc.get_formatted('mr_procurement_date') if doc.mr_procurement_date else '' }}<br>Sign :</td>
<td>Name : {{ doc.mr_inventory_name or '' }}<br>Date : {{ doc.get_formatted('mr_inventory_date') if doc.mr_inventory_date else '' }}<br>Sign :</td></tr></table>
<div class="ft">Form # ISC-CD-WH10127 Rev.9 - 21 May 2025</div></div>""")

FORMATS["ISC Raw Material List"] = ("Raw Material List", STYLE + """<div class="isc"><table class="nb"><tr><td class="nb"><b>Branch Location:</b> {{ doc.branch_location or '' }}</td>
<td class="nb c"><b style="border:2px solid #000;padding:4px 18px">For Workshop</b></td><td class="nb"><small>Paint, Steel, Aluminium,<br>Stainless, Timber, etc.</small></td></tr></table>
<h3 style="border:0;text-align:left;font-size:15px">RAW MATERIAL LIST</h3>
<p><b>CUSTOMER</b> : {{ doc.customer }}<br><b>JOB #</b> : {{ doc.job }}<br><b>JOB DESCRIPTION</b> : {{ doc.job_description or '' }}</p>
<table><tr class="sec c"><th>Line Item</th><th>PART No. / SC No.</th><th>Material Description / Size</th><th>Cut Size</th><th>UOM</th><th>Qty</th><th>Total Unit Qty Cut Size</th><th>Date</th><th>User (Initial Name)</th><th>Name Transfer to Blue Sheet (Initial Name)</th></tr>
{% for r in doc['items'] %}<tr><td>{{ r.line_item }}</td><td>{{ r.part_no }}</td><td>{{ r.description or '' }}</td><td>{{ r.cut_size or '' }}</td><td>{{ r.uom or '' }}</td><td>{{ r.qty or '' }}</td><td>{{ r.total_unit_qty_cut_size or '' }}</td><td>{{ r.get_formatted('date') if r.date else '' }}</td><td>{{ r.user_initial or '' }}</td><td>{{ r.name_transfer_to_blue_sheet or '' }}</td></tr>{% endfor %}
{% for n in range(18 - (doc['items']|length)) if (doc['items']|length) < 18 %}<tr><td style="height:20px">&nbsp;</td>{% for k in range(9) %}<td></td>{% endfor %}</tr>{% endfor %}
<tr><td colspan="10"><b>Note: Must be stamped transfer to Blue Sheet and Signed by Manager</b></td></tr></table>
<div class="ft">Doc # CD10133 Rev. 3 &nbsp; Date : 17 March 2025</div></div>""")


def _for_work_order(html):
	"""The ISC Production Work Order layout, re-pointed at the ISC fields of ERPNext's Work Order."""
	import re
	fmap = {"job": "job_number", "customer": "wo_customer", "item_description": "wo_item_description", "equipment": "wo_equipment",
		"make": "wo_make", "model": "wo_model", "revision": "wo_revision", "sales_person": "wo_sales_person", "paint_colour": "wo_paint_colour",
		"final_packaging_type": "wo_final_packaging", "final_transport_type": "wo_final_transport"}
	for old, new in fmap.items():
		html = re.sub(r"\bdoc\.%s\b" % old, "doc." + new, html)
	return html


FORMATS["ISC Production Work Order"] = ("Work Order", _for_work_order(FORMATS["ISC Production Work Order"][1]))


PAGE = {"ISC Production Work Order": {"margin_top": 10, "margin_bottom": 10, "margin_left": 10, "margin_right": 10,
	"paper_size": "A4", "page_number": "Hide"}}


def install():
	for name, (doctype, html) in FORMATS.items():
		if frappe.db.exists("Print Format", name):
			frappe.db.set_value("Print Format", name, {"html": html, "doc_type": doctype, **PAGE.get(name, {})})
		else:
			frappe.get_doc({"doctype": "Print Format", "name": name, "doc_type": doctype, "module": "Indocool Demo", "standard": "No",
				"custom_format": 1, "print_format_type": "Jinja", "html": html, **PAGE.get(name, {})}).insert(ignore_permissions=True)
