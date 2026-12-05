# Server Script | Type: DocType Event | DocType: Design Note | Event: After Save
# Name: mv_item_spec
#
# Item Specification Master for MV CTs (16 Nov 2026): when an MVCT Design Note (is_mvct) has
# been read (1. Read Design File put its cores on it), the design is copied to its finished
# Item - section "MVCT Design (HT CT)": Item MVCT Detail (one row: electrical ratings, primary,
# terminals, mould, resin) and Item MVCT Core (one row per core). The attribute set the user
# declared final on 16 Nov 2026; see deploy/newtektest-2026-11-14-mvct-po1321/MV_ATTRIBUTES.md.
#
#   * existing Item attributes (model, ratio, burden, class, outer dimension = mould, Design
#     Note, Design Note Source, PS Vk / Ie / Rct, PS Cores) are written only where blank;
#   * sizes as the work order prints them: whole mm;
#   * only when something the Item takes changed (or the Item has no MV rows yet);
#   * the LT rules (dn_item_spec) are not used for an MVCT note, and this never touches an LT note.
# Same mapping as deploy/newtektest-2026-11-14-mvct-po1321/fill_item_mvct.py - change the two together.
#
# Sandbox: no imports, no str.format, no set(), no tuple unpacking, no re.

def numbers(text):
	out = []
	cur = ""
	for ch in ("%s" % (text or "",)) + " ":
		if ch.isdigit() or (ch == "." and cur and "." not in cur):
			cur = cur + ch
		else:
			if cur:
				out.append(frappe.utils.flt(cur))
			cur = ""
	return out


def mm(v):
	if v is None or v == "":
		return None
	return int(frappe.utils.flt(v) + 0.5)


def mm_join(text, numbers=numbers, mm=mm):
	# helpers as defaults: a sandbox function cannot see the others by name
	return "x".join(["%s" % (mm(x),) for x in numbers(text)])


def g(v):
	f = frappe.utils.flt(v)
	return ("%d" % (f,)) if f == int(f) else ("%s" % (f,))


def kind_of(cls):
	c = (cls or "").upper()
	if "P" not in c:
		return "Metering"
	if "PS" in c or "PX" in c:
		return "PS"
	return "Protection"


def tokens(name):
	out = {}
	parts = (name or "").split()
	if parts:
		out["model"] = parts[0]
	for x in parts[1:]:
		u = x.upper()
		if "/" in x and u.endswith("A") and "ratio" not in out:
			out["ratio"] = x
		elif u.endswith("VA") and "burden" not in out:
			out["burden"] = x
		elif u.startswith("CL") and "class" not in out:
			out["class"] = x[2:]
	return out


# A read MVCT note with no finished Item (20 Nov 2026, DN-2026-00132: opened from a review line
# that matched no Item): the Item is the one the customer was quoted - newest quotation first, the
# same model, ratio and classes as the sheet. Taken only when exactly one Item fits; otherwise the
# candidates are shown and nothing is set (CT item verification rule: quotation first, never a
# similar Item).
def quoted_item(doc, tokens=tokens):
	cust = doc.get("ct_customer") or frappe.db.get_value("Customer", {"customer_name": doc.customer}, "name") or doc.customer
	if not cust:
		return [None, []]
	want_model = (doc.model or "").strip().upper()
	want_ratio = ""
	for t in ("%s" % (doc.get("mv_ct_details") or "",)).replace(",", " ").split():
		if "/" in t and t.upper().endswith("A") and t[0].isdigit():
			want_ratio = t.upper()
			break
	want_cls = "/".join([c.strip().upper() for c in (doc.ct_class or "").split("/") if c.strip()])
	found = []
	for q in frappe.get_all("Quotation", filters={"party_name": cust, "docstatus": ["<", 2]}, fields=["name"], order_by="transaction_date desc, creation desc", limit_page_length=50):
		for r in frappe.get_all("Quotation Item", filters={"parent": q.name}, fields=["item_code", "item_name"]):
			tok = tokens(r.item_name)
			cls = (tok.get("class") or "").upper()
			if (tok.get("model") or "").upper() == want_model and (tok.get("ratio") or "").upper() == want_ratio and cls == want_cls:
				if r.item_code not in [x[0] for x in found]:
					found.append([r.item_code, q.name])
	if len(found) == 1:
		return [found[0][0], found]
	return [None, found]


if doc.get("is_mvct") and not doc.finished_item and doc.get("cores") and doc.cores[0].core_id and doc.status not in ("Cancelled", "Failed"):
	pick = quoted_item(doc)
	if pick[0]:
		iname = frappe.db.get_value("Item", pick[0], "item_name") or pick[0]
		frappe.db.set_value("Design Note", doc.name, {"finished_item": pick[0], "finished_item_status": "Exists",
			"item_code": pick[0], "item_name": iname[:140]})
		doc.finished_item = pick[0]
		frappe.msgprint("Finished Item %s taken from the customer's quotation %s." % (pick[0], pick[1][0][1]), alert=True, indicator="green")
	elif pick[1]:
		frappe.msgprint("More than one quoted Item fits this design - set the Finished Item by hand: %s" % (", ".join(["%s (%s)" % (x[0], x[1]) for x in pick[1]]),), indicator="orange")
	else:
		frappe.msgprint("No Item of this model, ratio and class is in the customer's quotations - Finished Item left empty.", indicator="orange")

# THE FINISHED ITEM MUST BE THE DESIGN (user, 4 Dec 2026, DN-AGT-2026-00141): the class 0.5 / 5P10 design was written to
# F1CN148H-034, the CL1.0/5P10 Item. Before anything is written, the Item's name - model, ratio, burden, classes - must say
# what the note's cores say. If it does not: the ONE existing Item that does is set on the note (and gets the design);
# none, or more than one, and nothing is written - "Item Not Created / Not Found" (the finished Item is never created).
# Rows this note had written to the wrong Item are taken off it.
def class_key(value):
	t = ("%s" % (value or "",)).upper().replace("CLASS", "").replace("CL", "")
	t = "".join(t.split()).replace("-", "").replace(":", "").replace(".0S", "S")
	body = t
	tail = ""
	if body.endswith("S") and body[:-1].replace(".", "", 1).isdigit():
		body = body[:-1]
		tail = "S"
	if body and body.replace(".", "", 1).isdigit():
		return ("%g" % (frappe.utils.flt(body),)) + tail
	return t


def item_fits(name, model, ratio, classes, burdens, tokens=tokens, class_key=class_key):
	t = tokens(name)
	if model and ("%s" % (t.get("model") or "",)).upper() != model.upper():
		return False
	if ratio and ("%s" % (t.get("ratio") or "",)).upper() != ratio.upper():
		return False
	if [class_key(x) for x in ("%s" % (t.get("class") or "",)).split("/") if x.strip()] != classes:
		return False
	ib = []
	for x in ("%s" % (t.get("burden") or "",)).upper().replace("VA", "").split("-"):
		if x.strip():
			ib.append(frappe.utils.flt(x))
	if burdens and ib:
		if len(ib) == 1:
			return not [b for b in burdens if b != ib[0]]
		return ib == burdens
	return True


ITEM_OK = True
if doc.get("is_mvct") and doc.finished_item and doc.get("cores") and doc.cores[0].core_id and doc.status not in ("Cancelled", "Failed"):
	fit_classes = [class_key(c.ct_class) for c in doc.cores]
	fit_burdens = [frappe.utils.flt(c.burden_va) for c in doc.cores if frappe.utils.flt(c.burden_va)]
	if len(fit_burdens) != len(doc.cores):
		fit_burdens = []
	fit_model = (doc.model or "").strip()
	cur_name = frappe.db.get_value("Item", doc.finished_item, "item_name") or ""
	fit_ratio = tokens(cur_name).get("ratio") or ""
	if [x for x in fit_classes if x] and not item_fits(cur_name, fit_model, fit_ratio, fit_classes, fit_burdens):
		ITEM_OK = False
		wrong = doc.finished_item
		want = "%s %s %s CL%s" % (fit_model, fit_ratio, ("-".join(["%g" % (b,) for b in fit_burdens]) + "VA") if fit_burdens else "",
								  "/".join([("%s" % (c.ct_class or "",)).upper() for c in doc.cores]))
		right = []
		for r in frappe.get_all("Item", filters={"item_name": ["like", "%s %s%%" % (fit_model, fit_ratio)], "disabled": 0},
								fields=["name", "item_name", "item_group"], limit_page_length=500):
			u = ("%s" % (r.name,)).upper()
			if r.item_group in ("SFG", "Services") or u.startswith("AS-") or u.startswith("CO") or u.startswith("PR-") or u.startswith("SC-"):
				continue
			if item_fits(r.item_name, fit_model, fit_ratio, fit_classes, fit_burdens):
				right.append(r.name)
		# this note's own rows on the wrong Item come off it
		if frappe.db.get_value("Item MVCT Detail", {"parent": wrong, "parenttype": "Item", "design_note": doc.name}, "name"):
			wi = frappe.get_doc("Item", wrong)
			wi.set("custom_mvct_details", [])
			wi.set("custom_mvct_cores", [])
			wi.flags.ignore_mandatory = True
			wi.flags.ignore_validate = True
			wi.save(ignore_permissions=True)
			frappe.msgprint("The MV design of %s was taken off %s (%s) - it is not this design." % (doc.name, wrong, cur_name), indicator="orange")
		if len(right) == 1:
			rname = frappe.db.get_value("Item", right[0], "item_name") or right[0]
			frappe.db.set_value("Design Note", doc.name, {"finished_item": right[0], "finished_item_status": "Exists",
				"item_code": right[0], "item_name": rname[:140]})
			doc.finished_item = right[0]
			ITEM_OK = True
			frappe.msgprint("Finished Item changed from %s (%s) to %s (%s) - the design is %s." % (wrong, cur_name, right[0], rname, want),
							indicator="green", title="Finished Item corrected")
		elif right:
			frappe.msgprint("%s (%s) is not this design (%s). More than one Item fits: %s - set the right one as the Finished Item. Nothing was written to an Item." % (
				wrong, cur_name, want, ", ".join(right[:6])), indicator="red", title="Finished Item does not fit the design")
		else:
			frappe.msgprint("%s (%s) is not this design (%s). Item Not Created / Not Found - create the Item %s, set it as the Finished Item and save again. Nothing was written to an Item." % (
				wrong, cur_name, want, want), indicator="red", title="Item Not Created / Not Found")

# A cancelled or failed note never writes to the Item (20 Nov 2026: duplicates of a PO uploaded twice).
# Only where the Item's MVCT tables exist (22 Nov 2026 review): without them the count below and the
# Item write would fail every MVCT Design Note save.
item_meta = frappe.get_meta("Item")
mv_tables = item_meta.has_field("custom_mvct_details") and item_meta.has_field("custom_mvct_cores") and frappe.db.exists("DocType", "Item MVCT Core")
if mv_tables and ITEM_OK and doc.get("is_mvct") and doc.finished_item and doc.get("cores") and doc.cores[0].core_id and doc.status not in ("Cancelled", "Failed"):
	cores = []
	i = 0
	for c in doc.cores:
		i = i + 1
		k = kind_of(c.ct_class)
		isf = None
		if c.alf:
			isf = ("ISF < " if k == "Metering" else "ALF ") + g(c.alf)
		cores.append({
			"core_no": "Core %s" % (i,), "kind": k, "ct_class": c.ct_class, "burden_va": c.burden_va or None, "isf_alf": isf,
			"core_material": c.core_material, "core_shape": c.core_shape, "terminal_marking": "%sS1 - %sS2" % (i, i),
			"core_id": mm_join(c.core_id), "core_od": mm_join(c.core_od), "core_height_mm": mm(c.core_height_mm),
			"core_stack_mm": c.core_stack_mm, "core_weight_kg": c.core_weight_kg, "coil_size": mm_join(c.coil_dimension) or None,
			"wire_swg": c.wire_swg, "secondary_turns": c.total_turns, "layers": c.number_of_layers,
			"copper_weight_kg": c.copper_weight_kg, "winding_method": c.get("winding_method"), "terminal_side": c.get("terminal_side"),
			"rct_75c_ohm": c.resistance_ohm, "rct_limit_ohm": c.rct_limit_ohm or None,
			"voltage_required_v": c.voltage_required_v or None, "voltage_developed_v": c.voltage_developed_v or None,
			"imag_ma": c.get("imag_design_ma") or None, "imag_limit_ma": c.get("imag_limit_ma") or None,
			"design_error": c.get("design_error") or None, "design_error_limit": c.get("design_error_limit"),
		})
	metering_isf = None
	for c in doc.cores:
		if kind_of(c.ct_class) == "Metering" and c.alf and metering_isf is None:
			metering_isf = "< " + g(c.alf)
	mould = []
	for f in ["mould_c", "mould_d", "mould_e"]:
		if doc.get(f):
			mould.append(g(doc.get(f)))
	source = doc.design_file or ""
	detail = {
		"model": doc.model, "no_of_cores": len(doc.cores), "ct_details": (doc.get("mv_ct_details") or "").strip(),
		"primary_turns": frappe.utils.flt(doc.primary_turns) or None, "secondary_turns": doc.total_turns,
		"strip_width_mm": doc.get("mv_primary_strip_width_mm"), "strip_thickness_mm": doc.get("mv_primary_strip_thickness_mm"),
		"strip_nos": doc.get("mv_primary_strip_nos"), "primary_copper_kg": doc.get("mv_primary_copper_kg"),
		"current_density": doc.get("mv_current_density"), "strip_length_mm": mm(doc.get("mv_primary_strip_length_mm")),
		"former_size": doc.get("mv_former_size"), "primary_terminal": doc.get("mv_primary_terminal"),
		"terminal_material": doc.get("mv_primary_terminal_material"),
		"sec_terminal_orientation": doc.get("mv_sec_terminal_p2"), "mould_size": " x ".join(mould),
		"mounting_plate": doc.base_clamp, "resin_weight_kg": doc.resin_weight_kg, "isf": metering_isf,
		"tolerance": doc.tolerance, "winding_instruction": doc.winding_instruction,
		"design_note": doc.name, "source_file": source,
		"rated_voltage_kv": doc.get("mv_hv_kv"), "bil": doc.get("mv_bil"), "stc_ka": doc.get("mv_stc_ka"),
		"stc_duration_s": doc.get("mv_stc_s"), "peak_dynamic_ka": doc.get("mv_peak_dynamic_ka"),
		"thermal_current_factor": doc.get("mv_thermal_factor"),
	}
	before = doc.get_doc_before_save()
	has_rows = frappe.db.count("Item MVCT Core", {"parent": doc.finished_item, "parenttype": "Item"})
	changed = True
	# the Item's rows must also name this note: another note's rows, or a newly set Item, count as a change
	rows_note = frappe.db.get_value("Item MVCT Detail", {"parent": doc.finished_item, "parenttype": "Item"}, "design_note")
	if before and has_rows and before.get("is_mvct") and before.get("cores") and rows_note == doc.name and before.get("finished_item") == doc.finished_item:
		# the same note saved again with the same design: the Item is left alone
		changed = "%s" % ([before.get("mv_ct_details"), before.get("total_turns"), before.get("resin_weight_kg"),
			before.get("mv_hv_kv"), before.get("design_file"), [[x.core_id, x.core_od, x.core_height_mm, x.coil_dimension,
			x.wire_swg, x.copper_weight_kg, x.resistance_ohm, x.get("imag_design_ma"), x.get("winding_method"), x.get("imag_limit_ma"), x.rct_limit_ohm, x.voltage_required_v] for x in before.cores]],) != "%s" % (
			[doc.get("mv_ct_details"), doc.get("total_turns"), doc.get("resin_weight_kg"), doc.get("mv_hv_kv"), doc.get("design_file"),
			[[x.core_id, x.core_od, x.core_height_mm, x.coil_dimension, x.wire_swg, x.copper_weight_kg, x.resistance_ohm,
			x.get("imag_design_ma"), x.get("winding_method"), x.get("imag_limit_ma"), x.rct_limit_ohm, x.voltage_required_v] for x in doc.cores]],)
	if changed:
		try:
			item = frappe.get_doc("Item", doc.finished_item)
			item.set("custom_mvct_details", [detail])
			item.set("custom_mvct_cores", cores)
			tok = tokens(item.item_name)
			fills = [["custom_model", tok.get("model")], ["custom_ratio", tok.get("ratio")], ["custom_burden", tok.get("burden")],
					 ["custom_class", tok.get("class")], ["custom_outer_diameter", "X".join(mould)],
					 ["custom_design_note", doc.name], ["custom_design_note_source", source]]
			for pair in fills:
				if pair[1] and item_meta.has_field(pair[0]) and not ("%s" % (item.get(pair[0]) or "",)).strip():
					item.set(pair[0], pair[1])
			# PS limits only into the PS fields this site's Item has (production has Vk min and Rct max,
			# not Ie max / Ie at / the PS Cores table - 22 Nov 2026).
			ps = [r for r in cores if r["kind"] == "PS"]
			if ps:
				p = ps[0]
				if p["voltage_required_v"] and item_meta.has_field("custom_ps_vk_min") and not item.get("custom_ps_vk_min"):
					item.custom_ps_vk_min = p["voltage_required_v"]
				if p["imag_limit_ma"] and item_meta.has_field("custom_ps_ie_max") and not item.get("custom_ps_ie_max"):
					item.custom_ps_ie_max = p["imag_limit_ma"]
				if p["rct_limit_ohm"] and item_meta.has_field("custom_ps_rct_max") and not item.get("custom_ps_rct_max"):
					item.custom_ps_rct_max = p["rct_limit_ohm"]
				if item_meta.has_field("custom_ps_cores") and not item.get("custom_ps_cores"):
					for r in ps:
						item.append("custom_ps_cores", {"core_number": frappe.utils.cint(r["core_no"].split()[1]), "vk_min": r["voltage_required_v"],
							"ie_max": r["imag_limit_ma"], "ie_at": "Vk/2", "rct_max": r["rct_limit_ohm"],
							"source_note": "MVCT %s: Vk dev %s V, Rct 75C %s Ohm, Imag %s mA (%s)" % (r["core_no"], r["voltage_developed_v"], r["rct_75c_ohm"], r["imag_ma"], doc.name)})
			# Only the MV attributes and a few blank fields change, so the Item's own validation is not run:
			# on production 154 Items fail it (mandatory taxes row) and would never get their MV attributes.
			item.flags.ignore_mandatory = True
			item.flags.ignore_validate = True
			item.save(ignore_permissions=True)
			frappe.msgprint("MV attributes of %s updated from %s." % (doc.finished_item, doc.name), alert=True, indicator="green")
		except Exception:
			frappe.log_error("MV attributes not written to %s from %s" % (doc.finished_item, doc.name), "mv_item_spec")
			frappe.msgprint("The MV attributes could NOT be written to Item %s - see Error Log (mv_item_spec)." % (doc.finished_item,), indicator="red")
