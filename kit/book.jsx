// Lays out the 12-page book from out/book.json. Everything it makes stays live in InDesign: text, styles, swatches and charts.
var ROOT = arguments[0];
(function () {
var P = app.scriptPreferences, old = [P.userInteractionLevel, P.measurementUnit, P.enableRedraw], d = null;
try {
P.userInteractionLevel = UserInteractionLevels.NEVER_INTERACT;
P.measurementUnit = MeasurementUnits.MILLIMETERS;
var out = Folder(ROOT), i, x, y, g;
for (i = 0; i < app.documents.length; i++) if (app.documents[i].saved && app.documents[i].fullName.fsName == File(out + "/report.indd").fsName) throw new Error("report.indd is open. Save your changes and close it first.");
var f = File(out + "/book.json"); f.encoding = "UTF-8"; f.open("r"); var B = eval("(" + f.read() + ")"); f.close();
var N = B.content, W = "white";

// The base file names the four fonts. InDesign only finds "Document fonts" after the file is saved beside that folder and opened again.
var target = File(out + "/building.indd");
d = app.open(File(out + "/base.idml"), true); d.save(target); d.close(SaveOptions.NO); d = null; d = app.open(target);
P.enableRedraw = false;

// ---- page, grid, swatches, layers, styles
with (d.documentPreferences) { pageWidth = 210; pageHeight = 297; facingPages = true; pagesPerDocument = 12; documentBleedUniformSize = true; documentBleedTopOffset = 3; intent = DocumentIntentOptions.PRINT_INTENT; }
with (d.viewPreferences) { horizontalMeasurementUnits = MeasurementUnits.MILLIMETERS; verticalMeasurementUnits = MeasurementUnits.MILLIMETERS; rulerOrigin = RulerOrigin.SPREAD_ORIGIN; }
d.gridPreferences.baselineDivision = "13.5pt"; d.gridPreferences.baselineStart = "18mm";
function margins(p) { with (p.marginPreferences) { top = 18; bottom = 22; left = 20; right = 16; columnCount = 12; columnGutter = 4; } }
for (i = 0; i < d.masterSpreads[0].pages.length; i++) margins(d.masterSpreads[0].pages[i]);
for (i = 0; i < d.pages.length; i++) margins(d.pages[i]);
var C = {}, none = d.swatches.itemByName("None");
for (var c in B.colours) C[c] = d.colors.add({ name: "Book " + c, model: ColorModel.PROCESS, space: ColorSpace.RGB, colorValue: B.colours[c] });
var L = { image: d.layers[0] }; L.image.name = "Images"; L.chart = d.layers.add({ name: "Charts" }); L.text = d.layers.add({ name: "Text" });
var DISPLAY = "Bodoni Moda\tItalic", REG = "Schibsted Grotesk\tRegular", MED = "Schibsted Grotesk Medium\tRegular", SEMI = "Schibsted Grotesk SemiBold\tRegular";
function style(name, font, size, lead, colour, track, grid) {
  var s = d.paragraphStyles.add({ name: name }); s.appliedFont = font; s.pointSize = size + "pt"; s.leading = lead + "pt"; s.fillColor = C[colour]; s.tracking = track || 0;
  s.hyphenation = false; s.justification = Justification.LEFT_ALIGN; s.kerningMethod = "Optical"; if (grid) s.gridAlignment = GridAlignment.ALIGN_BASELINE; return s;
}
style("Cover title", DISPLAY, 104, 88, "ink", -20);
style("Opener title", DISPLAY, 92, 84, W, -20);
style("Page title", DISPLAY, 46, 46, "ink", -10);
style("Number", DISPLAY, 50, 50, "ink", -10);
style("Giant number", DISPLAY, 120, 100, W, -20);
style("Contents entry", DISPLAY, 27, 30, "ink");
style("Lead", MED, 14, 19, "ink");
style("Body", REG, 9.6, 13.5, "ink", 0, true).spaceAfter = "13.5pt";
style("Caption", REG, 8.4, 11.5, "muted");
style("Label", SEMI, 9.6, 13.5, "ink");
style("Chart label", MED, 8.4, 11, "ink");
style("Folio", SEMI, 8.4, 11, "ink");
d.pages[0].textFrames.everyItem().remove();
for (i = d.paragraphStyles.length - 1; i >= 0; i--) if (/^base /.test(d.paragraphStyles[i].name)) d.paragraphStyles[i].remove();

// ---- drawing helpers, all in millimetres from the left edge of the spread
var frames = [], RIGHT = Justification.RIGHT_ALIGN, MID = Justification.CENTER_ALIGN;
function text(p, x, y, w, h, s, st, colour, align) {
  var t = d.pages[p - 1].textFrames.add(L.text, undefined, undefined, { geometricBounds: [y, x, y + h, x + w] }); t.contents = s.replace(/\n/g, "\r");
  var all = t.parentStory.paragraphs.everyItem(); all.appliedParagraphStyle = d.paragraphStyles.itemByName(st); all.clearOverrides();
  if (colour) t.parentStory.fillColor = C[colour]; if (align) t.parentStory.justification = align; frames.push(t); return t;
}
function box(p, x, y, w, h, colour, layer) { var r = d.pages[p - 1].rectangles.add(layer || L.chart, undefined, undefined, { geometricBounds: [y, x, y + h, x + w], strokeWeight: 0 }); r.strokeColor = none; r.fillColor = colour ? C[colour] : none; return r; }
function line(p, x1, y1, x2, y2, colour, w) { var l = d.pages[p - 1].graphicLines.add(L.chart); l.paths[0].entirePath = [[x1, y1], [x2, y2]]; l.strokeColor = C[colour]; l.strokeWeight = w + "pt"; return l; }
function dot(p, x, y, r, colour) { var o = d.pages[p - 1].ovals.add(L.chart, undefined, undefined, { geometricBounds: [y - r, x - r, y + r, x + r], strokeWeight: 0 }); o.strokeColor = none; o.fillColor = C[colour]; return o; }
function image(p, x, y, w, h, n) { var r = box(p, x, y, w, h, null, L.image); r.place(File(out + "/Links/" + n + ".jpg")); r.fit(FitOptions.FILL_PROPORTIONALLY); r.fit(FitOptions.CENTER_CONTENT); }
function ground(p, x, w, colour) { box(p, x, -3, w, 303, colour, L.image); }
var quiet = {}; for (i = 0; i < 6; i++) quiet[B.quiet[i]] = true;
var days = B.days, n = days.length;

// ---- 1 cover: one line per active day, hung from the top edge
ground(1, -3, 216, "paper"); g = [];
function drop(v) { return v > 0 ? 8 + Math.pow(v / B.peak, .62) * 180 : 0; }
for (i = 0; i < n; i++) if (days[i][2] > 0) { x = (i + .5) * 210 / n; g.push(line(1, x, -3, x, drop(days[i][2]), quiet[days[i][0]] ? "accent" : "primary", 1.15)); }
d.pages[0].groups.add(g, L.chart).name = "Lines";
if (B.gap >= 7) { // the label sits in the longest gap, below any line it would touch
  x = Math.min(B.gap_start * 210 / n + 1.5, 180); y = 90;
  for (i = 0; i < n; i++) { var lx = (i + .5) * 210 / n; if (lx > x - 1 && lx < x + 26) y = Math.max(y, drop(days[i][2]) + 4); }
  text(1, x, Math.min(y, 172), 28, 14, N.gap_label, "Label", "accent");
}
text(1, 14, 188, 190, 88, N.title, "Cover title");
text(1, 16, 277, 110, 6, N.publisher, "Folio"); text(1, 130, 277, 64, 6, N.kind, "Folio", null, RIGHT);

// ---- 2-3 contents
image(2, -3, -3, 213, 303, "contents"); ground(3, 210, 213, "paper");
text(3, 230, 16, 174, 24, N.contents_title, "Page title");
for (i = 0; i <= N.contents.length; i++) {
  y = 78 + i * 27; line(3, 230, y, 404, y, "ink", .5); if (i == N.contents.length) break;
  text(3, 230, y + 6, 145, 14, N.contents[i][0], "Contents entry"); text(3, 376, y + 6, 28, 14, N.contents[i][1], "Contents entry", "accent", RIGHT);
}
text(3, 230, 214, 118, 56, N.about, "Lead");

// ---- 4-5 opener
image(4, -3, -3, 426, 303, "opener");
text(4, 16, 196, 190, 70, N.opener_title, "Opener title"); text(5, 278.4, 203, 110, 30, N.opener_text, "Lead", W);

// ---- 6-7 the finding, and the months
ground(6, -3, 213, W); ground(7, 210, 213, "paper");
text(6, 16, 16, 170, 40, N.finding_title, "Page title"); text(6, 75.3, 78, 114.7, 96, N.finding_text, "Body");
for (i = 0; i < 3; i++) { y = 182 + i * 29; line(6, 16, y, 190, y, "ink", .5); text(6, 16, y + 4, 102, 20, N.numbers[i][0], "Number", i == 2 ? "accent" : "primary"); text(6, 119.8, y + 9, 70, 12, N.numbers[i][1], "Label"); }
var most = 0, bw = 11, gap = (174 - 12 * bw) / 11; for (i = 0; i < 12; i++) most = Math.max(most, B.months[i]);
for (i = 0; i < 12; i++) {
  x = 230 + i * (bw + gap); var bh = Math.max(B.months[i] / most * 224, .6) + 3;
  box(7, x, -3, bw, bh, quiet[i] ? "accent" : "primary");
  text(7, x - 3, bh - 1, bw + 6, 5, B.month_labels[i], "Chart label", null, MID); text(7, x - 3, 247, bw + 6, 5, B.month_names[i], "Chart label", "muted", MID);
}
text(7, 230, 257, 174, 6, N.chart_label, "Label");

// ---- 8-9 every day of the year
ground(8, -3, 213, W); ground(9, 210, 213, W);
text(8, 16, 16, 184, 20, N.days_title, "Page title"); text(9, 288.7, 19, 115.3, 30, N.days_text, "Lead");
function col(day) { return day > 15 ? 235 + (day - 16) * 10.9 : 40 + (day - 1) * 10.9; }
g = [[], []];
for (i = 0; i < n; i++) {
  var v = days[i][2], right = days[i][1] > 15, inGap = B.gap >= 7 && i >= B.gap_start && i < B.gap_start + B.gap;
  var o = dot(right ? 9 : 8, col(days[i][1]), 72 + days[i][0] * 16.6, v > 0 ? .9 + Math.sqrt(v / B.peak) * 8.2 : (inGap ? .9 : .35), inGap ? "accent" : (v > 0 ? "primary" : "muted"));
  if (v > 0) { o.transparencySettings.blendingSettings.blendMode = BlendMode.MULTIPLY; o.transparencySettings.blendingSettings.opacity = 88; }
  g[right ? 1 : 0].push(o);
}
d.pages[7].groups.add(g[0], L.chart).name = "Days 1-15"; d.pages[8].groups.add(g[1], L.chart).name = "Days 16-31";
for (i = 0; i < 12; i++) text(8, 16, 70 + i * 16.6, 18, 5, B.month_names[i], "Chart label");
for (i = 1; i <= 31; i += 5) text(i > 15 ? 9 : 8, col(i) - 6, 56, 12, 5, "" + i, "Chart label", "muted", MID);

// ---- 10-11 three kinds of day
image(10, -3, -3, 213, 303, "low"); image(11, 210, -3, 213, 151.5, "mid"); image(11, 210, 148.5, 213, 151.5, "high");
var at = [[10, 16, 206], [11, 230, 74], [11, 230, 222]];
for (i = 0; i < 3; i++) { var q = at[i]; text(q[0], q[1], q[2], 92, 62, N.groups[i][0], "Giant number"); text(q[0], q[1] + 96, q[2] + 27, 80, 18, N.groups[i][1] + "\n" + N.groups[i][2], "Lead", W); }
text(10, 16, 16, 180, 20, N.groups_title, "Page title", W);

// ---- 12 back cover
ground(12, -3, 216, "accent"); text(12, 16, 16, 178, 90, N.closing, "Page title", W); text(12, 16, 246, 104, 28, N.colophon, "Caption", B.small_on_accent);

// ---- folios
var numbered = [3, 6, 7, 8, 9];
for (i = 0; i < numbered.length; i++) {
  var p = numbered[i], left = p % 2 == 0, t = text(p, left ? 16 : 374, 281, 30, 5, "0", "Folio", null, left ? null : RIGHT);
  t.characters[0].contents = SpecialCharacters.AUTO_PAGE_NUMBER; t.parentStory.fillColor = C.ink; t.parentStory.justification = left ? Justification.LEFT_ALIGN : RIGHT;
  text(p, left ? 46 : 260, 281, 114, 5, N.publisher, "Folio", null, left ? null : RIGHT);
}

// ---- measure, save, export
P.enableRedraw = true; d.recompose();
var over = [], missing = [], ppi = 9999;
function safe(s) { return s.replace(/[\\"\r\n]/g, " "); }
for (i = 0; i < frames.length; i++) if (frames[i].overflows) over.push('"page ' + frames[i].parentPage.name + ": " + safe(frames[i].contents.substr(0, 40)) + '"');
for (i = 0; i < d.fonts.length; i++) if (d.fonts[i].status != FontStatus.INSTALLED) missing.push('"' + safe(d.fonts[i].name.replace("\t", " ")) + '"');
for (i = 0; i < d.allGraphics.length; i++) ppi = Math.min(ppi, d.allGraphics[i].effectivePpi[0]);
d.save();
var E = app.pdfExportPreferences, was = [E.exportReaderSpreads, E.pageRange, E.useDocumentBleedWithPDF, E.cropMarks];
E.pageRange = PageRange.ALL_PAGES; E.exportReaderSpreads = true; E.useDocumentBleedWithPDF = false; E.cropMarks = false;
try { d.exportFile(ExportFormat.PDF_TYPE, File(out + "/building.pdf"), false); } finally { E.exportReaderSpreads = was[0]; E.pageRange = was[1]; E.useDocumentBleedWithPDF = was[2]; E.cropMarks = was[3]; }
d.exportFile(ExportFormat.INDESIGN_MARKUP, File(out + "/building.idml"));
d.close(SaveOptions.YES); d = null;
return '{"overset":[' + over.join(",") + '],"missing_fonts":[' + missing.join(",") + '],"min_ppi":' + Math.round(ppi) + "}";
} finally {
  if (d) d.close(SaveOptions.NO);
  P.userInteractionLevel = old[0]; P.measurementUnit = old[1]; P.enableRedraw = old[2];
}
})();
