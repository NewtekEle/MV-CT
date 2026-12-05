from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
NAME = "NE22KVCTA195H 100-200/5-5A 7.5-7.5VA CL0.2/5P10"
CH = colors.HexColor("#FFF2A8")
B = [
 ("FG", "BOM-FG07538-006", "FG07538", NAME, [
  ("RMCH-033","Mclube MA 2028",0.01,"Litre",""),("RMMB-076","Screw CSK M10 X 16mm",4,"Nos",""),
  ("RMPP-060","Mounting Plate MS 22KV MVCT(A) 195",1,"Nos",""),("RMMB-001","Bolt MS Hex M10 X 20mm",4,"Nos",""),
  ("RMMB-088","Spring Washer M10",4,"Nos",""),("RMMB-090","Washer MS M10 X 2 Mm",4,"Nos","CHANGED 6 -> 4"),
  ("RMBR-049","Brass Screw M5x8 (Nikel Plated)",6,"Nos",""),("RMBR-024","Brass Terminal RCCT M5x8",2,"Nos",""),
  ("RMMB-100","Screw CH M5 X8 Mm",2,"Nos",""),("RMMB-079","Screw Csk M5 X 20",1,"Nos",""),
  ("RMMB-045","Nut MS Hex M5",2,"Nos",""),("RMMB-081","Washer MS M5 Plain",3,"Nos",""),
  ("RMIM-041","Cork Sheet For NE22KVCTA195",1,"Nos",""),("RMAP-011","Acrylic Plate For 11kV MVCT(A)",1,"Nos",""),
  ("RMPM-004","Packing Box 22kV MVPT-A",1,"Nos",""),("RMCH-014","Resin Epoxy C-17",4.143,"Kg",""),
  ("RMCH-013","Hardner Epoxy K-12",4.143,"Kg",""),("RMCH-015","Plasticizer K-14",0.829,"Kg",""),
  ("RMCH-026","Accelerator K-13",0.041,"Nos",""),("RMCH-041","SILICA",14.916,"Kg",""),
  ("RMCH-025","Pigment Epoxy Red",0.099,"Kg",""),("RMBR-036","Washer Brass M5x1.0 (Nikel Plated)",12,"Nos",""),
  ("AS-FG07538","ASSY "+NAME,1,"Nos","")]),
 ("ASSY", "BOM-AS-FG07538-006", "AS-FG07538", "ASSY "+NAME, [
  ("RMPP-073","CT Mounting Bracket 33KV CT(B125X125)",1,"Nos",""),("RMIM-045","NO-Max Paper (7mil)",0.015,"Kg",""),
  ("RMCH-016","Adhesive Gum",0.01,"Kg",""),("RMIM-047","NO-Max Paper Bracket For 33KV MVCTB(125x125)",1,"Nos",""),
  ("RMIM-039","Press Board Sheet Bracket For 33KV MVCTB(125x125)",1,"Nos",""),("RMIM-072","Kraft Paper Roll 25mm (Brown Color)",0.04,"Kg",""),
  ("RMBR-022","Brass Terminal M5x18 MVCT/PT (Secondary)",6,"Nos",""),("RMS-012","Solder Wire 22 SWG (60/40 Tin/Lead)",0.006,"Kg",""),
  ("RMIM-082","Polyester Film 2 Mil X 20mm",0.01,"Kg",""),("RMIM-096","Cello Tape 24mm",0.0534,"Nos","stays on ASSY"),
  ("RMIM-009","FG Sleeve 3mm (Black)",0.32,"Meter","BLACK STAYS ON ASSY"),
  ("RMPM-070","PU Foam Sheet 6mm",0.3333,"SHEET",""),
  ("CO07538-1","COIL 1 (METERING) "+NAME,1,"Nos",""),("CO07538-2","COIL 2 (PROTECTION) "+NAME,1,"Nos",""),
  ("PR-FG07538","PRIMARY "+NAME,1,"Nos","")],
  "Black sleeve stays on ASSY. Red (RMIM-010) and White (RM00868) are on each coil."),
 ("PRIMARY", "BOM-PR-FG07538-002", "PR-FG07538", "PRIMARY "+NAME, [
  ("RMCT-003","Copper Terminal MVCT 65x25x25 (32C)",2,"Nos",""),("RMCS-005","Copper Strip 20x1.5Mm (BCS)",1.581,"Kg",""),
  ("RMMB-035","Bolt MS Hex M8X12",2,"Nos",""),("RMIM-091","Cotton Super Fine Tapes (30 Mtr)",7.516,"Meter",""),
  ("RMIM-082","Polyester Film 2 Mil X 20mm",0.0096,"Kg",""),("RM00552","MS PLATE (44X20X3)",2,"Nos",""),
  ("RMS-012","Solder Wire 22 SWG (60/40 Tin/Lead)",0.02,"Kg","ADDED (0.020 = 20 g)")]),
 ("COIL 1", "BOM-CO07538-1-003", "CO07538-1", "COIL 1 (METERING) "+NAME, [
  ("RECT CORE (110X110)X(155X155)X30(NANO)","RECT CORE (110X110)X(155X155)X30(NANO)",1,"Nos",""),
  ("RMCW-015","Copper Wire S.E. 22 SWG",0.208,"Kg",""),("RMCW-017","Copper Wire S.E. 23 SWG",0.076,"Kg",""),
  ("RMIM-091","Cotton Super Fine Tapes (30 Mtr)",3.092,"Meter",""),("RMIM-082","Polyester Film 2 Mil X 20mm",0.0039,"Kg",""),
  ("RMIM-096","Cello Tape 24mm",0.0534,"Nos","ADDED (same as ASSY)"),("RMIM-010","FG Sleeve 3mm (Red)",0.285,"Meter","Red on each coil"),
  ("RM00868","FG Sleeve 3mm (White)",0.285,"Meter","White on each coil")]),
 ("COIL 2", "BOM-CO07538-2-004", "CO07538-2", "COIL 2 (PROTECTION) "+NAME, [
  ("Rect Core (110x110)x(144x144)x35 (M4)","Rect Core (110x110)x(144x144)x35 (M4)",1,"Nos","on core BOM -003"),
  ("RMCW-008","Copper Wire S.E. 17 SWG",0.415,"Kg",""),("RMIM-091","Cotton Super Fine Tapes (30 Mtr)",2.935,"Meter",""),
  ("RMIM-082","Polyester Film 2 Mil X 20mm",0.0037,"Kg",""),
  ("RMIM-096","Cello Tape 24mm",0.0534,"Nos","ADDED (same as ASSY)"),("RMIM-010","FG Sleeve 3mm (Red)",0.285,"Meter","Red on each coil"),
  ("RM00868","FG Sleeve 3mm (White)",0.285,"Meter","White on each coil")]),
 ("CORE (coil 2)", "BOM-Rect Core (110x110)x(144x144)x35 (M4)-003", "Rect Core (110x110)x(144x144)x35 (M4)", "Rect Core (110x110)x(144x144)x35 (M4) - new default core BOM, used by COIL 2", [
  ("RMCRGOM4-011","CRGO Lamination 35 Mm - M4",2.246,"Kg",""),
  ("RMCC-012","Core Cap 18.5 Mm",3,"Nos","ADDED: stack (144-110)/2 = 17 -> 18.5 cap; (144+144)x4/500 = 2.3 -> 3"),
  ("RMIM-089","Cotton Adhesive Tape(Pink Tape)18mm",0.42,"Nos","ADDED: corners 4 x 1 x 2 x (17+35), 1 layer = 0.42 m"),
  ("RMIM-091","Cotton Super Fine Tapes (30 Mtr)",2.94,"Meter","ADDED: core surface 52,832 mm2 / 18 mm, 1 layer"),
  ("RMIM-086","Polyester Film 3 Mil (14mm)",0.0056,"Kg","ADDED: core surface / 14 mm, 1 layer, in kg")],
  "Coil 1's core RECT CORE (110X110)X(155X155)X30(NANO) is a bought nano core: it has no BOM. Pink tape RMIM-089 is kept in Nos with no Meter conversion, so 0.42 m is booked as 0.42 Nos. Insulation: core ONE layer (core BOM), coil ONE layer (cotton + polyester on each COIL BOM)."),
]
ss = getSampleStyleSheet(); small = ss["BodyText"].clone("s"); small.fontSize = 8; small.leading = 9.5
doc = SimpleDocTemplate("FG07538_MV_BOM_FINAL.pdf", pagesize=A4, leftMargin=28, rightMargin=28, topMargin=28, bottomMargin=28)
el = [Paragraph("MV CT BOM for checking - FG07538 " + NAME, ss["Title"]),
      Paragraph("newtektest, rebuilt 5 Dec 2026 (final: markups + core cap and insulation) from DN-2026-00228 after the hand-marked changes. Yellow rows = changed.", ss["BodyText"]), Spacer(1, 8)]
for b in B:
    lv, bom, item, nm, rows = b[:5]
    el.append(Paragraph("<b>%s</b> - %s - %s" % (lv, bom, item), ss["Heading3"]))
    el.append(Paragraph(nm, small))
    data = [["#", "Item Code", "Item Name", "Qty", "UOM", "Change"]]
    for i, r in enumerate(rows, 1):
        data.append([i, Paragraph(r[0], small), Paragraph(r[1], small), ("%g" % r[2]), r[3], Paragraph(r[4], small)])
    t = Table(data, colWidths=[18, 110, 220, 50, 40, 100], repeatRows=1)
    st = [("GRID", (0,0), (-1,-1), 0.4, colors.grey), ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DDDDDD")),
          ("FONTSIZE", (0,0), (-1,-1), 8), ("VALIGN", (0,0), (-1,-1), "MIDDLE"), ("ALIGN", (3,1), (3,-1), "RIGHT")]
    for i, r in enumerate(rows, 1):
        if r[4] and r[4] != "stays on ASSY":
            st.append(("BACKGROUND", (0,i), (-1,i), CH))
    t.setStyle(TableStyle(st)); el.append(t)
    if len(b) > 5:
        el.append(Spacer(1, 3)); el.append(Paragraph("<i>%s</i>" % b[5], small))
    el.append(Spacer(1, 10))
doc.build(el)
print("ok")
