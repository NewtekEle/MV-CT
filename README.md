# MV-CT — MVCT BOM build (ERPNext)

Code for the MV current transformer (HT CT) BOM build on the Newtek ERPNext site: the Server Script `mv_bom_build`
(Design Note button "2. Create MV BOM") and `mv_item_spec` (Design Note After Save, writes the MVCT attributes to the
finished Item). Levels: CORE -> COIL (one per core) -> PRIMARY -> ASSY -> FG.

| Path | What it is |
|---|---|
| `site_install/mv_bom_build.server_script.py` | The build, as it runs on the test site (newtektest.flowbitai.com), sha1 `37ddf329` |
| `site_install/mv_item_spec.server_script.py` | Writes the design's MVCT rows to the finished Item; the Item must fit the design (4 Dec 2026) |
| `deploy/newtektest-2026-12-04-mv-new-core-item-check/` | Anchored edits that add the "finished Item must be the design" check to `mv_item_spec` |
| `deploy/newtektest-2026-12-05-mv-bom-markup/` | FG07538 check BOM (`FG07538_MV_BOM_FINAL.pdf`) and the script that printed it |

## Changes of 4 Dec 2026 (test, then production)
- A core with no Item of its size and grade is made as the LT build makes it: `Core IDxODxH (GRADE)`, SFG, CRGO
  laminations split at 50 mm by weight, LT core insulation.
- The finished Item must fit the design (model, ratio, class, burden); with one fitting Item the note is switched to
  it, else "Item Not Created / Not Found" and nothing is written.

## Changes of 5 Dec 2026 (test only - production not changed)
From the user's marked-up BOMs of FG07538 (NE22KVCTA195H 100-200/5-5A 7.5-7.5VA CL0.2/5P10):
- **FG sleeves:** Red + White on EVERY coil BOM (at the sleeve logic's own length); Black stays on ASSY.
  Rule `sleeve_coil = {"red": "each", "white": "each", "black": "assy"}`.
- **Cello tape 24 mm (RMIM-096):** on every coil BOM at the ASSY's quantity; it stays on ASSY too.
- **PRIMARY:** solder wire RMS-012, 0.020 kg (`primary_solder_kg`).
- **FG, model NE22KVCTA195H:** washer RMMB-090 6 -> 4 (`fg_qty_set`).
- **Core BOM of an existing core:** its laminations + core cap (rectangular core: first Core Cap Chart size above the
  stack (C - A) / 2, qty ((C + D) x 4) / 500 rounded up) + core insulation by the LT rules (pink tape on the corners,
  cotton + polyester on the surface). A new default core BOM is made when no active one says that; a bought core
  (nano, no BOM) is left as it is.
- **Insulation layers:** core ONE layer (core BOM, `core_insulation_layers = 1`), coil ONE layer (cotton + polyester
  on each coil BOM, as before).

Every rule value above sits in the script's `R` table and can be overridden from Design Note Settings > `mv_bom_rules`
(JSON). Result on test for FG07538: BOM-FG07538-006, BOM-AS-FG07538-006, BOM-CO07538-1-003, BOM-CO07538-2-004,
BOM-PR-FG07538-002, BOM-Rect Core (110x110)x(144x144)x35 (M4)-003.

Known: RMIM-089 (pink tape) is kept in Nos with no Meter conversion, so its metres are booked 1 : 1 as Nos.
