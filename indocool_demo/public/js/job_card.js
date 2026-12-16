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

		const started = Boolean(frm.doc.custom_started);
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
	// Mark the operation started — status only, no time log. Labour (clean employee
	// time-log rows) is attributed on the Daily Time Sheet, never on the Job Card itself.
	frm.set_value("custom_started", 1);
	frm.save().then(() => frappe.show_alert({ message: __("Job started"), indicator: "green" }));
}

function complete_job(frm) {
	frappe.prompt(
		[{ fieldname: "qty", label: __("Completed Qty"), fieldtype: "Float", reqd: 1, default: frm.doc.for_quantity }],
		(v) => {
			// Record the completed quantity on the card (not as a time log) and submit.
			frm.set_value("custom_completed_qty", v.qty);
			frm.savesubmit().then(() => frappe.show_alert({ message: __("Job completed"), indicator: "green" }));
		},
		__("Complete Job"),
		__("Complete")
	);
}
