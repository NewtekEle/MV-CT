# Server Script | Type: API | Method: mv_bom_build
#
# MV (MVCT / HT CT) BOM, user's briefs of 22 Nov 2026 - newtektest. Button "2. Create MV BOM" on
# an MVCT Design Note (is_mvct, finished_item filled by mv_item_spec). The rules are
# job_cards/mv_bom.py's (tests in tests/test_mv_bom.py) - change the two together.
#
#   args: docname, action = "plan" (nothing written, the plan back) | "build"
#
# 27 Nov 2026 (Newtek, meeting with Ankush Sir - units): kraft, red pigment, solder and copper strip are
# calculated and booked in Kg; K-13 is calculated in kg and booked in Nos (1 Nos = 1 kg). Kraft is kg per
# core (kraft_kg_per_core, 0.02 = Newtek's current BOM figure) until kraft_gsm is set, then from the core size.
# 27 Nov 2026 (user, "MVCT BOM Logic Modification"): a further SFG, PRIMARY (code PR-<FG>, name
# "PRIMARY <FG name>"), holds the primary copper strip (1 strip DPC, 2+ BCS) and the primary terminal(s);
# the ASSY BOM takes COIL + PRIMARY. Core rows of the COIL BOM are NOT Do Not Explode any more: they
# name the core Item's own BOM. The work orders (Core, Coil, Assembly, Primary, FG) are drafted by
# mv_work_orders from a Sales Order, single-level, so no material is issued twice.
# 30 Nov 2026 (user, "Primary BOM Material Requirements and Assembly BOM Updates"): the PRIMARY BOM
# holds six materials - primary terminal(s), copper strip, ONE MS Hex bolt size by the number of strips
# (1-2 M8x12, 3-4 M8x16, 5+ M8x20; 2 per Primary, one per terminal), the strip's cotton tape (moved from
# ASSY, same formula), polyester film over the strip (the same strip formula with the 20 mm film -
# there was no strip polyester on ASSY before) and MS PLATE (44X20X3) x 2. MS PLATE 40X20X3 (RMPP-108)
# is no longer booked on any level. The 44X20X3 plate is RM00552 (production review, 1 Dec 2026: on production
# RM00552 IS "MS PLATE (44X20X3)"; test's RM00870 of 30 Nov is not on production and is not used).
# Levels, as the design team's own MV BOMs (20 Nov 2026):
#   COIL  cores + their MV wrapping + secondary copper wire. Core rows are Do Not Explode and name
#         no BOM (user, 24 Nov 2026): the coil work order takes each core whole, from its own core
#         work order. Because of that NO MV core BOM is made - a BOM of the core's own would never
#         be exploded here, so its cotton / polyester would never be issued or costed. The wrapping
#         (cotton tape + polyester film 2 mil x 20, one layer over each core's surface) is booked on
#         THIS BOM instead; kraft paper 25 mm stays on the ASSY BOM. The core's own default (LV) BOM
#         is never touched. Coil rows otherwise: the Item's own coil BOM, else from the design
#         (core Items by size + material, wire by SWG x the design's copper kg).
#   ASSY  coil + primary + the sheet's ASSEMBLY column: secondary terminals, solder, polyester after
#         winding, cello 24, FG sleeves R / B / W, PU foam, NO-Max paper, gum, brackets.
#   FG    assy + hardware, resin, packing (kept from the model's existing BOM) + washer = 2 x screw.
# The OLD BOM is the Item's own default FG BOM (and its ASSY), else the newest MV FG BOM of the same
# model; OLD -> NEW: Manila 20/10 mil, Press Board 1mm, Cello 12mm, FG Sleeve 3 Mm / 1.5 Mm dropped,
# RM00552 -> RMPP-108. A level whose BOM already says exactly this is reused, else a new BOM is
# made, submitted and made the default; older BOMs are left as they are.
# Rule values: Design Note Settings > mv_bom_rules (JSON) over RULES below.
#
# Sandbox: no imports, no str.format, no set(), no tuple unpacking, no regex,
# no augmented assignment to items.

docname = frappe.form_dict.get("docname")
action = frappe.form_dict.get("action") or "plan"
if not docname:
	frappe.throw("docname is required")
doc = frappe.get_doc("Design Note", docname)
if not doc.has_permission("read"):
	frappe.throw("You may not open %s." % (docname,))
if action == "build" and not doc.has_permission("write"):
	frappe.throw("You may not change %s." % (docname,))
if not doc.get("is_mvct"):
	frappe.throw("%s is not an MVCT design - use 2. Create Items & BOM." % (docname,))
if not doc.finished_item:
	frappe.throw("%s has no Finished Item yet - read the design file first (the Item's MV attributes come from it)." % (docname,))

flt = frappe.utils.flt
PI = 3.141592653589793
COMPANY = frappe.db.get_single_value("Global Defaults", "default_company") or "Newtek Electricals Private Limited"

R = {
	"item_sec_terminal": "RMBR-022", "item_solder": "RMS-012", "item_brass_screw": "RMBR-049",
	"item_brass_washer": "RMBR-036", "item_pu_foam": "RMPM-070", "item_cello_24": "RMIM-096",
	"item_cotton": "RMIM-091", "item_polyester": "RMIM-082", "item_kraft": "RMIM-072",
	"item_sleeve_red": "RMIM-010", "item_sleeve_black": "RMIM-009", "item_sleeve_white": "",
	"item_term_brass": "RMBR-018", "item_term_copper": "RMCT-003",
	"item_term_brass_hc": "RM00007", "item_term_copper_hc": "RM00112",
	"strip_items": {"15x1": "RMCS-003", "15x1.5": "RMCS-017", "17x1": "RMCS-007", "17x1.5": "RMCS-015",
					"20x1": "RMCS-009", "20x1.5": "RMCS-005", "10x1.2": "", "10x1": ""},
	# User, 22 Nov 2026: ONE primary strip -> DPC (paper covered), 2 or more strips -> BCS (bare).
	"strip_items_dpc": {"15x1": "RMCS-004", "15x1.5": "RMCS-019", "17x1": "RMCS-008", "17x1.5": "RM00599",
						"20x1": "RMCS-002", "20x1.5": "RMCS-006", "10x1.2": "RMCS-010", "10x1": "RMCS-018"},
	"strip_dpc_upto_nos": 1,
	"other_rule_items": ["RMCS-002", "RMCS-004", "RMCS-006", "RMCS-008", "RMCS-019", "RM00599", "RMCT-001",
						 "RMCT-002", "RMCT-007", "RMBR-017", "RM00068", "RM00509"],
	"drop_items": ["RMIM-059", "RMIM-060", "RMIM-037", "RM0099", "RMIM-007", "RMIM-001", "RMIM-008",
				   # user, 30 Nov 2026: MS PLATE 40X20X3 off the ASSY BOM
				   "RMPP-108"],
	# RM00552 is MS PLATE (44X20X3) itself (production's name; test's says HR PLATE (20X44X3)) - it is the
	# PRIMARY plate now, no longer swapped for RMPP-108 (production review, 1 Dec 2026)
	"replace_items": {},
	"assy_items": ["RMIM-045", "RMCH-016", "RMPP-108"], "assy_name_words": ["bracket"],
	"coil_prefixes": ["RMCW-"], "coil_name_words": ["core "],
	"sec_terminal_table": {"1x1": 2, "1x2": 4, "1x3": 6, "1x4": 8, "2x2": 6, "2x3": 9, "2x4": 16, "3x3": 12},
	"solder_g_per_terminal": 1.0, "solder_g_per_stock_unit": 1000.0,
	# units (Newtek, 27 Nov 2026): kraft in Kg - 0.02 kg per core (the figure on the current BOMs) unless
	# kraft_gsm is set (then core surface x 25 mm strip x gsm); epoxy parts named here are booked in
	# their stock unit (K-13: Nos, 1 Nos = 1 kg), the rest of the mix in Kg
	"kraft_kg_per_core": 0.02, "kraft_gsm": 0,
	"epoxy_book_nos": {"RMCH-026": 1.0},
	"washer_per_screw": 2,
	"resin_upto_kv": 11.0, "resin_mix_factor": 1.18, "hardener_factor": 0.18,
	"item_resin": "RMCH-005", "item_hardener": "RMCH-011",
	# Above 11 kV (user, 22 Nov 2026 - "calculation resin.xlsx", sheet EPOXY, rows 8-13, "only 22kv & 33kv
	# ct pt"): the design resin weight (the sheet's O14) is split by the cold-mix batch: C-17 1, K-12 1,
	# K-14 0.2, K-13 0.01, silica flour 3.6, colour paste 0.024 (of 5.834 kg).
	"epoxy_above_kv": 11.0,
	"epoxy_mix": [["RMCH-014", 1.0], ["RMCH-013", 1.0], ["RMCH-015", 0.2], ["RMCH-026", 0.01],
				  ["RMCH-041", 3.6], ["RMCH-025", 0.024]],
	"pu_foam_cts_upto_11": {"1": 20, "2": 10, "3": 5, "4": 3},
	"pu_foam_cts_above_11": {"1": 5, "2": 3, "3": 2, "4": 1},
	"cello_coils_per_roll": {"1": 30, "2": 20, "3": 15, "4": 10},
	"cello_reference_coil": {"round": 1, "id": 70.0, "od": 121.0, "ht": 85.0},
	"cello_scale_min": 0.75, "cello_scale_max": 1.5,
	"core_wrap": [{"key": "cotton", "width_mm": 18.0, "layers": 1, "coverage": 1.0},
				  {"key": "polyester", "width_mm": 20.0, "layers": 1, "coverage": 1.0},
				  # kraft: per core, booked on the ASSY BOM (user, 22 Nov 2026 - blue row of the ASSEMBLY column)
				  {"key": "kraft", "width_mm": 25.0, "layers": 1, "coverage": 1.0, "bom": "assy"}],
	"polyester_kg_per_m": 0.001412, "polyester_after_winding_layers": 1,
	"strip_wrap_layers": 1, "strip_wrap_overlap": 0.0,
	"primary_terminal_qty": 2, "term_copper_from_a": 300.0,
	# PRIMARY BOM (user, 30 Nov 2026): MS plate 44x20x3 and the M8 bolt by the number of strips
	"item_plate_primary": "RM00552", "plate_primary_qty": 2,
	"bolt_by_strips": [[2, "RMMB-035"], [4, "RMMB-031"], [999, "RMMB-032"]], "primary_bolt_qty": 2,
	# WIRE PRIMARY (user, 2 Dec 2026): below 50 A the primary is copper wire, not strip. The wire: current density =
	# the highest primary current / the wire's area; single ratio 2.5 - 4 A/mm2, dual ratio 4 - 5 A/mm2; wires 8 to
	# 14 SWG only - the thinnest wire within the upper limit, else 8 SWG (25-75/5-5A: 75 / 13 = 5.76 -> 8 SWG;
	# 30/5-5A: 30 / 8.3 = 3.61 -> 10 SWG). SWG table: [diameter mm, area mm2, g per metre].
	"wire_primary_below_a": 50.0,
	"wire_primary_density_single": [2.5, 4.0], "wire_primary_density_dual": [4.0, 5.0],
	"wire_primary_swg": {"8": [4.06, 13.0, 116.01], "9": [3.66, 10.5, 94.279], "10": [3.25, 8.3, 74.34],
						 "11": [2.95, 6.82, 61.249], "12": [2.64, 5.48, 49.053], "13": [2.34, 4.29, 38.538],
						 "14": [2.03, 3.24, 29.003]},
	"term_special_models": {"NE11KVCTSS148H": 600.0}, "term_hc_from_a": 1000.0, "term_copper_above_kv": 11.0,
	"sleeve_base": {"red": 0.25, "black": 0.25, "white": 0.25}, "sleeve_core_spacer_mm": 5.0,
	"sleeve_route_leads": {"red": 1, "black": 2, "white": 1}, "sleeve_allowance_m": 0.0,
	# MARKED-UP BOM OF FG07538 (user, 5 Dec 2026): the FG sleeves go on the COIL BOMs, not ASSY - the protection coil
	# (the last) takes Red and White, the metering coil (coil 1) takes Black; a one-coil CT takes all three. Cello tape
	# 24 mm goes on EVERY coil at the ASSY's own quantity and stays on ASSY too. The PRIMARY gets solder wire
	# (0.020 kg). Per-model FG quantity fixes: NE22KVCTA195H washer M10 x 2 mm 6 -> 4.
	# 2nd markup (user, 5 Dec 2026): Black stays on ASSY ("add in assembly"); Red + White on EVERY coil, each coil at the
	# sleeve logic's own quantity ("as per logic already given"). Targets: "assy", "each", "first", "last".
	"sleeve_on_coil": 1, "sleeve_coil": {"red": "each", "white": "each", "black": "assy"},
	"cello_on_coils": 1, "primary_solder_kg": 0.02,
	"fg_qty_set": {"NE22KVCTA195H": {"RMMB-090": 4}},
	# an existing core's BOM gets the core cap (rectangular) + insulation by the LT rules (user, 5 Dec 2026)
	"core_bom_cap_insulation": 1, "core_insulation_layers": 1,
	"copper_density_kg_mm3": 0.00000889,
	"coil_item_group": "SFG", "coil_hsn": "85043300", "sfg_tax": "Non-GST - NE",
	# ONE COIL PER CORE (user, 2 Dec 2026): "as per the core, coil job card also two required, because the metering coil
	# wire and the protection wire are changed" - a CT of 2+ cores gets one coil SFG per core, CO<FG>-1, CO<FG>-2 ...
	# ("COIL 1 (METERING) <FG name>"), each with its own BOM (its core, its secondary wire, its wrapping) and its own
	# coil work order; the ASSY BOM takes every coil. A one-core CT keeps its single coil CO<FG>. 0 = one coil for all.
	"coil_per_core": 1,
	# TWO-GAUGE SECONDARY (user, 2 Dec 2026, as dn_build since 26 Oct): a core wound "22 x 2 + 23 x 1" has one combined
	# copper weight; each gauge's row = that weight x (its wires x its g/m) / the sum - the CU Weight Calculator's ratio.
	# g/m from Design Note Settings > Wire Chart, else this table (the user's SWG table, gram per metre).
	"swg_gram_per_m": {"14": 29.003, "15": 23.57, "16": 18.699, "17": 14.192, "18": 10.475, "19": 7.3224, "20": 5.8796,
					   "21": 4.652, "22": 3.5579, "23": 2.6189, "24": 2.1993, "25": 1.8163, "26": 1.4699, "27": 1.2238,
					   "28": 0.995, "29": 0.8377, "30": 0.6984, "31": 0.6125, "32": 0.5284, "33": 0.4541, "34": 0.3854},
}
rules_txt = frappe.get_cached_doc("Design Note Settings").get("mv_bom_rules")
if rules_txt:
	rules_over = json.loads(rules_txt)
	for rules_k in rules_over:
		R[rules_k] = rules_over[rules_k]

NOTES = []
LOG = []
# What the build will do, level by level: reuse an existing BOM or make a new one, and which old
# BOMs go inactive. Filled in both plan and build, and returned, so the plan is the build's own
# decision rather than a guess at it (user review, 26 Nov 2026).
DECIDED = []
RETIRE = []
# BOMs this run makes inactive. Retiring the old FG BOM frees the ASSY BOM it named, and the build
# then retires that too - the FG BOM is already inactive when the ASSY level is looked at. A plan
# writes nothing, so without this it still saw the FG BOM as active and reported the ASSY / COIL
# BOMs as "kept active" when the build retires them (review of 27 Nov 2026). Filled the same way in
# plan and build; a dict because the sandbox has no set().
RETIRING = {}
# OUTDOOR ASSEMBLY (rev6.3, 2 Dec 2026 - the administrator's answers): Subcontracting BOMs this run moves to the new ASSY
# BOM - name -> the old BOM. A moved one no longer keeps the old ASSY BOM active (it names the new one).
SB_MOVED = {}
# Items the rules book that are not there (or disabled). Any entry refuses the build before the
# first write (user review, 23 Nov 2026): a BOM short of a row would go out, and the old BOM would
# be retired anyway. The plan still shows them, so the user can see what to create.
MISSING = []


# ------------------------------------------------------------------ parsing / geometry

def num(s):
	out = ""
	for ch in ("%s" % (s or "",)).strip():
		if ch.isdigit() or ch == ".":
			out = out + ch
		elif out:
			break
	return flt(out)


def dims(text):
	out = []
	for p in ("%s" % (text or "",)).lower().replace("*", "x").split("x"):
		if num(p):
			out.append(num(p))
	return out


def ratio_text(name):
	for tok in ("%s" % (name or "",)).replace(",", " ").split():
		if "/" in tok and tok[0].isdigit():
			return tok
	return ""


def ratio_count(ratio):
	if "/" not in ratio:
		return 1
	n = 0
	for p in ratio.split("/")[0].split("-"):
		if p.strip():
			n = n + 1
	return max(1, n)


def primary_current(ratio):
	if "/" not in ratio:
		return 0.0
	best = 0.0
	for p in ratio.split("/")[0].split("-"):
		if num(p) > best:
			best = num(p)
	return best


def lowest_primary_current(ratio):
	if "/" not in ratio:
		return 0.0
	low = 0.0
	for p in ratio.split("/")[0].split("-"):
		v = num(p)
		if v and (not low or v < low):
			low = v
	return low


def wire_primary(amps, ratios):
	"""The primary copper wire for a primary below 50 A (user, 2 Dec 2026): [swg, density, why]."""
	band = R["wire_primary_density_dual"] if ratios > 1 else R["wire_primary_density_single"]
	table = R["wire_primary_swg"]
	gauges = sorted([int(k) for k in table])
	pick = None
	for g in gauges:
		d = amps / flt(table[str(g)][1])
		if d <= flt(band[1]):
			pick = g    # thinner wires come later in the list: the last that is within the limit wins
	note = ""
	if pick is None:
		pick = gauges[0]
		# above the band even at the thickest wire: 8 SWG is the largest used (user's own 25-75/5-5A example, 5.76)
		note = " (above the %s limit of %s even at %s SWG - the thickest wire used)" % (
			"dual ratio" if ratios > 1 else "single ratio", band[1], pick)
	dens = round(amps / flt(table[str(pick)][1]), 2)
	if dens < flt(band[0]) and not note:
		note = " (below %s A/mm2 even at %s SWG, the thinnest wire used)" % (band[0], pick)
	return [pick, dens, "%s A / %s mm2 = %s A/mm2, %s ratio band %s-%s -> %s SWG%s" % (
		amps, table[str(pick)][1], dens, "dual" if ratios > 1 else "single", band[0], band[1], pick, note)]


def model_kv(model, rated):
	# system kV from the model (NE11KV... -> 11); the design's rated kV only when the model has none
	m = ("%s" % (model or "",)).upper()
	i = m.find("KV")
	if i > 0:
		j = i
		while j > 0 and (m[j - 1].isdigit() or m[j - 1] == "."):
			j = j - 1
		if num(m[j:i]):
			return num(m[j:i])
	return flt(rated)


def ring_surface(g):
	"""g = [round, A, B, C, D, H]; the LV Core BOM surface formula."""
	if g[0]:
		return 2 * PI / 4 * (g[3] * g[3] - g[1] * g[1]) + PI * (g[3] + g[1]) * g[5]
	return 2 * (g[3] * g[4] - g[1] * g[2]) + 2 * (g[1] + g[2] + g[3] + g[4]) * g[5]


def core_geometry(c):
	i = dims(c.get("core_id"))
	o = dims(c.get("core_od"))
	h = flt(c.get("core_height_mm"))
	if not i or not o or not h:
		return None
	rnd = ("%s" % (c.get("core_shape") or "",)).lower().startswith("round") or (len(i) == 1 and len(o) == 1)
	b = i[0]
	if len(i) > 1:
		b = i[1]
	d = o[0]
	if len(o) > 1:
		d = o[1]
	return [rnd, i[0], b, o[0], d, h]


def coil_geometry(c):
	v = dims(c.get("coil_size"))
	g = core_geometry(c)
	if len(v) == 5:
		return [g[0] if g else False, v[0], v[1], v[2], v[3], v[4]]
	if len(v) == 3:
		return [True, v[0], v[0], v[1], v[1], v[2]]
	return g


# ------------------------------------------------------------------ the rules (mv_bom.py)

def item_bad(code):
	""""" when the Item is there and usable, else why it is not."""
	d = frappe.db.get_value("Item", code, ["name", "disabled"], as_dict=True)
	if not d:
		return "no such Item"
	if d.disabled:
		return "the Item is disabled"
	return ""


def uom_bad(code, uom):
	""""" when that unit can be booked on that Item, else why it cannot."""
	if not uom:
		return ""
	stock = frappe.db.get_value("Item", code, "stock_uom")
	if uom == stock:
		return ""
	if frappe.db.get_value("UOM Conversion Detail",
			{"parent": code, "parenttype": "Item", "uom": uom}, "conversion_factor"):
		return ""
	return "is kept in %s and has no %s conversion" % (stock, uom)


def add(rows, item, qty, uom, why, name=None):
	"""One row per Item on a level.

	The SAME Item twice now ADDS UP (user review, 25 Nov 2026). It used to overwrite: the second
	call replaced the first row's quantity and the first was lost.

	Nothing is checked here any more. Every row of every level goes through validate_rows() below,
	so a row whose Item is missing, disabled or cannot take its unit still appears in the plan
	(marked) instead of being dropped silently - which is what hid core rows, the secondary wire
	and the rows kept from the Item's own coil BOM from the old check."""
	if not item:
		MISSING.append("%s - no Item code for it in the rules (%s %s)" % (name or why, qty, uom))
		NOTES.append("MISSING ITEM: %s (%s %s) - create the Item, then build again" % (name, qty, uom))
		return
	for r in rows:
		if r["item"] == item:
			if ("%s" % (r.get("uom") or "",)) != ("%s" % (uom or "",)):
				# one BOM row cannot hold two units; adding them up would be nonsense
				MISSING.append("%s is booked twice on one level in different units (%s %s and %s %s) - the rules disagree, so nothing is guessed" % (
					item, r.get("qty"), r.get("uom"), qty, uom))
				return
			r["qty"] = flt(r["qty"]) + flt(qty)
			r["why"] = (r.get("why") or "") + "; + " + why
			return
	rows.append({"item": item, "qty": qty, "uom": uom, "why": why, "bom_no": None})


def validate_rows(label, rows):
	"""EVERY row of EVERY level: the Item must exist, be enabled, and be able to take the row's
	unit. Added for the review of 26 Nov 2026 - the old check sat inside add(), so it never saw
	the core rows, the secondary copper wire, the rows kept from the Item's own coil BOM, or the
	coil / assembly Items themselves, and bom_for then booked an unconvertible unit 1:1 in
	silence."""
	for r in rows:
		code = r.get("item")
		if not code:
			continue
		if ("%s" % (code,)).startswith("(new)"):
			continue  # an Item this build will create itself
		bad = item_bad(code)
		if bad:
			MISSING.append("%s row %s (%s) - %s" % (label, code, (r.get("why") or "")[:44], bad))
			NOTES.append("MISSING ITEM: %s on the %s BOM - %s" % (code, label, bad))
			continue
		ub = uom_bad(code, r.get("uom"))
		if ub:
			MISSING.append("%s row %s %s - %s %s cannot be booked" % (label, code, ub, r.get("qty"), r.get("uom")))
			NOTES.append("MISSING UNIT: %s on the %s BOM %s - add the conversion on the Item (or correct its stock unit)" % (code, label, ub))


def sec_terminal_qty(ratios, n):
	t = R["sec_terminal_table"].get("%sx%s" % (ratios, n))
	if t is not None:
		return t
	q = n * (ratios + 1)
	NOTES.append("CHECK: %s ratio(s) x %s core(s) is not in the secondary terminal table - booked %s (cores x (ratios + 1))" % (ratios, n, q))
	return q


def table_value(table, n, what):
	v = table.get("%s" % (n,))
	if v is None:
		top = 0
		for k in table:
			if int(k) > top:
				top = int(k)
		v = table["%s" % (top,)]
		NOTES.append("CHECK: %s has no figure for %s cores - the %s-core figure used" % (what, n, top))
	return v


def primary_terminal(model, kv, amps):
	base = ("%s" % (model or "",)).upper()
	limit = flt(R["term_copper_from_a"])
	for m in R["term_special_models"]:
		if base.startswith(m):
			limit = flt(R["term_special_models"][m])
	over_kv = kv > flt(R["term_copper_above_kv"])
	copper = amps >= limit or over_kv
	why = []
	if over_kv:
		why.append("%s kV > %s kV" % (kv, R["term_copper_above_kv"]))
	if amps >= limit:
		why.append("%s A >= %s A" % (amps, limit))
	if not copper:
		why.append("%s A < %s A" % (amps, limit))
	if amps >= flt(R["term_hc_from_a"]):
		why.append("%s A >= %s A -> 65x40x25" % (amps, R["term_hc_from_a"]))
		return [R["item_term_copper_hc"] if copper else R["item_term_brass_hc"], ", ".join(why)]
	return [R["item_term_copper"] if copper else R["item_term_brass"], ", ".join(why)]


def sleeves(cores, ratios):
	dist = 0.0
	route = 0.0
	k = 1
	while k < len(cores):
		dist = dist + flt(cores[k - 1].get("core_height_mm")) + flt(R["sleeve_core_spacer_mm"])
		route = route + dist
		k = k + 1
	out = {}
	for col in ["red", "black", "white"]:
		out[col] = flt(R["sleeve_base"][col]) + route / 1000.0 * flt(R["sleeve_route_leads"][col]) + flt(R["sleeve_allowance_m"])
	if ratios < 2:
		out.pop("white")
	else:
		out["white"] = out["red"]
	if ratios >= 3:
		out["black"] = out["black"] * 2
	for col in list(out.keys()):
		out[col] = round(out[col], 3)
	return out


def level_of(code, name):
	nm = ("%s" % (name or "",)).lower()
	for p in R["coil_prefixes"]:
		if code.startswith(p):
			return "coil"
	for w in R["coil_name_words"]:
		if nm.startswith(w) or (" " + w) in nm:
			return "coil"
	if code in R["assy_items"]:
		return "assy"
	for w in R["assy_name_words"]:
		if w in nm:
			return "assy"
	return None


def plan_rows(design, old_assy, old_fg):
	cores = design["cores"]
	n = len(cores)
	ratio = design["ratio"]
	ratios = ratio_count(ratio)
	kv = model_kv(design["model"], design["rated_voltage_kv"])
	amps = primary_current(ratio)
	facts = {"cores": n, "ratios": ratios, "kv": kv, "primary_a": amps, "ratio": ratio, "model": design["model"]}
	rule_items = {}
	for k in R:
		# every calculated item - not the brass screw, which is kept from the old BOM (the washer follows it)
		if k.startswith("item_") and R[k] and k != "item_brass_screw":
			rule_items[R[k]] = 1
	for k in R["strip_items"]:
		if R["strip_items"][k]:
			rule_items[R["strip_items"][k]] = 1
	for k in R["strip_items_dpc"]:
		if R["strip_items_dpc"][k]:
			rule_items[R["strip_items_dpc"][k]] = 1
	for c in R["other_rule_items"]:
		rule_items[c] = 1
	for b in R["bolt_by_strips"]:
		if b[1]:
			rule_items[b[1]] = 1
	# resin + hardener (user, 22 Nov 2026): up to 11 kV from the design resin weight; above, the old BOM's
	resin_rule = kv <= flt(R["resin_upto_kv"]) and flt(design.get("resin_weight_kg")) > 0
	if not resin_rule:
		rule_items.pop(R["item_resin"], None)
		rule_items.pop(R["item_hardener"], None)
	epoxy_rule = kv > flt(R["epoxy_above_kv"]) and flt(design.get("resin_weight_kg")) > 0
	if epoxy_rule:
		for e in R["epoxy_mix"]:
			rule_items[e[0]] = 1

	assy = []
	fg = []
	moved = []
	for pair in [["assy", old_assy], ["fg", old_fg]]:
		for r in pair[1]:
			code = R["replace_items"].get(r["item_code"], r["item_code"])
			if code in R["drop_items"] or rule_items.get(code) or r.get("bom_no"):
				continue
			lv = level_of(code, r.get("item_name")) or pair[0]
			if lv == "coil":
				moved.append(code)
				continue
			add(assy if lv == "assy" else fg, code, flt(r["qty"]), r["uom"],
				"kept from %s" % (r.get("parent"),) + (" (moved from FG)" if lv != pair[0] else ""))
	if moved:
		NOTES.append("%s were on the old one-level FG BOM - copper wire / cores belong to the COIL BOM (taken from the design there)" % (", ".join(moved),))

	core_rows = []
	to_assy = {}
	for c in cores:
		g = core_geometry(c)
		rows = []
		if not g:
			NOTES.append("CHECK: %s has no ID / OD / HT - no core wrapping booked" % (c.get("core_no"),))
		else:
			surf = ring_surface(g)
			for w in R["core_wrap"]:
				cov = flt(w.get("coverage")) or 1.0
				m = surf / flt(w["width_mm"]) / 1000.0 * flt(w["layers"]) * cov
				why = "%s mm2 / %s mm x %s layer = %s m" % (int(round(surf)), w["width_mm"], w["layers"], round(m, 3))
				if w.get("bom") == "assy":
					it_ = R["item_" + w["key"]]
					if it_ not in to_assy:
						to_assy[it_] = [0.0, []]
					to_assy[it_] = [to_assy[it_][0] + m, to_assy[it_][1] + ["%s %s m" % (c.get("core_no"), round(m, 3))]]
				elif w["key"] == "polyester":
					add(rows, R["item_polyester"], round(m * flt(R["polyester_kg_per_m"]), 4), "Kg", why + " x %s kg/m" % (R["polyester_kg_per_m"],))
				else:
					add(rows, R["item_" + w["key"]], round(m, 3), "Meter", why)
		core_rows.append(rows)
	for it_ in to_assy:
		# kraft in Kg (Newtek, 27 Nov 2026)
		kw = 25.0
		for w in R["core_wrap"]:
			if w["key"] == "kraft":
				kw = flt(w["width_mm"])
		if flt(R.get("kraft_gsm")) > 0:
			kkg = round(to_assy[it_][0] * kw / 1000.0 * flt(R["kraft_gsm"]) / 1000.0, 4)
			add(assy, it_, kkg, "Kg", "one layer over each core: " + " + ".join(to_assy[it_][1]) + " x %s mm x %s gsm" % (kw, R["kraft_gsm"]))
		else:
			kkg = round(len(cores) * flt(R["kraft_kg_per_core"]), 4)
			add(assy, it_, kkg, "Kg", "%s core(s) x %s kg per core" % (len(cores), R["kraft_kg_per_core"]))

	t = sec_terminal_qty(ratios, n)
	add(assy, R["item_sec_terminal"], t, "Nos", "%s ratio(s) x %s core(s) table" % (ratios, n))
	grams = t * flt(R["solder_g_per_terminal"])
	# solder in Kg (Newtek, 27 Nov 2026)
	add(assy, R["item_solder"], round(grams / 1000.0, 4), "Kg", "%s g (= secondary terminals x %s g) in kg" % (grams, R["solder_g_per_terminal"]))

	# PRIMARY SFG (user, 27 Nov 2026): the primary terminal(s) and the copper strip, its own BOM under the ASSY;
	# 30 Nov 2026: + M8 bolt by strips, the strip's cotton + polyester, MS plate 44x20x3 - none of them on ASSY
	primary = []
	term = primary_terminal(design["model"], kv, amps)
	add(primary, term[0], R["primary_terminal_qty"], "Nos", term[1])
	dm = ("%s" % (design.get("terminal_material") or "",)).lower()
	if (dm.startswith("cop") and term[0] in [R["item_term_brass"], R["item_term_brass_hc"]]) or (
			dm.startswith("bra") and term[0] in [R["item_term_copper"], R["item_term_copper_hc"]]):
		NOTES.append("CHECK: the design says a %s primary terminal, the rule picked %s (%s)" % (design.get("terminal_material"), term[0], term[1]))

	w = flt(design["strip_width_mm"])
	th = flt(design["strip_thickness_mm"])
	ns = flt(design["strip_nos"])
	low_a = lowest_primary_current(ratio)
	if not w and low_a and low_a < flt(R["wire_primary_below_a"]):
		# WIRE PRIMARY (user, 2 Dec 2026): copper wire by the density rule, not strip. The workbook writes the gauge
		# in the PRIMARY STRIP row ("8SWG"), which reads as no strip width.
		wp = wire_primary(amps, ratios)
		swg = wp[0]
		dia = flt(R["wire_primary_swg"][str(swg)][0])
		gpm = flt(R["wire_primary_swg"][str(swg)][2])
		length = flt(design["strip_length_mm"])
		kg = flt(design["primary_copper_kg"])
		src = "design copper weight"
		if not kg and length:
			kg = round(length / 1000.0 * gpm / 1000.0, 3)
			src = "%s mm x %s g/m" % (int(length), gpm)
		facts["primary_wire_swg"] = swg
		if wp[2].find("above the") != -1:
			# rev6.1 review: shown in the plan's notes, not only in the row - a NOTE (the user's own 25-75/5-5A example is
			# above the band at 8 SWG, the thickest wire used), not a CHECK that blocks anything
			NOTES.append("NOTE: primary wire - " + wp[2])
		if kg:
			add(primary, find_wire(swg), kg, "Kg", "wire primary, %s; %s" % (wp[2], src), "Copper Wire S.E. %s SWG" % (swg,))
		else:
			NOTES.append("CHECK: no primary length / copper weight on the design - the %s SWG primary wire not booked" % (swg,))
		# one conductor: the bolt of the 1-2 strip band
		bolt = R["bolt_by_strips"][0][1]
		add(primary, bolt, flt(R["primary_bolt_qty"]), "Nos", "wire primary (1 conductor) -> this bolt size, %s per primary" % (R["primary_bolt_qty"],), "Bolt MS Hex M8 for a wire primary")
		if length:
			# cotton tape + polyester film over the wire: the strip formula with the wire's diameter as width and thickness
			tw = flt(R["core_wrap"][0]["width_mm"])
			m = length * 2 * (dia + dia) / (tw * (1 - flt(R["strip_wrap_overlap"]))) / 1000.0 * flt(R["strip_wrap_layers"])
			add(primary, R["item_cotton"], round(m, 3), "Meter", "primary wire %s SWG (%s mm), %s mm, %s mm tape, 1 layer" % (swg, dia, int(length), tw))
			pw = flt(R["core_wrap"][1]["width_mm"])
			mp = length * 2 * (dia + dia) / (pw * (1 - flt(R["strip_wrap_overlap"]))) / 1000.0 * flt(R["strip_wrap_layers"])
			add(primary, R["item_polyester"], round(mp * flt(R["polyester_kg_per_m"]), 4), "Kg",
				"primary wire %s SWG, %s mm film = %s m x %s kg/m" % (swg, pw, round(mp, 3), R["polyester_kg_per_m"]))
	elif w and th and ns:
		key = "%gx%g" % (w, th)
		length = flt(design["strip_length_mm"])
		kg = flt(design["primary_copper_kg"])
		src = "design copper weight"
		if not kg and length:
			kg = round(length * w * th * ns * flt(R["copper_density_kg_mm3"]), 3)
			src = "%s mm x %s x %s strips x 8.89" % (int(length), key, ns)
		if kg:
			# one strip -> DPC, 2 or more -> BCS (user, 22 Nov 2026)
			if int(ns) <= int(R["strip_dpc_upto_nos"]):
				add(primary, R["strip_items_dpc"].get(key), kg, "Kg", src + " - 1 strip: DPC", "Copper Strip %s (DPC)" % (key,))
			else:
				add(primary, R["strip_items"].get(key), kg, "Kg", src + " - %d strips: BCS" % (int(ns),), "Copper Strip %s (BCS)" % (key,))
		else:
			NOTES.append("CHECK: no primary strip length / copper weight on the design - copper strip not booked")
		# ONE bolt size, by the number of strips (not their weight) - user, 30 Nov 2026
		bolt = None
		for b in R["bolt_by_strips"]:
			if not bolt and int(ns) <= flt(b[0]):
				bolt = b[1]
		add(primary, bolt, flt(R["primary_bolt_qty"]), "Nos", "%d strip(s) -> this bolt size, %s per primary" % (int(ns), R["primary_bolt_qty"]), "Bolt MS Hex M8 for %d strips" % (int(ns),))
		if length:
			# the strip's cotton tape: same formula as before, booked on PRIMARY instead of ASSY (user, 30 Nov 2026)
			tw = flt(R["core_wrap"][0]["width_mm"])
			m = length * 2 * (w + th * ns) / (tw * (1 - flt(R["strip_wrap_overlap"]))) / 1000.0 * flt(R["strip_wrap_layers"])
			add(primary, R["item_cotton"], round(m, 3), "Meter", "primary strip %s mm, bundle %gx%g, %s mm tape, 1 layer" % (int(length), w, th * ns, tw))
			# polyester film over the strip: the same strip formula with the 20 mm film, x kg/m (user, 30 Nov 2026)
			pw = flt(R["core_wrap"][1]["width_mm"])
			mp = length * 2 * (w + th * ns) / (pw * (1 - flt(R["strip_wrap_overlap"]))) / 1000.0 * flt(R["strip_wrap_layers"])
			add(primary, R["item_polyester"], round(mp * flt(R["polyester_kg_per_m"]), 4), "Kg",
				"primary strip %s mm, bundle %gx%g, %s mm film = %s m x %s kg/m" % (int(length), w, th * ns, pw, round(mp, 3), R["polyester_kg_per_m"]))
		else:
			NOTES.append("CHECK: no primary strip length on the design - its cotton / polyester not booked")
	else:
		NOTES.append("CHECK: no primary strip size on the design - copper strip, bolt and its cotton / polyester not booked")
	add(primary, R["item_plate_primary"], flt(R["plate_primary_qty"]), "Nos", "MS plate 44x20x3, primary only (user, 30 Nov 2026)", "MS PLATE (44X20X3)")
	if flt(R.get("primary_solder_kg")):
		add(primary, R["item_solder"], flt(R["primary_solder_kg"]), "Kg", "solder wire on the primary, %s kg (user, 5 Dec 2026)" % (R["primary_solder_kg"],), "Solder Wire")

	if flt(R["polyester_after_winding_layers"]):
		surf = 0.0
		for c in cores:
			g = coil_geometry(c)
			if g:
				surf = surf + ring_surface(g)
		m = surf / 20.0 / 1000.0 * flt(R["polyester_after_winding_layers"])
		add(assy, R["item_polyester"], round(m * flt(R["polyester_kg_per_m"]), 4), "Kg", "after winding: coil surface %s mm2 / 20 mm = %s m" % (int(surf), round(m, 3)))

	per_roll = table_value(R["cello_coils_per_roll"], n, "Cello tape")
	ref = R["cello_reference_coil"]
	scale = 1.0
	if ref:
		ref_s = ring_surface([ref["round"], ref["id"], ref["id"], ref["od"], ref["od"], ref["ht"]])
		tot = 0.0
		cnt = 0
		for c in cores:
			g = coil_geometry(c)
			if g:
				tot = tot + ring_surface(g)
				cnt = cnt + 1
		if cnt and ref_s:
			scale = min(max((tot / cnt) / ref_s, flt(R["cello_scale_min"])), flt(R["cello_scale_max"]))
	cello_qty = round(scale / flt(per_roll), 4)
	add(assy, R["item_cello_24"], cello_qty, "Nos", "1 / %s coils per roll x size %s" % (per_roll, round(scale, 3)))
	coil_extra = []
	if int(flt(R.get("cello_on_coils"))):
		# user, 5 Dec 2026: "add cello tape 24, qty same as assy" on each coil
		coil_extra.append({"coil": "each", "item": R["item_cello_24"], "qty": cello_qty, "uom": "Nos",
						   "why": "cello tape 24 mm, same quantity as the ASSY (user, 5 Dec 2026)", "name": "Cello Tape 24mm"})

	sl = sleeves(cores, ratios)
	for col in ["red", "black", "white"]:
		if col in sl:
			why = "%s sleeve, %s core(s), %s ratio(s)" % (col, n, ratios)
			target = (R.get("sleeve_coil") or {}).get(col) or "first"
			if int(flt(R.get("sleeve_on_coil"))) and target != "assy":
				# user, 5 Dec 2026: the sleeves are crossed off the ASSY - "add in coils"
				coil_extra.append({"coil": target, "item": R["item_sleeve_" + col],
								   "qty": sl[col], "uom": "Meter", "why": why, "name": "FG Sleeve 3mm (%s)" % (col.title(),)})
			else:
				add(assy, R["item_sleeve_" + col], sl[col], "Meter", why, "FG Sleeve 3mm (%s)" % (col.title(),))

	foam = R["pu_foam_cts_upto_11"]
	if kv > 11:
		foam = R["pu_foam_cts_above_11"]
	add(assy, R["item_pu_foam"], round(1.0 / flt(table_value(foam, n, "PU foam")), 4), "SHEET",
		"%s kV %s 11 kV, %s core(s)" % (kv, "<=" if kv <= 11 else ">", n))

	if resin_rule:
		wr = flt(design["resin_weight_kg"])
		resin = round(wr / flt(R["resin_mix_factor"]), 3)
		add(fg, R["item_resin"], resin, "Kg", "design resin %s kg / %s" % (wr, R["resin_mix_factor"]))
		add(fg, R["item_hardener"], round(resin * flt(R["hardener_factor"]), 3), "Kg", "resin %s kg x %s" % (resin, R["hardener_factor"]))
	elif kv <= flt(R["resin_upto_kv"]):
		NOTES.append("CHECK: no resin weight on the design - resin / hardener kept from the old BOM")
	if epoxy_rule:
		wr = flt(design["resin_weight_kg"])
		batch = 0.0
		for e in R["epoxy_mix"]:
			batch = batch + flt(e[1])
		for e in R["epoxy_mix"]:
			# the cold mix is a weight recipe, so every part is booked in Kg (user review, 23 Nov
			# 2026). It used to take the Item's own stock unit, which put a kg figure on the BOM as
			# Nos for K-13 and the colour paste. An Item kept in another unit now needs a Kg
			# conversion, or the build refuses and says so.
			ekg = round(wr * flt(e[1]) / batch, 3)
			kpn = flt((R.get("epoxy_book_nos") or {}).get(e[0]))
			if kpn > 0:
				# K-13 (Newtek, 27 Nov 2026): worked out in kg, booked in Nos - 1 Nos = kpn kg
				add(fg, e[0], round(ekg / kpn, 3), "Nos", "design resin %s kg x %s / %s = %s kg, %s kg per Nos (epoxy cold mix)" % (wr, e[1], round(batch, 3), ekg, kpn))
			else:
				add(fg, e[0], ekg, "Kg", "design resin %s kg x %s / %s (epoxy cold mix)" % (wr, e[1], round(batch, 3)))
	elif kv > flt(R["epoxy_above_kv"]):
		NOTES.append("CHECK: no resin weight on the design - the epoxy mix is kept from the old BOM")

	screw = None
	for r in fg + assy:
		if r["item"] == R["item_brass_screw"]:
			screw = r
	if screw:
		add(fg, R["item_brass_washer"], screw["qty"] * flt(R["washer_per_screw"]), "Nos", "2 x %s brass screws" % (screw["qty"],))
	else:
		NOTES.append("CHECK: no Brass Screw M5x8 in the old BOM - washer not booked")
	fix = (R.get("fg_qty_set") or {}).get(("%s" % (design["model"] or "",)).upper().strip()) or {}
	for lst in [fg, assy]:
		for r in lst:
			if r["item"] in fix and flt(r["qty"]) != flt(fix[r["item"]]):
				r["why"] = (r.get("why") or "") + "; qty %s -> %s for model %s (user, 5 Dec 2026)" % (r["qty"], fix[r["item"]], design["model"])
				r["qty"] = flt(fix[r["item"]])
	return {"core": core_rows, "assy": assy, "primary": primary, "fg": fg, "facts": facts, "coil_extra": coil_extra}


# ------------------------------------------------------------------ ERP side

def bom_rows(name):
	return frappe.get_all("BOM Item", filters={"parent": name, "parenttype": "BOM"},
						  fields=["item_code", "item_name", "qty", "uom", "bom_no", "parent"], order_by="idx")


def active_boms(item):
	return frappe.get_all("BOM", filters={"item": item, "docstatus": 1, "is_active": 1}, pluck="name", order_by="is_default desc, modified desc")


def sub_row(rows, word):
	for r in rows:
		if r.get("bom_no") and ("%s" % (r.get("item_name") or "",)).upper().startswith(word):
			return r
	return None


def says(bom, lines):
	"""Does this BOM already say exactly the planned lines? Item, qty, UNIT, sub-BOM and
	Do Not Explode all have to agree.

	The UNIT is compared since the review of 25 Nov 2026. Without it, a row of "1 Nos" and a
	planned line of "1 Kg" of the same Item looked identical, so a BOM booking copper strip or
	the epoxy mix in the wrong unit was REUSED and kept as the default instead of being replaced
	(GAP-047 - on production all five of those Items are kept in Nos)."""
	have = {}
	for r in frappe.get_all("BOM Item", filters={"parent": bom, "parenttype": "BOM"},
							fields=["item_code", "qty", "uom", "bom_no", "do_not_explode"]):
		h = have.get(r.item_code)
		if h:
			# the same Item on two rows: quantities add up, the first row's unit is the one to match
			have[r.item_code] = [flt(h[0]) + flt(r.qty), h[1], h[2], h[3]]
		else:
			have[r.item_code] = [flt(r.qty), r.uom or "", r.bom_no or "", r.do_not_explode or 0]
	if len(have) != len(lines):
		return False
	for l in lines:
		h = have.get(l["item"])
		if not h:
			return False
		if abs(h[0] - flt(l["qty"])) > 0.02 * max(flt(l["qty"]), 0.001):
			return False
		if ("%s" % (l.get("uom") or "",)) != h[1]:
			return False
		if l.get("bom_no") and l["bom_no"] != h[2]:
			return False
		if (l.get("dne") and not h[3]) or (h[3] and not l.get("dne")):
			return False
	return True


def to_stock(item, uom):
	stock = frappe.db.get_value("Item", item, "stock_uom")
	if not uom or uom == stock:
		return 1
	return frappe.db.get_value("UOM Conversion Detail", {"parent": item, "parenttype": "Item", "uom": uom}, "conversion_factor")


def find_core_item(c):
	g = core_geometry(c)
	if not g:
		return None
	mat = ("%s" % (c.get("core_material") or "",)).strip()
	if g[0]:
		pat = "%%%gx%gx%g%%(%s)%%" % (g[1], g[3], g[5], mat)
	else:
		pat = "%%(%gx%g)x(%gx%g)x%g%%(%s)%%" % (g[1], g[2], g[3], g[4], g[5], mat)
	hit = []
	for r in frappe.get_all("Item", filters={"item_name": ["like", pat], "disabled": 0}, fields=["name", "item_name", "item_group"]):
		# the core's subcontracting service Item ("...(M4)-SC", group Services, e.g. SC00109) is not the core
		if (r.item_group or "") == "Services" or ("%s" % (r.item_name or "",)).strip().upper().endswith("-SC"):
			continue
		hit.append(r.name)
	CORE_HITS[0] = len(hit)
	if len(hit) == 1:
		return hit[0]
	if hit:
		NOTES.append("CHECK: core Item for %s %s: %s found" % (c.get("core_no"), pat.replace("%", ""), len(hit)))
	return None


# ---- A NEW CORE, AS THE LT BUILD MAKES IT (user, 4 Dec 2026): "if the core is not available, make a new one as per the
# LTCT, and use the material as per LTCT - the core does not change between LT and MV". When no core Item of the
# design's size and grade exists, the build makes one the way dn_build does for an LT CT:
#   Item   "Core <ID>x<OD>x<H> (<GRADE>)", whole mm, group SFG, HSN Design Note Settings hsn_core (85049010), stock Nos;
#   BOM    the CRGO laminations - no lamination above Settings max_lamination_mm (50): the height split in as few equal
#          parts as that takes, to the 5 mm (75 -> 35 + 40), each "CRGO Lamination <part> Mm - <GRADE>" at the design's
#          core weight x part / height, in Kg - and the core insulation of Settings > Core BOM Insulation (when switched
#          on): the rows of the core's shape and class (or Metering / Protection / PS), each layer the core's whole
#          surface / the tape width (the pink tape only the inner and outer curved edges), as dn_build's insulation().
# Only a ring (round) core: a rectangular MV core is listed as missing. The core weight is the design's (Item MVCT Core
# core_weight_kg); without it the core is listed as missing. The core's BOM is its own (RM BOM) and the coil row names it.
CORE_HITS = [0]
NEW_CORES = {}
S_DN = frappe.get_cached_doc("Design Note Settings")


def s_dn(field, fallback):
	v = S_DN.get(field)
	if v is None or v == "":
		return fallback
	return v


def class_key(value):
	"""One class however it is written: 'CL 0.5' -> '0.5', '1.0' -> '1', 'CL0.2S' -> '0.2S', '5P10' as it is (dn_build)."""
	t = ("%s" % (value or "",)).upper().replace("CLASS", "").replace("CL", "")
	t = "".join(t.split()).replace("-", "").replace(":", "").replace(".0S", "S")
	body = t
	tail = ""
	if body.endswith("S") and body[:-1].replace(".", "", 1).isdigit():
		body = body[:-1]
		tail = "S"
	if body and body.replace(".", "", 1).isdigit():
		return ("%g" % (flt(body),)) + tail
	return t


def split_height(h):
	"""As few equal laminations as the maximum allows, to the 5 mm (dn_build): 70 -> 35 + 35, 75 -> 35 + 40."""
	mx = flt(s_dn("max_lamination_mm", 50)) or 50
	n = int(h / mx)
	if n * mx < h:
		n = n + 1
	n = max(n, 1)
	base = int(h / n / 5) * 5
	parts = [base for k in range(n)]
	left = h - base * n
	i = n - 1
	while i >= 0:
		add = left
		if i:
			add = min(5, left)
		parts[i] = parts[i] + add
		left = left - add
		i = i - 1
	return parts


def lamination_item(part, grade):
	want = ("CRGO Lamination %g Mm - %s" % (part, grade)).upper()
	for r in frappe.get_all("Item", filters={"item_name": ["like", "CRGO Lamination %g Mm%%" % (part,)], "disabled": 0}, fields=["name", "item_name"]):
		nm = " ".join(("%s" % (r.item_name or "",)).upper().split())
		if nm == want or nm.startswith(want + " "):
			return r.name
	return None


def ceil_up(x):
	n = int(x)
	if x > n:
		return n + 1
	return n


def core_insulation(cid, cod, h, kind, ct_class, label, rect=None):
	"""dn_build's insulation(): [{item, qty, uom, why}]. A ring core: cid / cod are the diameters. A rectangular
	core (user, 5 Dec 2026 - "add insulation and core cap in core BOM as given logic"): rect = [A, B, C, D]."""
	out = []
	if not frappe.utils.cint(s_dn("core_insulation_on", 0)):
		return out
	tokens = [class_key(ct_class)]
	k = ("%s" % (kind or "",)).upper()
	tokens.append("PS" if k == "PS" else ("PROTECTION" if k.startswith("PROT") else "METERING"))
	shape = "Round"
	if rect:
		shape = "Rectangular"
		area = 2 * (rect[2] * rect[3] - rect[0] * rect[1]) + 2 * (rect[0] + rect[1] + rect[2] + rect[3]) * h
	else:
		area = 2 * PI / 4 * (cod * cod - cid * cid) + PI * (cod + cid) * h
	for r in S_DN.get("core_insulation_rows") or []:
		if r.get("shape") and r.get("shape") != shape:
			continue
		said = []
		for t in ("%s" % (r.get("classes") or "",)).upper().split(","):
			t = t.strip()
			if t:
				said.append(t if t in ("PS", "PROTECTION", "METERING") else class_key(t))
		if not [t for t in tokens if t in said]:
			continue
		if not r.get("item") or not flt(r.get("width_mm")):
			NOTES.append("%s: Settings > Core BOM Insulation row %s has no Item or width - left out" % (label, r.idx))
			continue
		width = flt(r.get("width_mm"))
		if ("%s" % (r.get("covers") or "",)).upper().startswith("CORNER"):
			if rect:
				# the pink tape on a rectangular core: the corners only (dn_build)
				stack = (rect[2] - rect[0]) / 2.0
				per_layer = (frappe.utils.cint(s_dn("rect_core_corners", 4)) or 4) * ceil_up(stack / width) * 2 * (stack + h)
			else:
				per_layer = PI * (cid + cod)  # the pink tape: only the inner and outer curved edges
		else:
			per_layer = area / width
		# MV (user, 5 Dec 2026): "coil one layer and core one layer" - the MV core takes R core_insulation_layers
		# (1), not the LT Settings' 2 layers; the coil keeps its own one-layer wrapping (core_wrap)
		metres = per_layer / 1000 * (frappe.utils.cint(R.get("core_insulation_layers")) or frappe.utils.cint(r.get("layers")) or 2)
		uom = r.get("bom_uom") or "Meter"
		if uom == "Kg":
			if not flt(r.get("kg_per_metre")):
				NOTES.append("%s: Settings > Core BOM Insulation row %s (%s) is in Kg but has no Kg per Metre - left out" % (label, r.idx, r.get("item")))
				continue
			qty = round(metres * flt(r.get("kg_per_metre")), 4)
		else:
			qty = round(metres, 2)
		stock = frappe.db.get_value("Item", r.get("item"), "stock_uom")
		if uom != stock and not frappe.db.get_value("UOM Conversion Detail", {"parent": r.get("item"), "parenttype": "Item", "uom": uom}, "conversion_factor"):
			# as dn_build: never stops a build - booked 1 : 1 in the stock unit until a conversion is added
			NOTES.append("CHECK: %s: %s is kept in %s and has no %s conversion - its %s %s are booked 1 : 1 until one is added (Item > UOMs)" % (
				label, r.get("item"), stock, uom, qty, uom))
			uom = stock
		hit = None
		for o in out:
			if o["item"] == r.get("item"):
				hit = o
		if hit:
			hit["qty"] = round(hit["qty"] + qty, 4)
		else:
			out.append({"item": r.get("item"), "qty": qty, "uom": uom, "why": "core insulation (%s)" % (r.get("covers") or "surface",), "bom_no": None})
	return out


def core_cap_item(stack):
	"""dn_build's core_cap(): the first Core Cap Chart size above the stack; the V-shape cap above the largest."""
	best = None
	v_shape = None
	for r in S_DN.get("core_cap_chart") or []:
		if not r.get("item"):
			continue
		if "V" in ("%s" % (r.get("cap_shape") or "",)).upper():
			v_shape = v_shape or r.get("item")
			continue
		size = flt(r.get("cap_size_mm"))
		if size > stack and (best is None or size < best[0]):
			best = [size, r.get("item")]
	if best:
		return best[1]
	return v_shape or "RMCC-084"


# EXISTING CORE, ITS BOM (user, 5 Dec 2026): a core Item that already has a BOM keeps its laminations; the core cap
# (rectangular core only) and the insulation are worked out as the LT build does. When no active BOM of the core
# says exactly that, a new default core BOM is made (after the gate) and the coil row names it. A bought core (no
# BOM - NANO) is left as it is. The core's old BOM stays active (older coil BOMs name it).
CORE_BOMS = {}


def core_bom_of(code, c):
	if code in CORE_BOMS:
		return CORE_BOMS[code]["bom"]
	own = active_boms(code)
	if not own:
		CORE_BOMS[code] = {"bom": None, "lines": None}
		return None
	cur = frappe.db.get_value("Item", code, "default_bom")
	if cur not in own:
		cur = own[0]
	if not int(flt(R.get("core_bom_cap_insulation"))):
		CORE_BOMS[code] = {"bom": cur, "lines": None}
		return cur
	g = core_geometry(c)
	label = "%s" % (c.get("core_no") or code,)
	lams = []
	for r in frappe.get_all("BOM Item", filters={"parent": cur, "parenttype": "BOM"}, fields=["item_code", "item_name", "qty", "uom"], order_by="idx"):
		if ("%s" % (r.item_name or "",)).upper().startswith("CRGO LAMINATION"):
			lams.append({"item": r.item_code, "qty": flt(r.qty), "uom": r.uom, "why": "lamination, as on %s" % (cur,), "bom_no": None})
	if not g or not lams:
		NOTES.append("CHECK: %s (%s) - %s; its BOM %s is used as it is" % (
			label, code, "no ID / OD / HT on the design" if not g else "no CRGO lamination row on its BOM", cur))
		CORE_BOMS[code] = {"bom": cur, "lines": None}
		return cur
	lines = list(lams)
	h = round(g[5])
	if g[0]:
		lines = lines + core_insulation(round(g[1]), round(g[3]), h, c.get("kind"), c.get("ct_class"), label)
	else:
		rect = [g[1], g[2], g[3], g[4]]
		stack = (g[3] - g[1]) / 2.0
		cap = core_cap_item(stack)
		lines.append({"item": cap, "qty": ceil_up((g[3] + g[4]) * 4 / 500.0), "uom": "Nos",
					  "why": "core cap: stack %g mm, ((%g + %g) x 4) / 500 rounded up" % (stack, g[3], g[4]), "bom_no": None})
		lines = lines + core_insulation(g[1], g[3], h, c.get("kind"), c.get("ct_class"), label, rect)
	for b in own:
		if says(b, lines):
			CORE_BOMS[code] = {"bom": b, "lines": None}
			return b
	CORE_BOMS[code] = {"bom": "(new core BOM)", "lines": lines, "core_no": label}
	NOTES.append("CORE BOM: %s gets a new BOM - laminations as on %s + %s" % (
		code, cur, "; ".join(["%s %s %s" % (l["item"], l["qty"], l["uom"]) for l in lines[len(lams):]]) or "nothing"))
	return "(new core BOM)"


def new_core(c):
	"""The placeholder '(new) Core ...' for a core this build makes, or None (then it is listed as missing)."""
	g = core_geometry(c)
	label = "%s" % (c.get("core_no") or "core",)
	grade = ("%s" % (c.get("core_material") or "",)).strip().upper()
	if not g or not grade:
		return None
	cid = round(g[1])
	cod = round(g[3])
	h = round(g[5])
	name = "Core %dx%dx%d (%s)" % (cid, cod, h, grade)
	# A rectangular core too (user, 5 Dec 2026: DN-AGT-2026-00153 needed (80x85)x(124x129)x95 M4, which no
	# Item had, and Create stayed hidden). Named as the LT build and the existing Items name it.
	rect = None
	if not g[0]:
		rect = [round(g[1]), round(g[2]), round(g[3]), round(g[4])]
		name = "Rect Core (%dx%d)x(%dx%d)x%d (%s)" % (rect[0], rect[1], rect[2], rect[3], h, grade)
	if NEW_CORES.get(name):
		return NEW_CORES[name]["code"]
	weight = flt(c.get("core_weight_kg"))
	if weight <= 0:
		MISSING.append("%s: no core weight on the design - the new core %s cannot be made (read the design file again)" % (label, name))
		return None
	lines = []
	for part in split_height(h):
		lam = lamination_item(part, grade)
		if not lam:
			MISSING.append("%s: no Item 'CRGO Lamination %g Mm - %s' for the new core %s" % (label, part, grade, name))
			continue
		lines.append({"item": lam, "qty": round(weight * part / h, 3), "uom": "Kg", "why": "CRGO lamination %g mm" % (part,), "bom_no": None})
	lines = lines + core_insulation(cid, cod, h, c.get("kind"), c.get("ct_class"), label, rect)
	code = "(new) " + name
	NEW_CORES[name] = {"code": code, "name": name, "lines": lines, "core_no": label}
	NOTES.append("NEW CORE: %s - no core Item of this size and grade, made as the LT build makes it: %s" % (
		name, "; ".join(["%s %s %s" % (l["item"], l["qty"], l["uom"]) for l in lines]) or "no rows"))
	return code


def find_wire(swg):
	s = ("%s" % (swg or "",)).lower().split("x")[0].strip()
	if not s:
		return None
	hit = frappe.get_all("Item", filters={"item_name": "Copper Wire S.E. %s SWG" % (s,), "disabled": 0}, pluck="name")
	if len(hit) == 1:
		return hit[0]
	NOTES.append("CHECK: copper wire Item 'Copper Wire S.E. %s SWG': %s found" % (s, len(hit)))
	return None


def wire_parts(text):
	"""[[gauge, wires], ...] of "22 x 2 + 23 x 1", "22X2, 23X1" or "23" (as dn_build)."""
	out = []
	t = ("%s" % (text or "",)).upper().replace(",", "+").replace("&", "+").replace("*", "X")
	for part in t.split("+"):
		part = part.strip()
		if not part:
			continue
		bits = part.split("X")
		gauge = bits[0].replace("SWG", "").strip()
		n = 1
		if len(bits) > 1 and bits[1].strip():
			n = int(flt(bits[1].strip())) or 1
		hit = None
		for o in out:
			if o[0] == gauge:
				hit = o
		if hit:
			hit[1] = hit[1] + n
		elif gauge:
			out.append([gauge, n])
	return out


def gram_per_m(gauge):
	for r in frappe.get_cached_doc("Design Note Settings").get("wire_chart") or []:
		if ("%s" % (r.swg or "",)).strip() == gauge and flt(r.gram_per_m):
			return flt(r.gram_per_m)
	return flt((R.get("swg_gram_per_m") or {}).get(gauge))


def wire_rows(c, label):
	"""The coil's secondary copper rows for one core: [{item, qty, ...}], one per gauge. One gauge: the design's copper
	weight. Two gauges: that weight shared by wires x g/m (user, 2 Dec 2026 - only the first gauge used to be booked)."""
	out = []
	kg = flt(c.get("copper_weight_kg"))
	parts = wire_parts(c.get("wire_swg"))
	if not kg or not parts:
		return out
	share = []
	tot = 0.0
	for pt in parts:
		g = gram_per_m(pt[0]) if len(parts) > 1 else 1.0
		if not g:
			MISSING.append("%s: %s SWG has no gram-per-metre (Design Note Settings > Wire Chart) - its share of %s kg cannot be worked out" % (label, pt[0], kg))
		share.append(pt[1] * g)
		tot = tot + pt[1] * g
	for i in range(len(parts)):
		pt = parts[i]
		wi = find_wire(pt[0])
		q = round(kg * share[i] / tot, 3) if (len(parts) > 1 and tot) else round(kg, 3)
		if not wi:
			MISSING.append("the secondary wire Item for %s ('Copper Wire S.E. %s SWG', %s kg)" % (label, pt[0], q))
			continue
		why = "design copper weight of %s" % (label,)
		if len(parts) > 1:
			why = "%s: %s kg shared by wires x g/m - %s SWG x %s" % (label, kg, pt[0], pt[1])
		out.append({"item": wi, "qty": q, "uom": "Kg", "bom_no": None, "core": 0, "why": why})
	return out


def sfg_item(name, code, by_name=True):
	"""The coil / assembly Item: by the design team's code (CO07476, AS-FG07476), else by its name,
	else made on that code."""
	if code and frappe.db.exists("Item", code):
		return code
	# rev6.1 review: the name is only a fallback for the team's own coil / assembly codes (CO3CN225H-033 found as "Coil
	# NE33..."); the PRIMARY and the one-coil-per-core Items have fixed codes and are never taken by name - two FGs with
	# the same item_name would otherwise share them
	hit = frappe.get_all("Item", filters={"item_name": name[:140], "disabled": 0}, pluck="name") if by_name else []
	if hit:
		return hit[0]
	if action != "build":
		return "(new) %s %s" % (code or "", name[:60])
	it = frappe.get_doc({"doctype": "Item", "item_code": code or name[:140], "item_name": name[:140], "description": name,
						 "item_group": R["coil_item_group"], "stock_uom": "Nos", "gst_hsn_code": R["coil_hsn"],
						 "is_stock_item": 1, "include_item_in_manufacturing": 1, "taxes": [{"item_tax_template": R["sfg_tax"]}]})
	it.insert()
	LOG.append("Item created: %s (%s)" % (it.name, name[:60]))
	return it.name


def coil_code(fg):
	"""The team's coil code: FG07476 -> CO07476, F3CN225H-548 -> CO3CN225H-548."""
	if fg.upper().startswith("FG"):
		return "CO" + fg[2:]
	if fg.upper().startswith("F"):
		return "CO" + fg[1:]
	return "CO-" + fg


def bom_for(item, lines, default, label):
	"""The Item's active BOM that says exactly this, else a new one (submitted).

	Every decision is recorded in DECIDED, and the plan shows it, so "reused" in the plan can no
	longer become "made new" in the build (user review, 26 Nov 2026 - DN-2026-00133)."""
	if item.startswith("(new)"):
		DECIDED.append({"level": label, "item": item, "bom": "(new BOM)", "action": "new",
						"why": "the Item does not exist yet - it and its BOM will both be made"})
		return "(new BOM)"
	for b in active_boms(item):
		if says(b, lines):
			DECIDED.append({"level": label, "item": item, "bom": b, "action": "reuse",
							"why": "this BOM already says exactly these rows, so it is kept and made the default"})
			# the BOM that is right is used again - no new BOM (user, 22 Nov 2026) - and is THE default
			if default and action == "build":
				make_default(item, b)
			LOG.append("%s BOM reused: %s" % (label, b))
			return b
	if action != "build":
		DECIDED.append({"level": label, "item": item, "bom": "(new BOM)", "action": "new",
						"why": "no active BOM of this Item says exactly these rows"})
		LOG.append("%s BOM: new" % (label,))
		return "(new BOM)"
	bom = frappe.get_doc({"doctype": "BOM", "item": item, "company": COMPANY, "quantity": 1, "is_active": 1,
						  "is_default": default, "rm_cost_as_per": "Valuation Rate"})
	for l in lines:
		# No 1:1 fallback (user review, 26 Nov 2026). A row whose unit has no conversion used to be
		# booked one-for-one in the Item's stock unit with only a CHECK note - so a kg figure went
		# on as Nos. validate_rows() should have stopped us long before here; this is the backstop,
		# and it refuses rather than guesses.
		f = flt(to_stock(l["item"], l["uom"]))
		if not f:
			frappe.throw("Not built - nothing was changed. %s BOM: %s cannot be booked in %s - the Item has no such unit and no conversion for it." % (
				label, l["item"], l["uom"]))
		r = {"item_code": l["item"], "qty": l["qty"], "uom": l["uom"], "conversion_factor": f, "stock_qty": flt(l["qty"]) * f}
		if l.get("dne"):
			r["do_not_explode"] = 1
		elif l.get("bom_no") and not ("%s" % (l["bom_no"],)).startswith("("):
			# never write a plan placeholder such as "(new BOM)" onto a real BOM row
			r["bom_no"] = l["bom_no"]
		bom.append("items", r)
	bom.insert()
	bom.submit()
	DECIDED.append({"level": label, "item": item, "bom": bom.name, "action": "new",
					"why": "no active BOM of this Item said exactly these rows"})
	LOG.append("%s BOM created: %s" % (label, bom.name))
	return bom.name


def need_bom_write():
	"""The build changes is_default / is_active with frappe.db.set_value, which goes straight to
	the table and checks nothing. Without this a user who may only read BOMs could still retire
	them and move defaults (user review, 26 Nov 2026). BOM insert / submit are permission-checked
	by Frappe itself; these writes were not.

	frappe.has_permission is NOT available in a Server Script - every build failed with "module
	has no attribute 'has_permission'" (review of 27 Nov 2026). The DOCUMENT method is, so the
	check asks a new, unsaved BOM.

	Only BOM write is asked for. ERPNext itself writes Item.default_bom whenever a BOM is made the
	default, without asking for Item write, so asking for it here was stricter than ERPNext: it
	would refuse a designer who holds only the Design role (BOM write comes from Design / Design
	Head; Item write from Item Creator / Item Manager / Stock User - unrelated roles). On 27 Nov
	all 12 people who had made BOMs since August held both, so nobody was refused yet."""
	if not frappe.new_doc("BOM").has_permission("write"):
		frappe.throw("Not built - nothing was changed. You may not change BOMs (no write permission on BOM).")


def make_default(item, keep):
	"""keep is the Item's one default BOM (active)."""
	need_bom_write()
	for b in frappe.get_all("BOM", filters={"item": item, "is_default": 1, "name": ["!=", keep]}, pluck="name"):
		frappe.db.set_value("BOM", b, "is_default", 0)
	frappe.db.set_value("BOM", keep, {"is_default": 1, "is_active": 1})
	if frappe.db.get_value("Item", item, "default_bom") != keep:
		frappe.db.set_value("Item", item, "default_bom", keep)


def retire_others(item, keep, label):
	"""User, 22 Nov 2026: the old BOM that is not right is made INACTIVE once the new one is the default.
	Kept active only while an active BOM or an open work order still uses it (said in the log).
	Core Items are never passed here - this build makes no core BOM and retires none."""
	if not item or not keep or item.startswith("(new)"):
		return
	if action == "build":
		need_bom_write()
	for b in active_boms(item):
		if b == keep:
			continue
		users = []
		freed_by = []
		for parent in frappe.get_all("BOM Item", filters={"bom_no": b, "parenttype": "BOM"}, pluck="parent"):
			if parent == b:
				continue
			if RETIRING.get(parent):
				# a parent this same run is retiring does not keep its child alive
				freed_by.append(parent)
				continue
			if frappe.db.get_value("BOM", parent, "is_active") and frappe.db.get_value("BOM", parent, "docstatus") == 1:
				users.append(parent)
		# Work Orders. A STOPPED one counts as a user since the review of 25 Nov 2026: it can be
		# resumed and it still names this BOM, so retiring the BOM under it would leave it pointing
		# at an inactive BOM. Only Completed / Closed / Cancelled are finished with it.
		for w in frappe.get_all("Work Order", filters={"bom_no": b, "docstatus": ["<", 2],
						"status": ["not in", ["Completed", "Closed", "Cancelled"]]}, pluck="name"):
			users.append(w)
		# Production Plans and Material Requests that name this BOM (review of 25 Nov 2026). They
		# were not looked at before, so a BOM still planned for could be made inactive underneath
		# the plan. Checked only where the site has the child table and its bom_no field.
		PLANNERS = [["Production Plan", "Production Plan Item", ["Completed", "Closed", "Cancelled"]],
					["Production Plan", "Production Plan Sub Assembly Item", ["Completed", "Closed", "Cancelled"]],
					["Material Request", "Material Request Item", ["Stopped", "Cancelled", "Received", "Issued", "Transferred"]]]
		for pl in PLANNERS:
			parent_dt = pl[0]
			child_dt = pl[1]
			done = pl[2]
			if not frappe.db.exists("DocType", child_dt):
				continue
			if not frappe.get_meta(child_dt).has_field("bom_no"):
				continue
			for parent in frappe.get_all(child_dt, filters={"bom_no": b, "parenttype": parent_dt}, pluck="parent"):
				st = frappe.db.get_value(parent_dt, parent, ["docstatus", "status"], as_dict=True)
				if not st or frappe.utils.cint(st.docstatus) == 2:
					continue
				if ("%s" % (st.status or "",)) in done:
					continue
				if parent not in users:
					users.append(parent)
		# OUTDOOR ASSEMBLY (production check, 2 Dec 2026): production makes the MV assembly on Subcontracting Orders
		# (job worker), through a Subcontracting BOM that names the AS- Item's BOM. Retiring that BOM would leave the
		# Subcontracting BOM - and the next order Sales Order Auto Production raises - on an inactive BOM. An active
		# Subcontracting BOM or an open Subcontracting Order naming it keeps it active, and the plan says so.
		if frappe.db.exists("DocType", "Subcontracting BOM"):
			for sb in frappe.get_all("Subcontracting BOM", filters={"finished_good_bom": b, "is_active": 1}, pluck="name"):
				if SB_MOVED.get(sb):
					continue  # moved to the new ASSY BOM by this run (rev6.3)
				users.append(sb)
				NOTES.append("CHECK: Subcontracting BOM %s (outdoor assembly) still names the old %s BOM %s - the job worker's orders keep supplying its materials until %s is pointed at the new BOM %s" % (
					sb, label, b, sb, keep))
		if frappe.db.exists("DocType", "Subcontracting Order Item"):
			for so_ in frappe.get_all("Subcontracting Order Item", filters={"bom": b, "parenttype": "Subcontracting Order"}, pluck="parent"):
				sst = frappe.db.get_value("Subcontracting Order", so_, ["docstatus", "status"], as_dict=True)
				if sst and frappe.utils.cint(sst.docstatus) < 2 and ("%s" % (sst.status or "",)) not in ["Completed", "Closed", "Cancelled"] and so_ not in users:
					users.append(so_)
		if users:
			RETIRE.append({"level": label, "bom": b, "action": "kept active", "why": "still used by " + ", ".join(users[:4])})
			LOG.append("%s old BOM %s kept active - used by %s" % (label, b, ", ".join(users[:4])))
		else:
			RETIRING[b] = 1
			why = "no active BOM, work order, Production Plan, Material Request, Subcontracting BOM or open Subcontracting Order uses it"
			if freed_by:
				why = "its only user%s, %s, %s retired by this same build" % (
					"s" if len(freed_by) > 1 else "", ", ".join(freed_by[:3]), "are" if len(freed_by) > 1 else "is")
			RETIRE.append({"level": label, "bom": b, "action": "made inactive", "why": why})
			if action == "build":
				frappe.db.set_value("BOM", b, {"is_active": 0, "is_default": 0})
				LOG.append("%s old BOM %s made inactive" % (label, b))
			else:
				LOG.append("%s old BOM %s will be made inactive" % (label, b))


# ------------------------------------------------------------------ the design + the old BOM

item = frappe.get_doc("Item", doc.finished_item)
det = {}
if item.get("custom_mvct_details"):
	det = item.custom_mvct_details[0].as_dict()
cores = []
for c in item.get("custom_mvct_cores") or []:
	cores.append(c.as_dict())
if not cores:
	frappe.throw("Not built - %s has no MVCT cores (section MVCT Design). Read the design file on %s first." % (item.name, docname))
design = {"model": det.get("model") or ("%s" % (item.item_name or "",)).split(" ")[0],
		  "ratio": item.get("custom_ratio") or ratio_text(item.item_name), "rated_voltage_kv": det.get("rated_voltage_kv"),
		  "terminal_material": det.get("terminal_material"), "strip_width_mm": det.get("strip_width_mm"),
		  "strip_thickness_mm": det.get("strip_thickness_mm"), "strip_nos": det.get("strip_nos"),
		  "strip_length_mm": det.get("strip_length_mm"), "primary_copper_kg": det.get("primary_copper_kg"),
		  "resin_weight_kg": det.get("resin_weight_kg"),
		  "cores": cores}

# ---- THE FINISHED ITEM MUST BE THE DESIGN (user, 4 Dec 2026, DN-AGT-2026-00141): the class 0.5 / 5P10 design had been put
# on F1CN148H-034, the CL1.0/5P10 Item. The Item's name - model, ratio, burden, classes - must say what the design's cores
# say; otherwise nothing is built, and the plan names the Item that does fit (or says none exists: "Item Not Created /
# Not Found" - the build never creates the finished Item, CT item verification rule).
def name_tokens(name):
	out = {}
	parts = ("%s" % (name or "",)).split()
	if parts:
		out["model"] = parts[0]
	for x in parts[1:]:
		u = x.upper()
		if "/" in x and u.endswith("A") and "ratio" not in out:
			out["ratio"] = u
		elif u.endswith("VA") and "burden" not in out:
			out["burden"] = u
		elif u.startswith("CL") and "class" not in out:
			out["class"] = u[2:]
	return out


def item_fits(name, model, ratio, classes, burdens):
	t = name_tokens(name)
	if model and ("%s" % (t.get("model") or "",)).upper() != model.upper():
		return False
	if ratio and ("%s" % (t.get("ratio") or "",)).upper() != ratio.upper():
		return False
	if [class_key(x) for x in ("%s" % (t.get("class") or "",)).split("/") if x.strip()] != classes:
		return False
	ib = []
	for x in ("%s" % (t.get("burden") or "",)).replace("VA", "").split("-"):
		if x.strip():
			ib.append(flt(x))
	if burdens and ib:
		if len(ib) == 1:
			return not [b for b in burdens if b != ib[0]]
		return ib == burdens
	return True


def items_for_design(model, ratio, classes, burdens):
	out = []
	for r in frappe.get_all("Item", filters={"item_name": ["like", "%s %s%%" % (model, ratio)], "disabled": 0},
							fields=["name", "item_name", "item_group"], limit_page_length=500):
		u = ("%s" % (r.name,)).upper()
		if r.item_group in ("SFG", "Services") or u.startswith("AS-") or u.startswith("CO") or u.startswith("PR-") or u.startswith("SC-"):
			continue
		if item_fits(r.item_name, model, ratio, classes, burdens):
			out.append(r.name)
	return out


design_classes = [class_key(c.get("ct_class")) for c in cores]
design_burdens = [flt(c.get("burden_va")) for c in cores if flt(c.get("burden_va"))]
if len(design_burdens) != len(cores):
	design_burdens = []
if [x for x in design_classes if x] and not item_fits(item.item_name, design["model"], ratio_text(item.item_name), design_classes, design_burdens):
	right = items_for_design(design["model"], ratio_text(item.item_name), design_classes, design_burdens)
	want = "%s %s %s CL%s" % (design["model"], ratio_text(item.item_name), "-".join(["%g" % (b,) for b in design_burdens]) + "VA" if design_burdens else "",
							 "/".join([("%s" % (c.get("ct_class") or "",)).upper() for c in cores]))
	if len(right) == 1:
		MISSING.append("the finished Item %s (%s) is not this design (%s) - set %s (%s) on the note, read the design file again, then build" % (
			item.name, item.item_name, want, right[0], frappe.db.get_value("Item", right[0], "item_name")))
	elif right:
		MISSING.append("the finished Item %s (%s) is not this design (%s) - more than one Item fits: %s; set the right one on the note" % (
			item.name, item.item_name, want, ", ".join(right[:6])))
	else:
		MISSING.append("the finished Item %s (%s) is not this design (%s) - Item Not Created / Not Found: create it, set it on the note, then build" % (
			item.name, item.item_name, want))

# The model's own hardware list (user, 22 Nov 2026): MV ALL EXEL BOM CT & PT - 11KV CT.xlsx, 22KV CT.xlsx,
# 33KV CT.xlsx, one sheet per model; red rows (old, not used), the rule items, copper wire and cores left out.
# Used when the Item has no BOM of its own: [code, qty, uom, name].
MODEL_TEMPLATES = {
	"NE11KVCTA148H": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.01, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-043", 1, "Nos", "Mounting Plate MS 11KV MVCT(A250)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 4, "Nos", "Washer MS M10 X 2 Mm"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-036", 6, "Nos", "Cork Sheet For NE11KVCTA148"], ["RMIM-050", 6, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMBR-049", 12, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 1, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 2, "Nos", "Screw Csk M5 X 20"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPP-108", 1, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPM-002", 2, "Nos", "Packing Box 11kV MVCT-A-148"]],
	"NE11KVCTB148H": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.0015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.001, "Kg", "Adhesive Gum"], ["RMIM-099", 0.25, "Nos", "CELLO TAPE 10MM"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-044", 1, "Nos", "Mounting Plate MS 11KV MVCT(B300)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPM-003", 1, "Nos", "Packing Box 11kV MVCT-B"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMIM-042", 1, "Nos", "Cork Sheet For NE11KVCTB148"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"]],
	"NE11KVCTC148H": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-050", 1, "Nos", "Mounting Plate MS 11KV MVCT(C350)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-042", 1, "Nos", "Cork Sheet For NE11KVCTB148"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMBR-049", 4, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-081", 4, "Nos", "Washer MS M5 Plain"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPM-002", 1, "Nos", "Packing Box 11kV MVCT-A-148"]],
	"NE11KVCTBA165H": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.001, "Kg", "Adhesive Gum"], ["RMIM-099", 0.25, "Nos", "CELLO TAPE 10MM"], ["RMIM-098", 1, "Nos", "PU Foam Sheet 1mm"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-047", 1, "Nos", "Mounting Plate MS 11KV MVCT(BA)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMIM-035", 1, "Nos", "Cork Sheet For NE11KVCTBA165"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPM-002", 1, "Nos", "Packing Box 11kV MVCT-A-148"]],
	"NE11KVCTBB165H": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMIM-099", 0.25, "Nos", "CELLO TAPE 10MM"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-048", 1, "Nos", "Mounting Plate MS 11KV MVCT(BB)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPM-003", 1, "Nos", "Packing Box 11kV MVCT-B"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMIM-034", 1, "Nos", "Cork Sheet For NE11KVCTBB165"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"]],
	"NE11KVCTBC165H": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-0100", 0.015, "Kg", "NO-Max Paper (7mil) 125 Mm"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMIM-099", 0.25, "Nos", "CELLO TAPE 10MM"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-049", 1, "Nos", "Mounting Plate MS 11KV MVCT(BC)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPM-123", 1, "Nos", "Packing Box 11kV MVCT-(BC)"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMIM-109", 1, "Nos", "Cork Sheet For NE11KVCTBC165"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"]],
	"NEMVCT": [["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-033", 0.01, "Meter", "Mclube MA 2028"], ["RMPP-092", 1, "Nos", "Mounting Plate 11KV MVCT (Window Type)"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMTP-009", 4, "Nos", "Insert MS Round M10x22"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMPM-002", 1, "Nos", "Packing Box 11kV MVCT-A-148"]],
	"NE11KVCTA148HC": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-043", 1, "Nos", "Mounting Plate MS 11KV MVCT(A250)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 4, "Nos", "Washer MS M10 X 2 Mm"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-036", 1, "Nos", "Cork Sheet For NE11KVCTA148"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMBR-049", 4, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-081", 2, "Nos", "Washer MS M5 Plain"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPM-002", 1, "Nos", "Packing Box 11kV MVCT-A-148"]],
	"NE11KVCTB148HC": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.001, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMIM-042", 1, "Nos", "Cork Sheet For NE11KVCTB148"], ["RMPM-003", 1, "Nos", "Packing Box 11kV MVCT-B"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMPP-044", 1, "Nos", "Mounting Plate MS 11KV MVCT(B300)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"]],
	"NE11KVCTC148HC": [["RMPP-070", 1, "Nos", "CT Mounting Bracket 11KV MVCT(A)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-050", 1, "Nos", "Mounting Plate MS 11KV MVCT(C350)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMIM-040", 1, "Nos", "Press Board Sheet Bracket For 11KV MVCT"], ["RMIM-042", 1, "Nos", "Cork Sheet For NE11KVCTB148"], ["RMIM-050", 1, "Nos", "NO-Max Paper Bracket For 11KV MVCT"], ["RMBR-049", 4, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-081", 4, "Nos", "Washer MS M5 Plain"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPM-002", 1, "Nos", "Packing Box 11kV MVCT-A-148"]],
	"NE22KVCTA195H": [["RMPP-073", 1, "Nos", "CT Mounting Bracket 33KV CT(B125X125)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-060", 1, "Nos", "Mounting Plate MS 22KV MVCT(A) 195"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMIM-047", 1, "Nos", "NO-Max Paper Bracket For 33KV MVCTB(125x125)"], ["RMIM-039", 1, "Nos", "Press Board Sheet Bracket For 33KV MVCTB(125x125)"], ["RMIM-041", 1, "Nos", "Cork Sheet For NE22KVCTA195"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPM-004", 1, "Nos", "Packing Box 22kV MVPT-A"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"]],
	"NE22KVCTB225H": [["RMPP-073", 1, "Nos", "CT Mounting Bracket 33KV CT(B125X125)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-052", 1, "Nos", "Mounting Plate MS 33KV MVCT(B)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 4, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPM-118", 1, "Nos", "Packing Box 33kV MVCT-B225"], ["RMIM-044", 1, "Nos", "Cork Sheet For NE33KVCTB225"], ["RMIM-047", 1, "Nos", "NO-Max Paper Bracket For 33KV MVCTB(125x125)"], ["RMIM-039", 1, "Nos", "Press Board Sheet Bracket For 33KV MVCTB(125x125)"], ["FG00390", 1, "Nos", "Wooden Plate 360x250x08mm"], ["RMPM-8", 1, "Nos", "Packing Box 33kV MVCT-B"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"]],
	"NE33KVCTB225H": [["RMPP-073", 1, "Nos", "CT Mounting Bracket 33KV CT(B125X125)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-052", 1, "Nos", "Mounting Plate MS 33KV MVCT(B)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 2, "Nos", "Washer MS M5 Plain"], ["RMPM-118", 1, "Nos", "Packing Box 33kV MVCT-B225"], ["RMIM-044", 1, "Nos", "Cork Sheet For NE33KVCTB225"], ["RMIM-047", 1, "Nos", "NO-Max Paper Bracket For 33KV MVCTB(125x125)"], ["RMIM-039", 1, "Nos", "Press Board Sheet Bracket For 33KV MVCTB(125x125)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"]],
	"NE33KVCTC225H": [["RMPP-074", 1, "Nos", "CT Mounting Bracket 33KV CT(C161X161)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPM-007", 1, "Nos", "Packing Box 33kV MVCT-C"], ["RMIM-033", 1, "Nos", "Cork Sheet For NE33KVCTC225"], ["RMIM-0102", 1, "Nos", "Press Board Sheet Bracket For 33KV MVCTC(161X161mm)"], ["RMIM-046", 1, "Nos", "NO-Max Paper Bracket For 33KV MVCTC(161x161)"], ["RMPP-051", 1, "Nos", "Mounting Plate MS 33KV MVCT(C)"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"]],
	"NE33KVCTD225H": [["RMPP-074", 1, "Nos", "CT Mounting Bracket 33KV CT(C161X161)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.001, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-054", 1, "Nos", "Mounting Plate MS 33KV MVCT(D)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPM-007", 1, "Nos", "Packing Box 33kV MVCT-C"], ["RMIM-033", 1, "Nos", "Cork Sheet For NE33KVCTC225"], ["RMIM-047", 1, "Nos", "NO-Max Paper Bracket For 33KV MVCTB(125x125)"], ["RMIM-039", 1, "Nos", "Press Board Sheet Bracket For 33KV MVCTB(125x125)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"]],
	"NE33KVCTB225HC": [["RMPP-073", 1, "Nos", "CT Mounting Bracket 33KV CT(B125X125)"], ["RMCH-033", 0.001, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-052", 1, "Nos", "Mounting Plate MS 33KV MVCT(B)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPM-118", 1, "Nos", "Packing Box 33kV MVCT-B225"], ["RMIM-044", 1, "Nos", "Cork Sheet For NE33KVCTB225"], ["RMIM-047", 1, "Nos", "NO-Max Paper Bracket For 33KV MVCTB(125x125)"], ["RMIM-039", 1, "Nos", "Press Board Sheet Bracket For 33KV MVCTB(125x125)"], ["RMPM-101", 1, "Nos", "Wooden Plate 360x250x10mm"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"]],
	"NE33KVCTC225HC": [["RMPP-074", 1, "Nos", "CT Mounting Bracket 33KV CT(C161X161)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-016", 0.0001, "Kg", "Adhesive Gum"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMPP-051", 1, "Nos", "Mounting Plate MS 33KV MVCT(C)"], ["RMMB-001", 4, "Nos", "Bolt MS Hex M10 X 20mm"], ["RMMB-088", 4, "Nos", "Spring Washer M10"], ["RMMB-090", 6, "Nos", "Washer MS M10 X 2 Mm"], ["RMBR-049", 6, "Nos", "Brass Screw M5x8 (Nikel Plated)"], ["RMBR-024", 2, "Nos", "Brass Terminal RCCT M5x8"], ["RMMB-100", 2, "Nos", "Screw CH M5 X8 Mm"], ["RMMB-079", 1, "Nos", "Screw Csk M5 X 20"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMMB-081", 3, "Nos", "Washer MS M5 Plain"], ["RMPM-007", 1, "Nos", "Packing Box 33kV MVCT-C"], ["RMIM-033", 1, "Nos", "Cork Sheet For NE33KVCTC225"], ["FG00390", 1, "Nos", "Wooden Plate 360x250x08mm"], ["RMIM-046", 1, "Nos", "NO-Max Paper Bracket For 33KV MVCTC(161x161)"], ["RMIM-038", 1, "Nos", "Press Board Sheet Bracket For 33KV MVCTB(161x161)"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMPP-108", 2, "Nos", "MS PLATE 40X20X3 (32272)"]],
	"NE33KVCTWA265-120": [["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RM00500", 1, "Nos", "CORK SHEET FOR NE33KVCTW265"], ["RM00501", 1, "Nos", "MOUNTING PLATE FOR NE33KVCTW265"], ["RM00503", 1, "Nos", "BRACKET FOR NE33KVCTW265-ROUND"], ["RM00512", 0.2, "Nos", "Copper Lug 2.5sqm"], ["RML-009", 0.2, "Nos", "Copper Pin Type Lug 2.5sqm"], ["RM00510", 0.2, "Nos", "FIBER GLASS INSULATED COPPER WIRE  2.5sqm"], ["RMIM-073", 1.375, "Nos", "Crepe Paper Roll 25mm Semiconductor (Black Color)"], ["RMIM-074", 1.1, "Nos", "Crepe Paper"], ["RM00522", 1, "Nos", "ALUMINIUM PIPE FOR 33KV WINDOW TYPE CT (120X127X351)"]],
	"NE33KVCTWC265-120": [["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RM00500", 1, "Nos", "CORK SHEET FOR NE33KVCTW265"], ["RM00501", 1, "Nos", "MOUNTING PLATE FOR NE33KVCTW265"], ["RM00503", 1, "Nos", "BRACKET FOR NE33KVCTW265-ROUND"], ["RM00512", 0.2, "Nos", "Copper Lug 2.5sqm"], ["RML-009", 0.2, "Nos", "Copper Pin Type Lug 2.5sqm"], ["RM00510", 0.2, "Nos", "FIBER GLASS INSULATED COPPER WIRE  2.5sqm"], ["RMIM-073", 1.375, "Nos", "Crepe Paper Roll 25mm Semiconductor (Black Color)"], ["RMIM-074", 1.1, "Nos", "Crepe Paper"], ["RM00524", 1, "Nos", "ALUMINIUM PIPE FOR 33KV WINDOW TYPE CT (120X127X476)"]],
	"NE33KVCTWB265-100": [["RMIM-045", 0.015, "Kg", "NO-Max Paper (7mil)"], ["RMCH-033", 0.01, "Litre", "Mclube MA 2028"], ["RMMB-076", 4, "Nos", "Screw CSK M10 X 16mm"], ["RMAP-011", 1, "Nos", "Acrylic Plate For 11kV MVCT(A)"], ["RMMB-045", 2, "Nos", "Nut MS Hex M5"], ["RMCH-016", 0.01, "Kg", "Adhesive Gum"], ["RM00500", 1, "Nos", "CORK SHEET FOR NE33KVCTW265"], ["RM00501", 1, "Nos", "MOUNTING PLATE FOR NE33KVCTW265"], ["RM00503", 1, "Nos", "BRACKET FOR NE33KVCTW265-ROUND"], ["RM00512", 0.2, "Nos", "Copper Lug 2.5sqm"], ["RML-009", 0.2, "Nos", "Copper Pin Type Lug 2.5sqm"], ["RM00510", 0.2, "Nos", "FIBER GLASS INSULATED COPPER WIRE  2.5sqm"], ["RMIM-073", 1.375, "Nos", "Crepe Paper Roll 25mm Semiconductor (Black Color)"], ["RMIM-074", 1.1, "Nos", "Crepe Paper"], ["RM00499", 1, "Nos", "ALUMINIUM PIPE FOR 33KV WINDOW TYPE CT (101.6X108X396)"]],
}

own = active_boms(item.name)
if not own:
	# a draft BOM of the Item's own still tells its hardware
	own = frappe.get_all("BOM", filters={"item": item.name, "docstatus": 0}, pluck="name", order_by="modified desc")
src_fg = None
template = False
tpl_rows = MODEL_TEMPLATES.get(("%s" % (design["model"] or "",)).upper().strip())
if own:
	src_fg = own[0]
elif tpl_rows:
	template = True
else:
	for it in frappe.get_all("Item", filters={"item_name": ["like", design["model"] + " %"], "disabled": 0, "name": ["!=", item.name]}, pluck="name"):
		for b in active_boms(it):
			if sub_row(bom_rows(b), "ASSY"):
				if not src_fg or frappe.db.get_value("BOM", b, "modified") > frappe.db.get_value("BOM", src_fg, "modified"):
					src_fg = b
			break
	template = True
if not src_fg and not (template and tpl_rows):
	frappe.throw("Not built - no old BOM for %s, no hardware list for model %s, and no other Item of it to take the hardware from." % (item.name, design["model"]))
old_assy = []
old_coil = []
a = None
if src_fg:
	old_fg = bom_rows(src_fg)
	a = sub_row(old_fg, "ASSY")
else:
	old_fg = []
	for t in tpl_rows:
		old_fg.append(dict({"item_code": t[0], "qty": t[1], "uom": t[2], "item_name": t[3], "bom_no": None,
									"parent": "the %s hardware list" % (design["model"],)}))
	src_fg = "the %s hardware list (MV ALL EXEL BOM CT & PT)" % (design["model"],)
if a:
	old_assy = bom_rows(a.bom_no)
	cr = sub_row(old_assy, "COIL")
	if cr and not template:
		old_coil = bom_rows(cr.bom_no)
LOG.append("Old BOM: %s%s%s" % (src_fg, (" + " + a.bom_no) if a else "", " (another Item of the model)" if (template and not tpl_rows) else ""))

p = plan_rows(design, old_assy, old_fg)

# ---- CORE + COIL
coil_lines = []
core_plan = []
if old_coil:
	for r in old_coil:
		# the MV wrapping is worked out again below, never carried (a re-run would add it twice)
		if r.item_code in [R["item_cotton"], R["item_polyester"], R["item_kraft"], R["item_cello_24"],
						   R["item_sleeve_red"], R["item_sleeve_black"], R["item_sleeve_white"]]:
			continue
		coil_lines.append({"item": r.item_code, "qty": flt(r.qty), "uom": r.uom, "why": "kept from %s" % (r.parent,), "bom_no": None, "core": 0})
	LOG.append("Coil rows from the Item's own coil BOM %s" % (old_coil[0].parent,))
k = 0
wires = {}
USED_COIL_ROWS = {}
for c in cores:
	code = None
	if old_coil:
		# the coil's own core row of this size: ID and OD (either order: (114x119) or (119x114)) and the
		# material; the height may differ (a bought nano core 26 high for a design 30) - said, not stopped
		g = core_geometry(c)
		if g:
			mat = ("(%s)" % (("%s" % (c.get("core_material") or "",)).strip(),)).lower()
			if g[0]:
				keys = ["%gx%g" % (g[1], g[3])]
			else:
				keys = ["(%gx%g)x(%gx%g)" % (g[1], g[2], g[3], g[4]), "(%gx%g)x(%gx%g)" % (g[1], g[2], g[4], g[3])]
			for r in old_coil:
				nm = ("%s" % (r.item_name or "",)).lower().replace(" ", "")
				if code or USED_COIL_ROWS.get(r.item_code) or (mat != "()" and mat not in nm):
					continue
				for key in keys:
					if key in nm:
						code = r.item_code
				if code:
					USED_COIL_ROWS[r.item_code] = 1
					if ("x%g" % (g[5],)) not in nm:
						NOTES.append("CHECK: %s design height %s, the coil's core %s is another height - kept" % (c.get("core_no"), g[5], r.item_name))
	if not code:
		CORE_HITS[0] = -1
		code = find_core_item(c)
		if not code and CORE_HITS[0] == 0:
			code = new_core(c)
	if not code:
		MISSING.append("the core Item for %s (%s x %s x %s %s) - none found, or more than one" % (
			c.get("core_no"), c.get("core_id"), c.get("core_od"), c.get("core_height_mm"), c.get("core_material") or ""))
	if not old_coil:
		if code:
			hit = None
			for l in coil_lines:
				if l["item"] == code:
					hit = l
			if hit:
				hit["qty"] = hit["qty"] + 1
			else:
				coil_lines.append({"item": code, "qty": 1, "uom": "Nos", "why": c.get("core_no"), "bom_no": None, "core": 1})
		for wr in wire_rows(c, c.get("core_no")):
			wires[wr["item"]] = flt(wires.get(wr["item"])) + flt(wr["qty"])
	core_plan.append({"no": c.get("core_no"), "item": code, "wrap": p["core"][k], "size": "%s x %s x %s" % (c.get("core_id"), c.get("core_od"), c.get("core_height_mm"))})
	k = k + 1
for wi in wires:
	coil_lines.append({"item": wi, "qty": round(wires[wi], 3), "uom": "Kg", "why": "design copper weight", "bom_no": None, "core": 0})

# The MV wrapping goes on the COIL BOM (user, 24 Nov 2026). No MV core BOM is made: every core row
# below is Do Not Explode, so a BOM of the core's own would never be exploded here and its cotton /
# polyester would never be issued or costed. The core's own default (LV) BOM is left exactly as it is.
for cp in core_plan:
	cp["bom"] = None
	for w in cp["wrap"]:
		hit = None
		for l in coil_lines:
			if l["item"] == w["item"]:
				hit = l
		if hit:
			hit["qty"] = round(hit["qty"] + w["qty"], 4)
			hit["why"] = (hit.get("why") or "") + ", %s" % (cp["no"],)
		else:
			coil_lines.append({"item": w["item"], "qty": w["qty"], "uom": w["uom"],
							   "why": "core wrapping: %s" % (cp["no"],), "bom_no": None, "core": 0})
	if not cp["wrap"]:
		NOTES.append("CHECK: %s (%s) - no wrapping worked out (no ID / OD / HT)" % (cp["no"], cp["size"]))
LOG.append("Core wrapping (cotton, polyester) is booked on the COIL BOM; kraft on the ASSY BOM - no MV core BOM is made")
# Core rows of the coil BOM are NOT Do Not Explode (user, 27 Nov 2026, replacing 22 Nov): the core is a
# separate SFG with its own BOM and its own Core Work Order, so its row names the core Item's own BOM (a
# bought core - NANO, no BOM - names none). mv_work_orders drafts every work order single-level, so the
# coil work order takes the finished core and the core's laminations are issued once, to the core's.
CORE_ITEMS = {}
for cp in core_plan:
	if cp["item"]:
		CORE_ITEMS[cp["item"]] = 1
for l in coil_lines:
	if CORE_ITEMS.get(l["item"]) and ("%s" % (l["item"],)).startswith("(new)"):
		l["dne"] = 0
		l["bom_no"] = "(new BOM)"
		l["why"] = (l.get("why") or "") + " - new core, on its own new BOM"
	elif CORE_ITEMS.get(l["item"]):
		cb = None
		k2 = 0
		for cp in core_plan:
			if cp["item"] == l["item"] and not cb:
				cb = core_bom_of(l["item"], cores[k2])
			k2 = k2 + 1
		l["dne"] = 0
		l["bom_no"] = cb
		l["why"] = (l.get("why") or "") + (" - on its own BOM %s" % (cb,) if cb else " - bought (no BOM)")

# ---- ONE COIL PER CORE (user, 2 Dec 2026). The coil lines worked out above are for the whole CT; with 2+ cores
# they are split: each coil takes its own core row (on the core's own BOM), its own secondary wire (from the design:
# the core's SWG and copper weight) and its own wrapping. Anything else kept from an older coil BOM goes on coil 1.
COILS = []
if len(cores) > 1 and int(flt(R.get("coil_per_core"))):
	wrap_items = [R["item_cotton"], R["item_polyester"], R["item_kraft"]]
	kept = []
	for l in coil_lines:
		if CORE_ITEMS.get(l["item"]) or ("%s" % (l["item"],)).startswith("RMCW-") or l["item"] in wrap_items:
			continue
		kept.append(l)
	k = 0
	for cp in core_plan:
		c = cores[k]
		lines = []
		if cp["item"] and ("%s" % (cp["item"],)).startswith("(new)"):
			lines.append({"item": cp["item"], "qty": 1, "uom": "Nos", "dne": 0, "bom_no": "(new BOM)", "core": 1,
						  "why": "%s - new core, on its own new BOM" % (cp["no"],)})
		elif cp["item"]:
			cb = core_bom_of(cp["item"], c)
			lines.append({"item": cp["item"], "qty": 1, "uom": "Nos", "dne": 0, "bom_no": cb, "core": 1,
						  "why": "%s - %s" % (cp["no"], ("on its own BOM %s" % (cb,)) if cb else "bought (no BOM)")})
		for wr in wire_rows(c, cp["no"]):
			lines.append(wr)
		for w in cp["wrap"]:
			lines.append({"item": w["item"], "qty": w["qty"], "uom": w["uom"], "bom_no": None, "core": 0,
						  "why": "core wrapping: %s" % (cp["no"],)})
		if k == 0:
			for l in kept:
				lines.append(dict(l, why=(l.get("why") or "") + " (on coil 1)"))
		COILS.append({"no": k + 1, "core_no": cp["no"], "kind": ("%s" % (c.get("kind") or "",)).upper(), "lines": lines})
		k = k + 1
	LOG.append("One coil per core: %s coils (user, 2 Dec 2026)" % (len(COILS),))
else:
	COILS.append({"no": 0, "core_no": "", "kind": "", "lines": coil_lines})

# cello tape + FG sleeves on the coils (user, 5 Dec 2026): "each" = every coil, "first" = coil 1, "last" = the last
for ce in p.get("coil_extra") or []:
	targets = COILS
	if ce["coil"] == "first":
		targets = COILS[:1]
	elif ce["coil"] == "last":
		targets = COILS[-1:]
	for cl in targets:
		add(cl["lines"], ce["item"], ce["qty"], ce["uom"], ce["why"], ce["name"])
		for l in cl["lines"]:
			if l["item"] == ce["item"]:
				l.setdefault("core", 0)

# ---- EVERY row of every level is checked here, not inside add() (user review, 26 Nov 2026).
# coil_lines covers the core rows, the secondary wire and anything kept from the Item's own coil
# BOM; p["assy"] and p["fg"] cover the rule rows and whatever was kept from the old BOM.
for cl in COILS:
	validate_rows("COIL" + ((" %s" % (cl["no"],)) if cl["no"] else ""), cl["lines"])
for nc in NEW_CORES:
	validate_rows("CORE " + nc, NEW_CORES[nc]["lines"])
for cbk in CORE_BOMS:
	if CORE_BOMS[cbk]["lines"]:
		validate_rows("CORE " + cbk, CORE_BOMS[cbk]["lines"])
validate_rows("ASSY", p["assy"])
validate_rows("PRIMARY", p["primary"])
validate_rows("FG", p["fg"])


def gate():
	"""NOTHING has been written before the first of these (user review, 23 Nov 2026): while any row
	is missing, or cannot take its unit, the build refuses - no Item created, no BOM saved, no BOM
	retired, no default moved."""
	if action == "build" and MISSING:
		frappe.throw("Not built - nothing was changed. These are missing:<br>- %s<br><br>Create them, add the unit conversion, or set their codes in Design Note Settings &gt; mv_bom_rules; then build again." % (
			"<br>- ".join(MISSING),))


gate()
# the BOM permission is checked before the first write too, not only inside make_default
if action == "build":
	need_bom_write()

# Two builds of the same Item at once - a double-clicked Create, two browser tabs, two designers
# (risk review, 27 Nov 2026). Tried on test: the second build collided with the first on ERPNext's
# BOM name (IntegrityError 1062, duplicate entry) and, the build being one transaction, rolled back
# whole - so the site stayed right, but only by that collision, and the designer saw a database
# error. Now a LOCKING read takes the finished Item's row before the first write. A second build
# waits there until the first has committed; the locking read then sees the first build's result
# (a plain read would not - it keeps the view from when this build started), and since this build's
# plan was made from the Item as it was, it refuses in plain words instead of colliding.
if action == "build":
	default_now = frappe.db.get_value("Item", item.name, "default_bom", for_update=True)
	if ("%s" % (default_now or "",)) != ("%s" % (item.get("default_bom") or "",)):
		frappe.throw("Not built - nothing was changed. Another build of %s finished while this one was waiting, and its default BOM is now %s. Open 2. Create MV BOM again to see the new plan." % (
			item.name, default_now or "none"))

# ---- the new cores (user, 4 Dec 2026): Item + its own BOM, before the coils that take them
for nc in NEW_CORES:
	ncd = NEW_CORES[nc]
	if action == "build":
		if not frappe.db.exists("Item", ncd["name"]):
			frappe.get_doc({"doctype": "Item", "item_code": ncd["name"], "item_name": ncd["name"], "description": ncd["name"],
							"item_group": "SFG", "stock_uom": "Nos", "gst_hsn_code": s_dn("hsn_core", "85049010"),
							"is_stock_item": 1, "include_item_in_manufacturing": 1,
							"taxes": [{"item_tax_template": R["sfg_tax"]}]}).insert()
			LOG.append("Core Item created: %s (%s)" % (ncd["name"], ncd["core_no"]))
		nb = bom_for(ncd["name"], ncd["lines"], 1, "CORE")
		for cl in COILS:
			for l in cl["lines"]:
				if l["item"] == ncd["code"]:
					l["item"] = ncd["name"]
					l["bom_no"] = nb
		for l in coil_lines:
			if l["item"] == ncd["code"]:
				l["item"] = ncd["name"]
				l["bom_no"] = nb
		for cp in core_plan:
			if cp["item"] == ncd["code"]:
				cp["item"] = ncd["name"]
	else:
		bom_for(ncd["code"], ncd["lines"], 1, "CORE")
		LOG.append("Core %s will be created (%s) with its own BOM" % (ncd["name"], ncd["core_no"]))

# ---- existing cores whose BOM lacks the core cap / insulation (user, 5 Dec 2026)
for cbk in CORE_BOMS:
	cbd = CORE_BOMS[cbk]
	if not cbd["lines"]:
		continue
	nb = bom_for(cbk, cbd["lines"], 1, "CORE " + cbd["core_no"])
	if action == "build":
		for cl in COILS:
			for l in cl["lines"]:
				if l["item"] == cbk and l.get("bom_no") == "(new core BOM)":
					l["bom_no"] = nb
		for l in coil_lines:
			if l["item"] == cbk and l.get("bom_no") == "(new core BOM)":
				l["bom_no"] = nb

coil_item = None
assy_item = None
if a and not template:
	assy_item = a.item_code
	cr = sub_row(old_assy, "COIL")
	if cr:
		coil_item = cr.item_code
if not coil_item and not COILS[0]["no"]:
	coil_item = sfg_item("COIL " + item.item_name, coil_code(item.name))
# one coil Item per core (user, 2 Dec 2026): CO<FG>-1 "COIL 1 (METERING) <FG name>", CO<FG>-2 ...
for cl in COILS:
	if cl["no"]:
		cl["item"] = sfg_item("COIL %s (%s) %s" % (cl["no"], cl["kind"] or cl["core_no"], item.item_name), "%s-%s" % (coil_code(item.name), cl["no"]), False)
	else:
		cl["item"] = coil_item
if not assy_item:
	assy_item = sfg_item("ASSY " + item.item_name, "AS-" + item.name)
# the coil and assembly Items are themselves rows on their parent BOMs, and an existing one may
# be kept in another unit - the old check never looked at them (user review, 26 Nov 2026)
primary_item = sfg_item("PRIMARY " + item.item_name, "PR-" + item.name, False)
for cl in COILS:
	validate_rows("ASSY", [{"item": cl["item"], "qty": 1, "uom": "Nos", "why": "the coil Item"}])
validate_rows("ASSY", [{"item": primary_item, "qty": 1, "uom": "Nos", "why": "the primary Item"}])
validate_rows("FG", [{"item": assy_item, "qty": 1, "uom": "Nos", "why": "the assembly Item"}])
gate()

for cl in COILS:
	cl["bom"] = bom_for(cl["item"], cl["lines"], 1, "COIL" + ((" %s" % (cl["no"],)) if cl["no"] else ""))
coil_item = COILS[0]["item"]
coil_bom = COILS[0]["bom"]

# The child row carries the child's BOM. In a PLAN that BOM may not exist yet, and it used to be
# left EMPTY on the row - which let says() match an old parent BOM and report "reused", while the
# build put the real child BOM on the row, found no match and made a new parent BOM and retired the
# old one (user review, 26 Nov 2026 - DN-2026-00133). The placeholder is carried instead: it matches
# no real BOM, so the plan says "new" exactly where the build will make one. bom_for never writes a
# placeholder onto a BOM row.
primary_bom = None
if p["primary"]:
	primary_bom = bom_for(primary_item, p["primary"], 1, "PRIMARY")
else:
	NOTES.append("CHECK: no primary strip / terminal on the design - no PRIMARY BOM")
assy_lines = list(p["assy"])
for cl in COILS:
	assy_lines.append({"item": cl["item"], "qty": 1, "uom": "Nos", "why": ("coil %s - %s" % (cl["no"], cl["core_no"])) if cl["no"] else "coil", "bom_no": cl["bom"]})
if primary_bom:
	assy_lines.append({"item": primary_item, "qty": 1, "uom": "Nos", "why": "primary (terminal, strip, bolt, cotton, polyester, MS plate)", "bom_no": primary_bom})
assy_bom = bom_for(assy_item, assy_lines, 1, "ASSY")
# OUTDOOR ASSEMBLY (rev6.3): the AS- Item's active Subcontracting BOM moves to the new ASSY BOM, so the job worker's next
# Subcontracting Order issues the new rows - the coil(s), the primary and the hardware - and the outdoor route of the line
# carries over. Only a Subcontracting BOM of THIS assembly Item; one the user may not change is reported, not moved.
if assy_bom and frappe.db.exists("DocType", "Subcontracting BOM"):
	for sbr in frappe.get_all("Subcontracting BOM", filters={"finished_good": assy_item, "is_active": 1}, fields=["name", "finished_good_bom"]):
		if sbr.finished_good_bom == assy_bom:
			continue
		sbd = frappe.get_doc("Subcontracting BOM", sbr.name)
		if not sbd.has_permission("write"):
			NOTES.append("CHECK: Subcontracting BOM %s (outdoor assembly) names %s - you may not change it; move it to %s by hand" % (
				sbr.name, sbr.finished_good_bom, assy_bom))
			continue
		# review of rev6.3: ERPNext refuses to save a Subcontracting BOM whose AS- Item is not ticked Is Sub-Contracted Item (seen
		# on test) - that must not fail the whole build: the old ASSY BOM stays active for it and the plan says so
		if not frappe.db.get_value("Item", assy_item, "is_sub_contracted_item"):
			NOTES.append("CHECK: %s is not ticked Is Sub-Contracted Item - Subcontracting BOM %s stays on %s; tick it and build again" % (
				assy_item, sbr.name, sbr.finished_good_bom))
			continue
		SB_MOVED[sbr.name] = sbr.finished_good_bom
		if action == "build" and not ("%s" % (assy_bom,)).startswith("("):
			sbd.finished_good_bom = assy_bom
			try:
				sbd.save()
				LOG.append("Subcontracting BOM %s moved from %s to %s (outdoor assembly)" % (sbr.name, sbr.finished_good_bom, assy_bom))
			except Exception as sb_err:
				SB_MOVED.pop(sbr.name, None)
				NOTES.append("CHECK: Subcontracting BOM %s (outdoor assembly) could not be moved to %s (%s) - move it by hand" % (
					sbr.name, assy_bom, frappe.utils.strip_html("%s" % (sb_err,))[:160]))
		else:
			LOG.append("Subcontracting BOM %s will be moved from %s to the new ASSY BOM (outdoor assembly)" % (sbr.name, sbr.finished_good_bom))
fg_lines = p["fg"] + [{"item": assy_item, "qty": 1, "uom": "Nos", "why": "assembly", "bom_no": assy_bom}]
fg_bom = bom_for(item.name, fg_lines, 1, "FG")

# Old BOMs out, top down (FG first, so the ASSY / COIL / core BOMs it named are free in turn).
retire_others(item.name, fg_bom, "FG")
retire_others(assy_item, assy_bom, "ASSY")
for cl in COILS:
	retire_others(cl["item"], cl["bom"], "COIL" + ((" %s" % (cl["no"],)) if cl["no"] else ""))
# rev6.1 review: with one coil per core the old single coil (CO<FG>, or the coil the old ASSY named) is no longer on any
# new BOM - its BOMs go inactive like any old BOM, unless an open work order / Subcontracting Order / BOM still uses them
if COILS[0]["no"]:
	old_cr = sub_row(old_assy, "COIL") if old_assy else None
	for oc in [coil_code(item.name), old_cr.item_code if old_cr else None]:
		if oc and not ("%s" % (oc,)).startswith("(") and oc not in [cl["item"] for cl in COILS] and frappe.db.exists("Item", oc):
			retire_others(oc, "(none)", "OLD COIL")
if primary_bom:
	retire_others(primary_item, primary_bom, "PRIMARY")

# update_modified is off so the user's open Design Note can still be saved afterwards
# ("Document has been modified" otherwise); the client script reloads the form after a build.
if action == "build" and not fg_bom.startswith("("):
	frappe.db.set_value("Design Note", docname, "bom", fg_bom, update_modified=False)

# Everything, or nothing (user review, 23 Nov 2026). There is NO commit as the build goes: this is
# the only one, and it is the last thing the build does. Any frappe.throw above this line - a
# missing Item, a BOM that will not submit, a core Item that was not found - leaves the site exactly
# as it was, with no BOM saved, none made the default and none retired.
if action == "build":
	frappe.db.commit()

frappe.response["message"] = {"facts": p["facts"], "cores": core_plan, "coil": {"item": coil_item, "bom": coil_bom, "lines": COILS[0]["lines"]},
							  "coils": [{"no": cl["no"], "core_no": cl["core_no"], "item": cl["item"], "bom": cl["bom"], "lines": cl["lines"]} for cl in COILS],
							  "assy": {"item": assy_item, "bom": assy_bom, "lines": assy_lines},
							  "primary": {"item": primary_item, "bom": primary_bom, "lines": p["primary"]},
							  "fg": {"item": item.name, "bom": fg_bom, "lines": fg_lines},
							  "notes": NOTES, "log": LOG, "missing": MISSING, "decided": DECIDED,
							  "retire": RETIRE, "built": action == "build"}
