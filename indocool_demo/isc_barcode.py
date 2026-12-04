"""UPC-A barcode generator (pure Python, no external dependency) for ISC labels.

The client's most-stressed requirement is a UPC-A barcode of the job number.
There is no barcode library in the bench env, so this renders the barcode as an
inline <svg>, which works in both the browser print preview and the chrome PDF
generator (no raster/binary step needed).

UPC-A encodes exactly 11 data digits + 1 check digit. ISC job numbers are short
(5-digit), so the value's digits are left-padded with zeros to 11 and the check
digit is computed. Exposed to print-format Jinja as `upca_barcode(value)`.
"""
import frappe

# 7-module patterns for the left half ("L" / odd-parity codes)
_L = {
	"0": "0001101", "1": "0011001", "2": "0010011", "3": "0111101", "4": "0100011",
	"5": "0110001", "6": "0101111", "7": "0111011", "8": "0110111", "9": "0001011",
}
# right half ("R" codes) is the bitwise complement of the matching L code
_R = {d: "".join("1" if c == "0" else "0" for c in p) for d, p in _L.items()}


def _check_digit(d11):
	odd = sum(int(d11[i]) for i in range(0, 11, 2))   # positions 1,3,5,7,9,11
	even = sum(int(d11[i]) for i in range(1, 11, 2))   # positions 2,4,6,8,10
	return str((10 - (odd * 3 + even) % 10) % 10)


def to_upca_digits(value):
	"""Return the 12 UPC-A digits (11 data + check) for an arbitrary value."""
	digits = "".join(ch for ch in str(value or "") if ch.isdigit())
	if len(digits) == 12:
		return digits  # already a full UPC-A (incl. check digit)
	digits = digits[-11:].zfill(11)
	return digits + _check_digit(digits)


def _module_bits(d12):
	bits = "101"                                   # left guard
	bits += "".join(_L[d] for d in d12[:6])        # left 6 digits
	bits += "01010"                                # centre guard
	bits += "".join(_R[d] for d in d12[6:])        # right 6 digits
	bits += "101"                                  # right guard
	return bits                                    # 95 modules total


@frappe.whitelist()
def upca_barcode(value, module_width=2, bar_height=60, quiet=9, show_text=1):
	"""Inline SVG UPC-A barcode for `value`. Returns a string safe for HTML.

	module_width : px per narrow module (barcode width scales with this)
	bar_height   : px height of the bars
	quiet        : quiet-zone width in modules on each side (spec minimum = 9)
	show_text    : render the 12 human-readable digits under the bars
	"""
	module_width = float(module_width)
	bar_height = float(bar_height)
	quiet = int(quiet)
	show_text = int(show_text)

	d12 = to_upca_digits(value)
	bits = _module_bits(d12)
	n = len(bits)
	text_h = 16 if show_text else 0
	w = (n + 2 * quiet) * module_width
	h = bar_height + text_h

	rects = []
	x = quiet * module_width
	for b in bits:
		if b == "1":
			rects.append('<rect x="%.2f" y="0" width="%.2f" height="%.2f"/>' % (x, module_width, bar_height))
		x += module_width

	text = ""
	if show_text:
		text = ('<text x="%.2f" y="%.2f" text-anchor="middle" font-family="monospace" '
			'font-size="13" letter-spacing="2">%s</text>' % (w / 2, h - 3, " ".join(d12)))

	return ('<svg xmlns="http://www.w3.org/2000/svg" width="%.2f" height="%.2f" viewBox="0 0 %.2f %.2f">'
		'<rect width="%.2f" height="%.2f" fill="#ffffff"/><g fill="#000000">%s</g>%s</svg>'
		% (w, h, w, h, w, h, "".join(rects), text))


# ---------------------------------------------------------------------------
# Code 128 (subset B) - variable length; a scanner returns EXACTLY the encoded
# string (e.g. the 5-digit job number "00001"), unlike fixed-length UPC-A.
# ---------------------------------------------------------------------------

# 107 symbol patterns as element widths (bar, space, bar, space, bar, space).
# Indices 0-102 = data, 103-105 = Start A/B/C, 106 = Stop (13 modules).
_C128 = (
	"212222", "222122", "222221", "121223", "121322", "131222", "122213", "122312", "132212", "221213",
	"221312", "231212", "112232", "122132", "122231", "113222", "123122", "123221", "223211", "221132",
	"221231", "213212", "223112", "312131", "311222", "321122", "321221", "312212", "322112", "322211",
	"212123", "212321", "232121", "111323", "131123", "131321", "112313", "132113", "132311", "211313",
	"231113", "231311", "112133", "112331", "132131", "113123", "113321", "133121", "313121", "211331",
	"231131", "213113", "213311", "213131", "311123", "311321", "331121", "312113", "312311", "332111",
	"314111", "221411", "431111", "111224", "111422", "121124", "121421", "141122", "141221", "112214",
	"112412", "122114", "122411", "142112", "142211", "241211", "221114", "413111", "241112", "134111",
	"111242", "121142", "121241", "114212", "124112", "124211", "411212", "421112", "421211", "212141",
	"214121", "412121", "111143", "111341", "131141", "114113", "114311", "411113", "411311", "113141",
	"114131", "311141", "411131", "211412", "211214", "211232", "2331112",
)
_C128_START_B = 104
_C128_STOP = 106


def _code128b_values(data):
	values = [_C128_START_B]
	checksum = _C128_START_B
	for i, ch in enumerate(data):
		v = ord(ch) - 32          # Code B: ASCII 32..127 -> value 0..95
		values.append(v)
		checksum += (i + 1) * v
	values.append(checksum % 103)
	values.append(_C128_STOP)
	return values


@frappe.whitelist()
def code128_barcode(value, module_width=2, bar_height=60, quiet=10, show_text=1):
	"""Inline SVG Code 128-B barcode for `value`. A scanner returns the exact
	string that was encoded (so a 5-digit job number scans back as 5 digits)."""
	module_width = float(module_width)
	bar_height = float(bar_height)
	quiet = int(quiet)
	show_text = int(show_text)

	data = str(value or "")
	segments = []  # (is_bar, width_in_modules)
	for v in _code128b_values(data):
		is_bar = True
		for ch in _C128[v]:
			segments.append((is_bar, int(ch)))
			is_bar = not is_bar

	total_modules = sum(w for _, w in segments)
	text_h = 16 if show_text else 0
	w = (total_modules + 2 * quiet) * module_width
	h = bar_height + text_h

	rects = []
	x = quiet * module_width
	for is_bar, width in segments:
		ww = width * module_width
		if is_bar:
			rects.append('<rect x="%.2f" y="0" width="%.2f" height="%.2f"/>' % (x, ww, bar_height))
		x += ww

	text = ""
	if show_text:
		text = ('<text x="%.2f" y="%.2f" text-anchor="middle" font-family="monospace" '
			'font-size="14" letter-spacing="4">%s</text>' % (w / 2, h - 3, data))

	return ('<svg xmlns="http://www.w3.org/2000/svg" width="%.2f" height="%.2f" viewBox="0 0 %.2f %.2f">'
		'<rect width="%.2f" height="%.2f" fill="#ffffff"/><g fill="#000000">%s</g>%s</svg>'
		% (w, h, w, h, w, h, "".join(rects), text))
