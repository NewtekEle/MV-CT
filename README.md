# MV-CT — MVCT BOM build (4-5 Dec 2026) and MV work orders (5-8 Dec 2026) changes (ERPNext)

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
