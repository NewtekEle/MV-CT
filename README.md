# MV-CT — MVCT BOM build changes of 4 and 5 Dec 2026 (ERPNext)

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
