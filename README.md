# MV-CT — MVCT BOM build (4-14 Dec 2026) and MV work orders (5-8 Dec 2026) changes (ERPNext)

Only what changed on 4 and 5 Dec 2026, as patches against the Server Scripts `mv_bom_build`
(Design Note button "2. Create MV BOM") and `mv_item_spec` (Design Note After Save). The full scripts are not here.

| File | Change | From -> to (sha1, first 8) |
|---|---|---|
| `2026-12-04/2026-12-04_mv_bom_build.patch` | 4 Dec | `187eb54d` (rev6.3, 2 Dec) -> `c8360d5e` |
| `2026-12-04/2026-12-04_mv_item_spec.patch` | 4 Dec | before -> after the "finished Item must be the design" block |
| `2026-12-04/mv_item_spec.edits.json` | 4 Dec | the same change as anchored edits (how it was installed) |
| `2026-12-05/2026-12-05_mv_bom_build.patch` | 5 Dec | `c8360d5e` -> `52940b21` |
| `2026-12-05/FG07538_MV_BOM_FINAL.pdf` | 5 Dec | all BOM levels of FG07538 built on test with the 5 Dec rules |

## Where they run
| Site | mv_bom_build | Has |
|---|---|---|
| newtektest.flowbitai.com | `52940b21` (5 Dec 13:06) | everything below |
| newtek.flowbitai.com (production) | `c4102835` (5 Dec 13:08) | 4 Dec + the rectangular new core of 5 Dec; NOT the FG07538 markup rules |

## 4 Dec 2026
- **New core when none exists** (ring core): `Core IDxODxH (GRADE)`, SFG, CRGO laminations split at 50 mm by weight, LT core
  insulation; made after the plan's gate, its own BOM, the coil row names it.
- **The finished Item must fit the design** (model, ratio, class, burden) - in `mv_bom_build` (stops the build) and
  `mv_item_spec` (one fitting Item: the note is switched to it; none or several: "Item Not Created / Not Found", nothing
  written).

## 5 Dec 2026
- **Rectangular new core** (DN-AGT-2026-00153, `(80x85)x(124x129)x95 M4`): named `Rect Core (AxB)x(CxD)xH (GRADE)` as the LT
  build names it, with the rectangular insulation.
- From the user's marked-up BOMs of **FG07538** (NE22KVCTA195H 100-200/5-5A 7.5-7.5VA CL0.2/5P10):
  - **FG sleeves:** Red + White on EVERY coil BOM (the sleeve logic's own length), Black stays on ASSY.
  - **Cello tape 24 mm (RMIM-096):** on every coil BOM at the ASSY quantity; stays on ASSY too.
  - **PRIMARY:** solder wire RMS-012, 0.020 kg.
  - **FG, model NE22KVCTA195H:** washer RMMB-090 6 -> 4.
  - **Core BOM of an existing core:** its laminations + **core cap** (rectangular: first Core Cap Chart size above the stack
    (C - A) / 2, qty ((C + D) x 4) / 500 rounded up) + **core insulation** (pink tape on the corners, cotton + polyester on
    the surface). A new default core BOM is made when no active one says that; a bought (nano) core is left alone.
  - **Insulation layers:** core ONE layer (core BOM), coil ONE layer (cotton + polyester on each coil BOM, as before).

New rule values (`sleeve_coil`, `cello_on_coils`, `primary_solder_kg`, `fg_qty_set`, `core_bom_cap_insulation`,
`core_insulation_layers`) sit in the script's `R` table and can be overridden from Design Note Settings > `mv_bom_rules`.

Known: RMIM-089 (pink tape) is kept in Nos with no Meter conversion, so its metres are booked 1 : 1 as Nos.

## 5-8 Dec 2026 - MV work orders (`mv_work_orders`, Sales Order button "MV Work Orders")
| File | Change | From -> to (sha1, first 8) |
|---|---|---|
| `2026-12-08/2026-12-08_mv_work_orders.patch` | 5 + 8 Dec, one patch | `589f07f8` (rev6.3, production since 2 Dec) -> `9a6a669d` |
| `2026-12-08/wo_mv_assembly_switch.client_script.js` | 8 Dec, NEW Client Script | Work Order "Work Order - MV Assembly In-house / Outdoor" |

Apply: `git apply 2026-12-08/2026-12-08_mv_work_orders.patch` on production's `589f07f8` copy gives `9a6a669d` exactly.

| Site | mv_work_orders | Client Script |
|---|---|---|
| newtektest.flowbitai.com | `9a6a669d` | installed |
| newtek.flowbitai.com (production) | `589f07f8` (rev6.3) | not installed |

- **Lots** (as "Sales Order Auto Production" splits MV): 9 up to 11 kV, 6 above (`mv_split_kv`); one FG work order and its own
  core / coil / primary / assembly set per lot; FG work orders already there are the lots.
- **Routing by kV:** up to 11 kV RJ Enterprises (S0709), 22 / 33 kV Dreamtek Electrical (S0706) (`mv_route_kv`); a lot goes
  in-house when the job worker's pending AS- assemblies + the lot pass its maximum (`mv_job_worker_max`, PLACEHOLDERS 200 / 120).
- **Each order 70 / 30** (`mv_outdoor_share`): a line of 2+ lots sends a lot outdoors only while the line's outdoor quantity
  stays within 70 % (whole lots: 20 at 11 kV = 9 out, 9 in, 2 out). A one-lot line follows this month's share of its kV group.
- **The lot's Subcontracting Order on its FG work order** (`custom_subcontracting_order`, and `subcontracting_order` where the
  site has it - production does not). A PO left a draft (no rate) gets its SCO on the next run, finished with the design's
  assembly BOM, Sales Order, customer and warehouses (the Subcontracting BOM may still name an older BOM).
- **Move one lot's assembly** (Assembly menu on the FG work order, action `switch`): in-house = SCO cancelled (draft
  deleted) + its PO cancelled + WA- drafted; outdoors = WA- cancelled (draft deleted) + PO + SCO made and linked. The FG work
  order, cores, coils and primary stay. Refused once parts went to the job worker or the WA- has material / output.
  An SCO cancelled by hand shows as CHECK; Move in-house then cancels its open PO.

## 9 Dec 2026 - MV BOM build: 6.6 kV hardware, bought NANO core; MV design reader: block one row lower
Case: Brite Engineering CPR-AGT-2026-00037, DN-AGT-2026-00014 (FG07350, NE6.6KVCTBC165H 200/1-1-1A 15-15VA CL0.2S/5P20/PS)
and DN-AGT-2026-00015 (FG07347, 630/1-1-1A).

| File | Change | From -> to (sha1, first 8, LF) |
|---|---|---|
| `2026-12-09/2026-12-09_mv_bom_build.patch` | Server Script `mv_bom_build` | `4e0c18ec` (test + production since 5 Dec 15:37) -> `b7cc93bb` |
| `2026-12-09/2026-12-09_design_note_form_mv_reader.patch` | Client Script `Design Note - Form` (MV reader `dn_mvct_read`) | `f00ee5c7` (test before) -> `594d9169` |

Apply: `git apply 2026-12-09/<patch>` on the "from" copy gives the "to" copy exactly.

| Site | mv_bom_build | Design Note - Form (reader) |
|---|---|---|
| newtektest.flowbitai.com | `b7cc93bb` (9 Dec 12:10) | installed 9 Dec 10:35 |
| newtek.flowbitai.com (production) | same three edits, anchored (9 Dec 11:16, 11:23, 12:12) | NOT installed - needs a System Manager (administrator package `production-2026-12-09-mv-shifted-block`) |

### mv_bom_build
- **6.6 kV hardware:** a 6.6 kV model with no hardware list of its own takes the 11 kV list of the same frame
  (`NE6.6KV...` -> `NE11KV...`; NE6.6KVCTBC165H -> NE11KVCTBC165H). User: "same hardware".
- **NANO core = bought:** a design core of material NANO that no Item has is no longer made from
  "CRGO Lamination ... - NANO". It becomes a NEW bought core: Raw Material Item (Design Note Settings `nano_item_group`,
  `hsn_nano` 85043100, `nano_item_tax_template` GST 18% - NE, `nano_item_category`), **no BOM, no laminations, no core
  work order**; the coil BOM takes it as a plain row. The plan notes `NEW NANO CORE (bought)`.
- **The bought core's Item code:** on production a Raw Material Item gets its code from the naming series (RM00...), not
  its name - the coil row now takes the code the insert gave (or the existing Item of that exact name). Before this fix
  Create stopped with "COIL 1 BOM: Rect Core (80x85)x(114x119)x30 (NANO) cannot be booked in Nos".

### Design Note - Form, MV reader
- **A core block one row lower:** on the workbook's Design Note tab the PS block had its ID1 / ID2 / OD1 ... headings on
  the "CORE SIZE" row, the core sizes on "COIL SIZE" and the coil on "COIL SIZE ... ACTUAL", so the PS core was dropped
  (2 of 3 cores read). Such a block is now read one row down, with a warning. A normal sheet reads as before.
- Until production has it, pressing "1. Read Design File" there drops the PS core again; DN-AGT-2026-00014 / 00015 were
  given their 3 cores from the fixed reader by hand (9 Dec 11:12 and again 12:07).

Also seen: DN-AGT-2026-00015's workbook names the model NE11KVCTBC165H (MVCT!A2) for a 6.6 kV CT - corrected on the note.

## 14 Dec 2026 - quotation Items named without "CL"; an old coil's core of another size
Cases: Bush CPR-AGT-2026-00294 (DN-AGT-2026-00306 FG08230, DN-AGT-2026-00604 FG08138) and Power Control
CPR-AGT-2026-00366 (DN-AGT-2026-00522, F3CN225H-073 NE33KVCTB225H 100/5-5A 10-10VA CL0.5/5P10).

| File | Change | From -> to (sha1, first 8, LF) |
|---|---|---|
| `2026-12-14/2026-12-14_mv_item_spec_class_without_cl.patch` | Server Script `mv_item_spec` | `1e9296f0` (since 5 Dec 15:37) -> `9453fcd2` |
| `2026-12-14/2026-12-14_mv_bom_build_1_class_without_cl.patch` | Server Script `mv_bom_build` | `b7cc93bb` (9 Dec) -> `280873ba` |
| `2026-12-14/2026-12-14_mv_bom_build_2_old_coil_core.patch` | Server Script `mv_bom_build`, after patch 1 | `280873ba` -> `b37e0c67` |

Apply: `git apply` in that order on the "from" copy gives the "to" copy exactly (checked).

| Site | mv_item_spec | mv_bom_build |
|---|---|---|
| newtektest.flowbitai.com | `9453fcd2` (14 Dec 09:26) | `b37e0c67` (14 Dec 12:24) |
| newtek.flowbitai.com (production) | `9453fcd2` (14 Dec 09:52) | `b37e0c67` (14 Dec 12:26) |

### A class written without "CL" (both scripts)
- The quotation Items are named like `NE11KVCTA148HC 150-300/1-1A 10-10VA 0.5/5P10` - no `CL` before the class. The
  name reader (`tokens` in `mv_item_spec`, `name_tokens` in `mv_bom_build`) took a class only from a `CL...` word, so such
  an Item had no class, never "fitted" its design, never got its MV cores, and "2. Create MV BOM" stopped with
  "... has no MVCT cores (section MVCT Design). Read the design file first".
- Now a word with `/` whose every piece is a class (digit first, or PS / PX: `0.5/5P10`, `0.2S/5P20`, `1.0/PS`) is the
  class too. `CL...` names read exactly as before; a PT ratio (`11KV/V3/110/V3`) is not taken as a class.
- Tried on test with FG07180 (`... 0.5/5P10`): 2 MV cores + detail written, the build plan went through.

### An old coil BOM's core of another size (`mv_bom_build`)
- When the Item already had a coil BOM, its rows other than the design's cores, copper and wrapping were "kept" on coil 1.
  An old core was recognised only by the design's exact size, so F3CN225H-073's old metering core
  `Rect Core (110x110)x(164x164)x35 (HP90)` (BOM-CO3CN225H-073-003) went onto the new coil 1 beside the design's
  `(110x110)x(166x166)x35 (HP90)` - two cores on the metering coil (BOM-CO3CN225H-073-1-001).
- Now an old coil row that is a core (`Rect Core` / `Round Core` / `Core ...`) and not one of the design's cores is left
  off, with the note "Old coil core ... is not a core of this design - left off the coil"; every core the design names is
  on its coil (the single-coil path also adds a core found outside the old coil).
- Tried on test with F3CN225H-073 and the same old coil BOM: coil 1 = the 166x166 HP90 core only.
- Production data: BOM-CO3CN225H-073-1-002 (coil 1, one core) -> BOM-AS-F3CN225H-073-005 -> BOM-F3CN225H-073-007 (default,
  on DN-AGT-2026-00522); -1-001, AS-004 and FG-006 set inactive. (The BOM Update Tool is not open to the technical login.)

## 16 Dec 2026 - Create MV BOM also makes the SC- service Item + the Subcontracting BOM
Case: SO-AGT-26-00314 (7 x 33 kV lines) booked every assembly in-house - its AS- Items, made 14 Dec, had no Subcontracting
BOM, so `mv_work_orders` could not route a lot outdoors. User: an MVCT needs 4 Items - FG, assembly (AS-), service (SC-)
and coil - and the Subcontracting BOM links the assembly Item with the service Item under it.

| File | Change | From -> to (sha1, first 8, LF) |
|---|---|---|
| `2026-12-16/2026-12-16_mv_bom_build_sc_item_sb.patch` | Server Script `mv_bom_build` | `b37e0c67` (test + production since 14 Dec) -> `36904ca4` |

- After the ASSY BOM, when the assembly Item has no active Subcontracting BOM: the service Item `SC-<FG>` (made when missing,
  named `<FG name>-SC`, Services, not a stock Item, HSN 85043300, GST 18% - NE, expense account Purchase - Jobwork - NE,
  `insert(set_name=...)` so the site's "SC" naming rule does not renumber it), the AS- Item ticked "Is Subcontracted Item",
  and a Subcontracting BOM: finished good = AS-, its ASSY BOM, service Item SC-<FG>, factor 1. The plan lists it; the
  response carries `subcontracting`. Switch: `sc_make` in the `R` table (Design Note Settings > `mv_bom_rules`).
- Installed: test 16 Dec 10:18, production 16 Dec.

## 17 Dec 2026 - multi-ratio VA fit; Core Job Card specification of MV cores; "MV CORE" title
| File | Change | From -> to (sha1, first 8, LF) |
|---|---|---|
| `2026-12-17/2026-12-17_mv_bom_build_1_multi_ratio_va.patch` | Server Script `mv_bom_build` (made in another session) | `36904ca4` -> `d0a83f8c` |
| `2026-12-17/2026-12-17_mv_bom_build_2_core_spec.patch` | Server Script `mv_bom_build` | `d0a83f8c` -> `633b7449` |
| `2026-12-17/2026-12-17_mv_bom_build_3_core_master.patch` | Server Script `mv_bom_build`, after patch 2 | `633b7449` -> `e3a1605b` |
| `2026-12-17/2026-12-17_core_job_card_mv_title.md` | Print Format `Core Job Card`, one line | anchored edit |

Apply: `git apply` the 16 Dec patch, then the three 17 Dec patches in order, on `b37e0c67` - gives `e3a1605b` exactly (checked).

| Site | mv_bom_build | Core Job Card "MV CORE" title |
|---|---|---|
| newtektest.flowbitai.com | `e3a1605b` (17 Dec) | installed 17 Dec |
| newtek.flowbitai.com (production) | `e3a1605b` (17 Dec) | NOT installed - Print Format needs an Administrator / System Manager (steps in the .md) |

### Multi-ratio VA (patch 1)
- A multi-ratio Item (`50-100/5-5A 15-15VA`) states its VA at the largest ratio, the workbook at the smallest tap: the design
  fits when its VA x (largest / smallest ratio) does (DN-AGT-2026-00936 / FG05044). The VA is no longer a reason to refuse
  (CPR-AGT-2026-00456): model, ratio and classes still decide.

### Core Job Card specification (patch 2)
- User: "why core specification are blank on job card" (WS-06782, Core 76x106x25 (MOH)). The Core Job Card prints STACK
  SIZE, STRIP TURNS, WEIGHT, LEAKAGE CURRENT, VOLTAGE, CORE SIZE, GRADE, STRIP SIZE from the core Item; a core made by
  "2. Create MV BOM" had none (18 of 40 MV core Items on production, all made since 4 Dec).
- Now worked out as the NSD button's `core_card` does for an LT core, every value from Design Note Settings:
  stack = (OD - ID) / 2; strip turns = stack x stacking (0.95) / strip; voltage = 4.44 x Hz (50) x T (1.5) x
  (stack x height x stacking) x test turns (10); leakage = the grade's figure per mm (`core_card_leak_grades`) x mean path;
  strip by grade (`core_card_strip_grades`: M4 0.27, MOH / HPDR / HP90 0.23); weight = the core's CRGO lamination rows.
- Written for a new core right after its Item is made, and for an existing core the build reuses - **blank fields only**,
  a value typed on the Item is kept. Plan: "Core job card figures will be written on ...".
- Production data: the 18 blank MV core Items were filled the same way on 17 Dec (WS-06782 card checked).

### Core Job Card title
- An MV core (its FG work order on workstation MVCT / MVCT 11KV / MVPT / MVPT 11KV) prints `CORE JOB CARD - MV CORE`;
  every other core keeps `CORE JOB CARD`. Checked on test: WS-06819 (MV) and WS-06954 (LT).

## Process flow document (16 Dec 2026)
- `docs/MVCT_Process_Flow_Marathi.pdf` (+ its `.html` source): the MVCT card order and warehouses, Marathi + English, for the
  shop floor - Core (Core WH -> MV), Coil (MV / Winding -> RM), Primary (RM -> MV), Assembly in-house (MV -> RM) or outdoor
  (SCO -> RM), FG (RM -> Finished Goods).
- Not in this repo (the repo is public): the 17 Dec lists that name customers, customer POs and stock entries - outdoor
  assembly list, store shortage list, job card status (English + Marathi). They are kept locally.

### MV cores in the core specification master, like LT cores (patch 3)
- User: MV cores are the same as LT cores - make the master that way. Of the 43 MV core Items on production (cores of WS-
  work orders whose FG work order is on an MV workstation) 20 had no category `Core` (so not in the core master, and the
  Item form hid their leakage / strip / turns / size / grade), 25 had no Height, 2 had no specification at all.
- `core_spec_figures` now also gives `custom_item_catagorys` = `Core` (when that Item Category exists) and `custom_height`;
  `fill_core_spec` still writes blank fields only. Checked on test: DN-AGT-2026-00307's core got category Core + height 95.
- Production data 17 Dec: all 25 Items filled (blank fields only); Rect Core (100x100)x(156x156)x35 (HP90) first needed
  a taxes row (production makes it mandatory) - given `Non-GST - NE`, as its sibling core and `sfg_tax`.
- Values the designers typed are kept: the LT master itself is mixed (M4 strip 0.23 on 620 cores, 0.27 on 599).
