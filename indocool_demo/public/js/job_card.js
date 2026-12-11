// ISC: the Job Card is only a status + quantity acknowledgement here — not a live timer
// and not where labour is attributed (that's the Daily Time Sheet). So we hide the stock
// timer/dashboard widget and expose two plain buttons:
//   Start Job      -> records that the operation has started (no employee, no stopwatch)
//   Complete Job   -> asks the completed quantity, then submits (this completes the card)
frappe.ui.form.on("Job Card", {
	refresh(frm) {
		inject_hide_css();
		if (frm._jcd_timer_interval) {
			clearInterval(frm._jcd_timer_interval);
			frm._jcd_timer_interval = null;
		}
		if (frm.doc.docstatus !== 0) return;

		const started = (frm.doc.time_logs || []).some((r) => r.from_time);
		const done = frm.doc.for_quantity && flt(frm.doc.total_completed_qty) >= flt(frm.doc.for_quantity);

		if (!started) {
			frm.add_custom_button(__("Start Job"), () => start_job(frm)).addClass("btn-primary");
		} else if (!done) {
			frm.add_custom_button(__("Complete Job"), () => complete_job(frm)).addClass("btn-primary");
		}
	},
});

function inject_hide_css() {
	if (document.getElementById("isc-jc-hide")) return;
	$(`<style id="isc-jc-hide">.job-card-dashboard-widget{display:none !important;}</style>`).appendTo("head");
}

function start_job(frm) {
	// Just mark the operation started — an open time log (no employee, no end time).
	frm.add_child("time_logs", { from_time: frappe.datetime.now_datetime() });
	frm.refresh_field("time_logs");
	frm.save().then(() => frappe.show_alert({ message: __("Job started"), indicator: "green" }));
}

function complete_job(frm) {
	frappe.prompt(
		[{ fieldname: "qty", label: __("Completed Qty"), fieldtype: "Float", reqd: 1, default: frm.doc.for_quantity }],
		(v) => {
			const now = frappe.datetime.now_datetime();
			const open = (frm.doc.time_logs || []).filter((r) => !r.to_time);
			if (open.length) {
				open[open.length - 1].to_time = now;
				open[open.length - 1].completed_qty = v.qty;
			} else {
				frm.add_child("time_logs", { from_time: now, to_time: now, completed_qty: v.qty });
			}
			frm.refresh_field("time_logs");
			frm.savesubmit().then(() => frappe.show_alert({ message: __("Job completed"), indicator: "green" }));
		},
		__("Complete Job"),
		__("Complete")
	);
}
