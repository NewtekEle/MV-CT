// Client Script | DocType: Work Order | Name: Work Order - MV Assembly In-house / Outdoor
//
// User, 8 Dec 2026: a lot's assembly booked outdoors (subcontract PO + Subcontracting Order) that turns urgent must be
// made in-house - and the other way round - WITHOUT cancelling the FG work order. On an MV FG work order (one whose BOM
// has an AS- assembly, made by MV Work Orders) the Assembly menu offers the move the lot does not have yet:
//   "Move assembly in-house"  - when the FG work order names a Subcontracting Order
//   "Move assembly outdoors"  - otherwise (its WA- assembly work order is cancelled, a PO + SCO made)
// Both call the Server Script API mv_work_orders, action "switch". Only that lot's assembly changes; the FG work order,
// its cores, coils and primary stay. Refused, with nothing changed, once parts have gone to the job worker or the
// WA- has material issued.

frappe.ui.form.on("Work Order", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.docstatus === 2 || !frm.doc.sales_order) return;
		if (frm.doc.custom_parent_work_order) return;                 // FG work orders only
		if (["Completed", "Closed", "Stopped"].includes(frm.doc.status)) return;
		const rows = (frm.doc.required_items || []).map((r) => r.item_code || "");
		const as = rows.find((c) => c.startsWith("AS-"));
		if (!as) return;
		const run = (to, supplier) => frappe.call({
			method: "mv_work_orders",
			args: { sales_order: frm.doc.sales_order, action: "switch", work_order: frm.doc.name, to: to, supplier: supplier || "" },
			freeze: true,
			freeze_message: __("Moving the assembly ..."),
		}).then((r) => {
			const m = (r && r.message) || {};
			frappe.msgprint({
				title: to === "inhouse" ? __("Assembly moved in-house") : __("Assembly moved outdoors"),
				message: (m.said || []).map((x) => "&bull; " + frappe.utils.escape_html(x)).join("<br>")
					+ (m.assembly ? "<br><br><b>" + __("Assembly") + ":</b> " + frappe.utils.escape_html(String(m.assembly)) : ""),
				indicator: "green",
			});
			frm.reload_doc();
		});
		if (frm.doc.custom_subcontracting_order) {
			frm.add_custom_button(__("Move assembly in-house"), () => {
				frappe.confirm(
					__("Cancel Subcontracting Order {0} and its subcontract PO, and draft an in-house assembly work order for this lot ({1})? The FG work order stays.",
						[frm.doc.custom_subcontracting_order, frm.doc.qty]),
					() => run("inhouse"));
			}, __("Assembly"));
		} else {
			frm.add_custom_button(__("Move assembly outdoors"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Move assembly outdoors"),
					fields: [
						{ fieldtype: "HTML", options: "<p>" + __("The in-house assembly work order of this lot is cancelled (a draft one deleted) and a subcontract PO + Subcontracting Order is made. The FG work order stays.") + "</p>" },
						{ fieldname: "supplier", fieldtype: "Link", options: "Supplier", label: __("Job worker"),
						  description: __("Leave empty: the kV rule (up to 11 kV RJ, above Dreamtek).") },
					],
					primary_action_label: __("Move outdoors"),
					primary_action(v) { d.hide(); run("outdoor", v.supplier); },
				});
				d.show();
			}, __("Assembly"));
		}
	},
});
