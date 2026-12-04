"""Company Letter Head for PT Indocool Solusi Cemerlang.

Header = recreated "ISC" circular emblem (matches the mark on ISC's own
Pick List / Blue Sheet forms) + wordmark + tagline.
Footer = verified company address / sites / website.

The official raster logo could not be reliably retrieved online (indocool.co.id
is a client-side SPA). To drop in the real logo once you have the file:
    bench --site indocool.demo execute indocool_demo.branding.set_logo --kwargs "{'path':'/absolute/path/to/logo.png'}"

Run:  bench --site indocool.demo execute indocool_demo.branding.setup_letter_head
"""
import base64
import os

import frappe

NAME = "Indocool"
LOGO_FILE = "indocool_logo.png"  # committed in indocool_demo/public/ (official logo, 144x144)

# --- fallback emblem if the committed logo file is missing (recreated ISC mark) ---
FALLBACK_EMBLEM = """
<svg width="82" height="82" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">
  <circle cx="50" cy="50" r="48" fill="#0B4F8A"/><circle cx="50" cy="50" r="38" fill="#fff"/>
  <text x="50" y="66" text-anchor="middle" font-family="Arial" font-size="28" font-weight="800" fill="#0B4F8A">ISC</text>
</svg>
"""


def _emblem_html():
	"""Return the official logo as a self-contained base64 <img>, else the fallback mark."""
	path = os.path.join(frappe.get_app_path("indocool_demo"), "public", LOGO_FILE)
	if os.path.isfile(path):
		with open(path, "rb") as f:
			b64 = base64.b64encode(f.read()).decode()
		return f'<img src="data:image/png;base64,{b64}" width="82" height="82" style="display:block;" alt="Indocool"/>'
	return FALLBACK_EMBLEM


HEADER_TMPL = """
<table style="width:100%;border-collapse:collapse;font-family:'Helvetica Neue',Arial,sans-serif;">
  <tr>
    <td style="width:96px;vertical-align:middle;">__EMBLEM__</td>
    <td style="vertical-align:middle;padding-left:16px;">
      <div style="font-size:22px;font-weight:800;color:#0B4F8A;letter-spacing:.4px;line-height:1.1;">
        PT. INDOCOOL SOLUSI CEMERLANG</div>
      <div style="font-size:10.5px;font-weight:700;color:#2AA3C4;letter-spacing:4px;text-transform:uppercase;margin-top:3px;">
        Heat Exchanger Specialist</div>
      <div style="font-size:8.5px;color:#777;letter-spacing:.6px;margin-top:2px;">
        Radiator &middot; Oil Cooler &middot; Aftercooler &middot; Tube Bundle &mdash; Service &amp; Supplier</div>
    </td>
    <td style="vertical-align:top;text-align:right;font-size:8.5px;color:#777;width:150px;line-height:1.5;">
      <div style="font-weight:700;color:#0B4F8A;">Head Office &mdash; Bogor</div>
      <div>Balikpapan &middot; Sangatta</div>
      <div style="color:#0B4F8A;font-weight:600;">www.indocool.co.id</div>
    </td>
  </tr>
</table>
<div style="height:3px;background:linear-gradient(90deg,#0B4F8A 0%,#2AA3C4 70%,#F7A81B 100%);margin-top:10px;border-radius:2px;"></div>
"""


def _header_html():
	return HEADER_TMPL.replace("__EMBLEM__", _emblem_html())

FOOTER = """
<div style="font-family:Arial,sans-serif;border-top:1.5px solid #0B4F8A;padding-top:6px;text-align:center;font-size:8.5px;color:#666;line-height:1.5;">
  <div><b style="color:#0B4F8A;">Head Office:</b> Jl. Lanbau No. 178, RT 005 / RW 005, Leuwinutug, Citeureup, Bogor Regency, West Java 16810, Indonesia</div>
  <div><b style="color:#0B4F8A;">Operational Sites:</b> Balikpapan &amp; Sangatta, East Kalimantan &nbsp;&middot;&nbsp; <b style="color:#0B4F8A;">Web:</b> www.indocool.co.id</div>
  <div style="color:#999;">Tel: +62 (&hellip;) &hellip;&hellip;&hellip; &nbsp;&middot;&nbsp; Email: info@indocool.co.id &nbsp;<i>(please confirm official phone &amp; email)</i></div>
</div>
"""


def setup_letter_head():
	existing = frappe.db.exists("Letter Head", NAME)
	doc = frappe.get_doc("Letter Head", NAME) if existing else frappe.new_doc("Letter Head")
	doc.letter_head_name = NAME
	doc.source = "HTML"
	doc.footer_source = "HTML"
	doc.content = _header_html()
	doc.footer = FOOTER
	doc.is_default = 1
	doc.disabled = 0
	doc.save(ignore_permissions=True)
	frappe.db.commit()
	print(("Updated" if existing else "Created") + f" Letter Head '{NAME}' (default). content={len(doc.content or '')} chars, footer={len(doc.footer or '')} chars")
	return doc.name


def preview(doctype="Office Work Order", name="00001", print_format="ISC Office Work Order",
		out="/private/tmp/claude-501/s/813916668304/scratchpad/indocool_letterhead.pdf"):
	"""Render a real document with the ISC print format + Indocool letter head (chrome PDF)."""
	pdf = frappe.get_print(doctype, name, print_format, as_pdf=True, letterhead=NAME)
	with open(out, "wb") as f:
		f.write(pdf)
	print("Wrote", out, len(pdf), "bytes")
	return out


def set_logo(path):
	"""Swap the recreated emblem for a real logo image file (header becomes image-based)."""
	import os
	if not os.path.isfile(path):
		frappe.throw(f"File not found: {path}")
	with open(path, "rb") as f:
		content = f.read()
	fname = os.path.basename(path)
	filedoc = frappe.get_doc({"doctype": "File", "file_name": fname, "is_private": 0,
		"content": content}).insert(ignore_permissions=True)
	doc = frappe.get_doc("Letter Head", NAME)
	doc.source = "Image"
	doc.image = filedoc.file_url
	doc.align = "Left"
	doc.save(ignore_permissions=True)
	frappe.db.commit()
	print(f"Letter Head '{NAME}' now uses image {filedoc.file_url}")
