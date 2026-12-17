// Phase 5: Market_Deck.pptx (19 slides, action titles). Run: node build_deck.js <deck_data.json> <out.pptx>
// Native charts for simple comparisons; analytical time-series charts (bands, small multiples) embedded as PNG from output/charts.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");
const SKILL = process.env.PPTX_SKILL_DIR;
const { applyTheme } = require(path.join(SKILL, "scripts/apply_theme.js"));

const DATA = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const OUTFILE = process.argv[3];
const CH = path.resolve(__dirname, "../../output/charts");

const THEME = {
  name: "Market Study 2026",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "191919", lt1: "FFFFFF", dk2: "14213D", lt2: "EEF2F7",
    accent1: "257DE0", accent2: "F47230", accent3: "00B894", accent4: "F2A600", accent5: "6A4CE2", accent6: "666666",
    hlink: "257DE0", folHlink: "6A4CE2",
  },
};
const HEX = THEME.colors;
const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Is today worse for sellers than 2008?";
pres.author = "Market research team";
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "DARK_TITLE",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9, fontSize: 44, bold: true, color: C.background1, valign: "bottom" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.1, w: 11.7, h: 1.6, fontSize: 20, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.6, w: 11.7, h: 1.4, fontSize: 40, bold: true, color: C.background1 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.0, w: 11.7, h: 1.0, fontSize: 18, color: C.background2 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.5, 0.6, 0.5],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 12.33, h: 1.0, fontSize: 24, bold: true, color: C.text2, valign: "top", align: "left" }, text: "" } },
    { text: { text: "Is today worse for sellers than 2008? · Market study, Dec 2026", options: { x: 0.5, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: C.accent6 } } },
  ],
  slideNumber: { x: 12.3, y: 7.05, w: 0.6, h: 0.3, fontSize: 10, color: HEX.accent6 },
});

// ---------- helpers ----------
function pngSize(file) { const b = fs.readFileSync(file); return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) }; }
function chartImg(slide, name, x, y, maxW, maxH, alt) {
  const f = path.join(CH, name + ".png");
  const s = pngSize(f);
  let w = maxW, h = (maxW * s.h) / s.w;
  if (h > maxH) { h = maxH; w = (maxH * s.w) / s.h; }
  slide.addImage({ path: f, x: x + (maxW - w) / 2, y, w, h, altText: alt || name });
}
function source(slide, text) {
  slide.addText(text, { x: 0.5, y: 6.7, w: 12.3, h: 0.3, fontSize: 10, color: C.accent6, italic: true, isTextBox: true, margin: 0 });
}
function stat(slide, x, y, w, big, label, color, size) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 1.75, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, rectRadius: 0.08 });
  slide.addText(big, { x: x + 0.2, y: y + 0.12, w: w - 0.4, h: 0.85, fontSize: size || 40, bold: true, color: color || C.accent1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
  slide.addText(label, { x: x + 0.2, y: y + 0.98, w: w - 0.4, h: 0.7, fontSize: 14, color: C.text1, isTextBox: true, margin: 0, valign: "top" });
}
const AX = { catAxisLabelColor: HEX.dk1, valAxisLabelColor: HEX.accent6, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, valGridLine: { color: "E6E6E6", size: 0.75 }, catGridLine: { style: "none" },
  dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, legendFontFace: "+mn-lt", legendFontSize: 12, titleFontFace: "+mn-lt" };
function add(master, section, title, notes) {
  const s = pres.addSlide({ masterName: master, sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  if (notes) s.addNotes(notes);
  return s;
}

// ================= SLIDES =================
pres.addSection({ title: "Answer" });
let s = add("DARK_TITLE", "Answer", "Not 2008: a buyer strike, not a seller crisis",
  "Central question: is the late-2026 market a worse seller's market than 2008 or any recorded market? Short answer: no. It is the weakest of the Redfin era (2012+), driven by missing buyers, with a fraction of 2008's inventory and distress.");
s.addText("Is today a worse seller's market than 2008? National and Southern California evidence through November 2026", { placeholder: "body" });

s = add("CONTENT", "Answer", "Record imbalance, but nowhere near 2008 on inventory, prices or distress",
  "Sources: Redfin Data Center buyers/sellers (Nov 2026, 72.61%, max of 167 monthly values since Jan 2013); C.A.R. Unsold Inventory Index (OC Aug-Oct 2026 vs worst 3-month avg 2007-07..2011-12, STL-adjusted); NY Fed CCP new foreclosures 2026Q3 vs 2009; Shiller/S&P Case-Shiller real index.");
stat(s, 0.5, 1.5, 2.9, "72.6%", "More sellers than buyers (Redfin, Nov 2026): record since 2013", HEX.accent1, 28);
stat(s, 3.6, 1.5, 2.9, "3.1 vs 17.4", "Orange County months' supply: today vs 2008", HEX.accent2, 28);
stat(s, 6.7, 1.5, 2.9, "62k vs 566k", "New foreclosures per quarter, US: today vs 2009", HEX.accent2, 28);
stat(s, 9.8, 1.5, 3.0, "−5% vs −36%", "Real price drop from peak: today vs 2006–12", HEX.accent2, 28);
s.addText([
  { text: "Verdict (pre-registered test): ", options: { bold: true } },
  { text: "Disproved, nationally and in all six SoCal counties. Today is worse than 2008 only on Redfin's sellers-vs-buyers gap, and that gap has drifted away from supply fundamentals since 2023.", options: { breakLine: true } },
  { text: "What it is: ", options: { bold: true } },
  { text: "the weakest seller's market since about 2012. Existing-home sales (3.49M SAAR in Nov) are the lowest since Jul 2010. Buyers are down about 40% vs 2017–19 while listings are flat; rate lock-in keeps supply tight.", options: { breakLine: true } },
  { text: "Outlook: ", options: { bold: true } },
  { text: "Base 50% / Bear 35% / Bull 15%. No scenario returns to 2008-style inventory or distress; the Bear risk is a job-loss shock (SoCal prices about −8% by 2028)." },
], { x: 0.5, y: 3.6, w: 12.3, h: 2.9, fontSize: 16, color: C.text1, paraSpaceAfter: 10, isTextBox: true, valign: "top" });
source(s, "Sources: Redfin, C.A.R., NY Fed, S&P CoreLogic Case-Shiller, Shiller; study calculations. Forecast = estimate.");

s = add("CONTENT", "Answer", "Pre-registered test: 0 of 4 dimensions worse in SoCal; only the Redfin gap is worse nationally",
  "Rules were written in 00_premortem.md before any analysis. The 2008 window is the WORST 3-month reading Jul 2007-Dec 2011, the toughest benchmark. The falsification clause (months' supply, DOM and distress all below 2008) is triggered, so H1 is false nationally even though mechanical scoring gives 'Partially' on the low-confidence supply-imbalance dimension.");
const dims = [
  ["Liquidity · 30%", "US 0/6 worse\nSoCal 0/3 worse", "NAR months' supply 5.0 vs 11.7; OC 3.1 vs 17.4. Sales volume is a near-tie with 2010"],
  ["Pricing power · 25%", "US 0/3 worse\nSoCal 0/2 worse", "Real YoY −1.4% vs −13.7% (Case-Shiller)"],
  ["Supply imbalance · 25%", "US: worse (low confidence, not robust)\nSoCal: not worse", "Gap 69 vs ~36 (new-home proxy) but ~70 (existing-home proxy): a tie"],
  ["Financial stress · 20%", "US 0/5 worse\nSoCal 0/2 worse", "Distressed sales 2.3% vs 40%; 90+ day delinquency 1.0% vs 4.6%"],
];
dims.forEach((d, i) => {
  const x = 0.5 + i * 3.1;
  const worse = i === 2;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.5, w: 2.9, h: 3.6, fill: { color: worse ? "FDE8E8" : HEX.lt2 }, line: { color: worse ? "FDE8E8" : HEX.lt2 }, rectRadius: 0.08 });
  s.addText(d[0], { x: x + 0.2, y: 1.65, w: 2.5, h: 0.5, fontSize: 16, bold: true, color: C.text2, isTextBox: true, margin: 0 });
  s.addText(d[1], { x: x + 0.2, y: 2.2, w: 2.5, h: 1.2, fontSize: 18, bold: true, color: worse ? C.accent2 : C.accent1, isTextBox: true, margin: 0, valign: "top" });
  s.addText(d[2], { x: x + 0.2, y: 3.5, w: 2.5, h: 1.4, fontSize: 14, color: C.text1, isTextBox: true, margin: 0, valign: "top" });
});
s.addText("Overall: US Disproved (falsification clause: months' supply, days on market and distress all below the 2008 window) · every SoCal county Disproved",
  { x: 0.5, y: 5.4, w: 12.3, h: 0.9, fontSize: 16, bold: true, color: C.text2, isTextBox: true });
source(s, "Sources: Census NRS, Zillow, S&P CoreLogic Case-Shiller, FHFA, NMDB, NY Fed, Fed Board, C.A.R., Redfin. Rules: 00_premortem.md.");

pres.addSection({ title: "The record" });


s = add("CONTENT", "The record", "Redfin's gap hit a record 72.6%; 2008 estimates range from half that level to about the same",
  "Solid blue = published Redfin (SA). Dashed = ESTIMATED backcasts: orange from Census new-home months' supply (R² 0.25), aqua from NAR existing-home months' supply (extrapolated). Dotted grey = what fundamentals imply 2013-2026: about 20%, vs 73% published.");
chartImg(s, "redfin_extended_us", 0.5, 1.35, 12.3, 5.3, "Redfin gap extended back");

s = add("CONTENT", "The record", "The record gap comes from missing buyers, not a flood of sellers",
  "Change from the Nov 2017-19 average to Nov 2026. Sellers = active listings; buyers = Redfin's estimate. US year over year, 83% of the gap's rise came from fewer buyers. Source: Redfin Data Center.");
const labels = { "United States": "United States", "Anaheim, CA metro area": "Orange County", "Los Angeles, CA metro area": "Los Angeles", "San Diego, CA metro area": "San Diego", "Riverside, CA metro area": "Inland Empire" };
const dec = DATA.dec;
s.addChart(pres.charts.BAR, [
  { name: "Sellers (active listings)", labels: dec.map(d => labels[d.geo]), values: dec.map(d => d.sellers_chg_pct) },
  { name: "Buyers (Redfin estimate)", labels: dec.map(d => labels[d.geo]), values: dec.map(d => d.buyers_chg_pct) },
], { x: 0.5, y: 1.4, w: 8.3, h: 5.2, barDir: "bar", barGrouping: "clustered", chartColors: [HEX.accent2, HEX.accent1], showLegend: true, legendPos: "b",
  showValue: true, catAxisLabelPos: "low", dataLabelPosition: "outEnd", dataLabelFormatCode: "0\"%\"", valAxisMinVal: -60, valAxisMaxVal: 10, valAxisLabelFormatCode: "0\"%\"", ...AX });
s.addText([
  { text: "US buyers −42%, sellers −4%", options: { bold: true, breakLine: true } },
  { text: "Every SoCal metro: buyers down 38–46%; listings flat to down.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "Implication: ", options: { bold: true } },
  { text: "this is a demand (affordability) problem, not forced selling. Pricing strategy matters more than volume of competition." },
], { x: 9.1, y: 1.6, w: 3.7, h: 4.6, fontSize: 16, color: C.text1, isTextBox: true, valign: "top", paraSpaceAfter: 6 });
source(s, "Source: Redfin Data Center, buyers & sellers (US SA; metros NSA). Nov 2026 vs Nov 2017–19 average.");

s = add("CONTENT", "The record", "Since 2023 the gap has run 30–40 points above what inventory supports",
  "Residual of gap ~ ln(active/pending), fit 2013-2026 (R² 0.46). CUSUM rejects stability (p<1e-20); post-2023 intercept shift +31 pts (HAC p<1e-9). Redfin also revised Nov 2025 from 37.2% to 46.4%. The published record is therefore not like-for-like with any 2008 estimate.");
const rk = Object.keys(DATA.resid);
s.addChart(pres.charts.BAR, [{ name: "Gap above/below fundamentals (pts)", labels: rk, values: rk.map(k => DATA.resid[k]) }],
  { x: 0.5, y: 1.4, w: 8.6, h: 5.2, barDir: "col", chartColors: [HEX.accent1], invertedColors: [HEX.accent2], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0", showLegend: false, valAxisTitle: "points", showValAxisTitle: true, valAxisTitleFontSize: 12, ...AX });
s.addText([
  { text: "Why it matters", options: { bold: true, breakLine: true } },
  { text: "Redfin's buyer count is a model estimate. In 2025–26 it fell much faster than pendings and inventory would imply.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "Compared model to model, today's implied gap is about 20% nationally vs about 35% in 2008. In SoCal, 2008 was 2–4× larger." },
], { x: 9.4, y: 1.6, w: 3.4, h: 4.6, fontSize: 15, color: C.text1, isTextBox: true, valign: "top" });
source(s, "Source: study regression on Redfin Data Center series, 2013-01..2026-11 (code/03_proxy_backcast.py).");

pres.addSection({ title: "Then vs now" });


s = add("CONTENT", "Then vs now", "SoCal inventory is 3–5 months today; in 2007–08 it reached 16–25 months",
  "C.A.R. Unsold Inventory Index (months' supply), STL seasonally adjusted, latest 3-month average (Aug-Oct 2026) vs worst 3-month average Jul 2007-Dec 2011. The SoCal region series starts in 2008 and so misses the 2007 peak. San Bernardino at 5.2 is its highest since 2011-07.");
const ms = DATA.ms.filter(r => r.geo !== "California" && !r.geo.startsWith("Southern"));
s.addChart(pres.charts.BAR, [
  { name: "Today (Aug–Oct 2026)", labels: ms.map(r => r.geo.replace(" County, CA", "")), values: ms.map(r => r.today_value) },
  { name: "Worst 2008 window", labels: ms.map(r => r.geo.replace(" County, CA", "")), values: ms.map(r => r.w2008_value) },
], { x: 0.5, y: 1.4, w: 12.3, h: 5.2, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent2], showValue: true, dataLabelPosition: "outEnd",
  dataLabelFormatCode: "0.0", showLegend: true, legendPos: "t", valAxisTitle: "months of supply", showValAxisTitle: true, valAxisTitleFontSize: 12, ...AX });
source(s, "Source: C.A.R. Unsold Inventory Index by county; STL seasonal adjustment by study.");

s = add("CONTENT", "Then vs now", "Real prices are down about 5% from peak; the 2006–12 bust took them down 36%",
  "Shiller long-run real index (1890+) and S&P CoreLogic Case-Shiller, CPI-deflated. Current drawdown −5.0% from May 2022; 2006-12 drawdown −35.7% (the largest since monthly data began in 1953). Nominal prices are still +2.1% YoY (Sep 2026).");
chartImg(s, "price_real_nominal_drawdown", 0.5, 1.35, 8.6, 5.3, "Real and nominal prices");
stat(s, 9.4, 1.6, 3.4, "−5.0%", "US real drawdown from May 2022 peak", HEX.accent1);
stat(s, 9.4, 3.6, 3.4, "−35.7%", "Real drawdown 2006–2012", HEX.accent2);
source(s, "Sources: S&P CoreLogic Case-Shiller via FRED; Shiller (Irrational Exuberance data, updated); BLS CPI-U.");

s = add("CONTENT", "Then vs now", "Distress is a fraction of 2008 levels: forced selling isn't driving this market",
  "NMDB 90+ day delinquency and in-foreclosure shares (FHFA/CFPB); NY Fed new foreclosures; Fed Board SFR delinquency; Cotality underwater share is a published figure quoted, not recomputed.");
const dist = [["Distressed share of sales", "40%", "2.3%"], ["90+ days delinquent", "4.6%", "1.0%"], ["New foreclosures / qtr", "566k", "62k"], ["Underwater mortgages*", "26%", "2.1%"]];
dist.forEach((d, i) => {
  const x = 0.5 + i * 3.1;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.6, w: 2.9, h: 3.9, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, rectRadius: 0.08 });
  s.addText(d[0], { x: x + 0.2, y: 1.75, w: 2.5, h: 0.6, fontSize: 16, bold: true, color: C.text2, isTextBox: true, margin: 0 });
  s.addText("2008–11 peak", { x: x + 0.2, y: 2.45, w: 2.5, h: 0.35, fontSize: 12, color: C.accent6, isTextBox: true, margin: 0 });
  s.addText(d[1], { x: x + 0.2, y: 2.8, w: 2.5, h: 0.9, fontSize: 40, bold: true, color: C.accent2, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
  s.addText("Latest", { x: x + 0.2, y: 3.85, w: 2.5, h: 0.35, fontSize: 12, color: C.accent6, isTextBox: true, margin: 0 });
  s.addText(d[2], { x: x + 0.2, y: 4.2, w: 2.5, h: 0.9, fontSize: 40, bold: true, color: C.accent1, fontFace: THEME.headFontFace, isTextBox: true, margin: 0 });
});
s.addText("California mortgage balances 90+ days delinquent: 0.65% today vs 13.2% in 2009 (NY Fed).", { x: 0.5, y: 5.75, w: 12.3, h: 0.5, fontSize: 16, color: C.text1, isTextBox: true });
source(s, "Sources: NAR RCI (quoted releases 2008–12; 2025–26), FHFA/CFPB NMDB (2026Q2), NY Fed CCP (2026Q3), *Cotality (quoted: 2009 peak vs Q2 2026).");

s = add("CONTENT", "Then vs now", "Four years after the peak, this cycle looks nothing like 2006–11 on prices, jobs or credit",
  "US metrics aligned at the CPI-deflated Case-Shiller peak: March 2006 vs May 2022. Orange = 2006 cycle, blue = 2022 cycle.");
chartImg(s, "event_study_us", 0.5, 1.3, 12.3, 5.35, "Event study");

s = add("CONTENT", "Then vs now", "Past downturns were deeper on almost every measure",
  "Values are extremes within each episode window. Real = CPI-deflated. CA = C.A.R. Sources: Freddie Mac PMMS, FHFA, Case-Shiller, Census NRS, BLS, Fed Board, C.A.R.");
const rows = [
  ["Metric", "1980–82", "1990–96 (CA)", "2006–12", "2022–26"],
  ["Peak 30-yr mortgage rate", "18.5%", "11.1%", "6.8%", "7.6%"],
  ["US real price drawdown (FHFA)", "−17.6%", "−6.9%", "−28.4%", "−1.1%"],
  ["CA real median price drawdown", "n/a", "−29.8%", "−59.2%", "−16.8%"],
  ["CA peak months' supply", "n/a", "16.3", "15.2", "3.9"],
  ["CA peak median days on market", "n/a", "87", "70", "36"],
  ["CA sales peak-to-trough", "−67%", "−48%", "−62%", "−45%"],
  ["Peak US unemployment", "10.8%", "7.8%", "10.0%", "4.5%"],
  ["Peak bank SFR delinquency", "n/a", "3.3%", "11.5%", "2.1%"],
];
s.addTable(rows.map((r, i) => r.map((c, j) => ({ text: c, options: { bold: i === 0 || j === 0, fill: { color: i === 0 ? HEX.lt2 : (j === 4 ? "EAF3FD" : HEX.lt1) }, color: HEX.dk1 } }))),
  { x: 0.5, y: 1.45, w: 12.3, colW: [4.3, 2, 2, 2, 2], fontSize: 15, rowH: 0.5, border: { type: "solid", pt: 0.75, color: "E6E6E6" }, fontFace: "Calibri" });
s.addText("Sales volume is the exception: US existing-home sales (3.49M SAAR, Nov 2026) are the lowest since Jul 2010, and the CA sales drop (−45%) rivals past busts.", { x: 0.5, y: 6.1, w: 12.3, h: 0.5, fontSize: 14, italic: true, color: C.text2, isTextBox: true });
source(s, "Source: data/derived/downturn_comparison.csv.");

s = add("CONTENT", "Then vs now", "Two in three mortgages are still locked below 5%, which keeps listings from flooding",
  "FHFA/CFPB National Mortgage Database, outstanding first liens by rate bucket. 65.6% below 5% in 2026Q2 (peak 85.5% in 2022Q1). Market rate is 7.2% (PMMS, Dec 2026). This is why sellers have not surged even though buyers vanished.");
chartImg(s, "lockin_distribution", 0.5, 1.35, 12.3, 5.3, "Lock-in distribution");

s = add("CONTENT", "Then vs now", "Seller conditions are below average, but nowhere near the 2008–09 trough",
  "Seller Advantage Index: z-score composite of supply/demand, speed/liquidity, pricing and affordability lenses, 1991-2026. Today −0.51 (17th percentile) vs −1.73 in Oct 2008. PCA and rank weights agree. The 2012+ version with Redfin components IS at its lowest. Affordability is the one lens near its worst ever (Oct 2023).");
chartImg(s, "sai_us", 0.5, 1.35, 12.3, 5.3, "SAI US");

pres.addSection({ title: "Southern California" });


s = add("CONTENT", "Southern California", "SoCal months' supply in 2026 is soft for this decade but far from the 1990s or 2007–08 gluts",
  "Annual average C.A.R. Unsold Inventory Index by county, 1990-2026 (2026 = Jan-Oct). Inland Empire is softest; coastal counties sit near 3 months.");
chartImg(s, "socal_uii_heatmap", 0.5, 1.4, 12.3, 5.2, "SoCal heat map");

s = add("CONTENT", "Southern California", "Luxury, condos and the Inland Empire are where sellers struggle most",
  "CRMLS listings via the agency IDX gateway. Closed Jul-Nov 2026; actives as of 2026-12-17. Months' supply = actives / average monthly closings. Every cell n>=10. >$3M vs <$750K ratio 1.71 (95% CI 1.62-1.80); condo vs SFR 1.39x; IE vs coast 1.29x.");
s.addChart(pres.charts.BAR, [{ name: "Months' supply", labels: ["<$750K", "$750K–1.5M", "$1.5–3M", ">$3M"], values: [4.1, 3.1, 3.7, 7.1] }],
  { x: 0.5, y: 1.4, w: 6.0, h: 5.1, barDir: "col", chartColors: [HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    showLegend: false, showTitle: true, title: "By price tier (months' supply)", titleFontSize: 14, titleColor: HEX.dk2, ...AX });
s.addChart(pres.charts.BAR, [{ name: "Months' supply", labels: ["SFR", "Condo/townhome", "Manufactured", "Multi-family"], values: [3.1, 4.4, 6.5, 7.8] }],
  { x: 6.8, y: 1.4, w: 6.0, h: 5.1, barDir: "col", chartColors: [HEX.accent3], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.0",
    showLegend: false, showTitle: true, title: "By property type (months' supply)", titleFontSize: 14, titleColor: HEX.dk2, ...AX });
source(s, "Source: CRMLS aggregates (n ≥ 10 per cell), study calculations. New construction cannot be split out (no year-built field).");

s = add("CONTENT", "Southern California", "Rancho Santa Margarita is tighter than SoCal, but sellers there are cutting prices more often",
  "RSM = ZIPs 92688 + 92679. Months' supply 2.6 vs OC 2.8 and SoCal 3.8 (ratio to SoCal 0.68, CI 0.56-0.83). 55% of actives have taken a cut (lifetime) vs 44% in OC, but the median cut is only 2.6%. 92688: 2.2 months, 100.0% of list, median $825K. 92679 (Coto de Caza, Trabuco Canyon, Dove Canyon): 3.0 months, 98.3%, $1.71M.");
stat(s, 0.5, 1.5, 3.9, "2.6 mo", "RSM months' supply (OC 2.8 · SoCal 3.8)", HEX.accent1);
stat(s, 4.7, 1.5, 3.9, "55%", "of RSM actives have cut price (OC 44%)", HEX.accent2);
stat(s, 8.9, 1.5, 3.9, "99.0%", "Sale-to-final-list price (OC 99.0%)", HEX.accent1);
s.addTable([
  [{ text: "ZIP", options: { bold: true, fill: { color: HEX.lt2 } } }, { text: "Months' supply", options: { bold: true, fill: { color: HEX.lt2 } } }, { text: "Sale-to-list", options: { bold: true, fill: { color: HEX.lt2 } } }, { text: "Median days to contract", options: { bold: true, fill: { color: HEX.lt2 } } }, { text: "Median close price", options: { bold: true, fill: { color: HEX.lt2 } } }],
  ["92688 (RSM)", "2.2", "100.0%", "22", "$825K"],
  ["92679 (Coto / Trabuco / Dove Canyon)", "3.0", "98.3%", "37", "$1.71M"],
  ["Orange County", "2.8", "99.0%", "22", "$1.20M"],
], { x: 0.5, y: 3.6, w: 12.3, colW: [4.3, 2, 2, 2, 2], fontSize: 15, rowH: 0.5, border: { type: "solid", pt: 0.75, color: "E6E6E6" }, color: HEX.dk1 });
s.addText("Play: price at or just under the latest comps from day one. RSM buyers still pay list for well-priced homes, but listings that start high get trimmed.",
  { x: 0.5, y: 5.75, w: 12.3, h: 0.8, fontSize: 15, italic: true, color: C.text2, isTextBox: true });
source(s, "Source: CRMLS aggregates via agency IDX gateway; closings Jul–Nov 2026 (n ≥ 10).");

pres.addSection({ title: "Outlook" });
s = add("CONTENT", "Outlook", "Base case: a slow, flat 2027; the real risk is a job-loss shock, not a 2008 replay",
  "Ensemble of SARIMAX, damped ETS, structural (lock-in, payment-to-income, unemployment) and historical analogs; 80% intervals from rolling-origin backtests (2016-2024 origins). Probabilities from backtest dispersion and current leading indicators (4 bearish, 1 bullish). ESTIMATES.");
s.addChart(pres.charts.DOUGHNUT, [{ name: "Probability", labels: ["Base", "Bear", "Bull"], values: [50, 35, 15] }],
  { x: 0.5, y: 1.4, w: 4.2, h: 4.8, chartColors: [HEX.accent1, HEX.accent2, HEX.accent3], showPercent: true, showLegend: true, legendPos: "b", holeSize: 55,
    dataLabelColor: "FFFFFF", dataLabelFontSize: 14, dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", legendFontSize: 13 });
const hdr = (t) => ({ text: t, options: { bold: true, fill: { color: HEX.lt2 } } });
s.addTable([
  [hdr("Base case (50%)"), hdr("2027"), hdr("2028")],
  ["US existing sales (NAR basis)", "3.68M (3.42–4.00M)", "3.82M (2.92–4.43M)"],
  ["US months' supply", "4.5 (4.0–5.3)", "4.4 (2.8–6.4)"],
  ["US median price", "$386k ($373–405k)", "$391k ($367–429k)"],
  ["30-yr mortgage rate", "7.0% (6.4–7.7)", "6.6% (5.6–7.9)"],
  ["SoCal median SFH price", "$877k ($846–923k)", "$890k ($816k–1.04M)"],
  ["SoCal months' supply", "4.2 (3.3–5.5)", "4.0 (2.2–6.2)"],
], { x: 5.0, y: 1.4, w: 7.8, colW: [3.2, 2.3, 2.3], fontSize: 14, rowH: 0.45, border: { type: "solid", pt: 0.75, color: "E6E6E6" }, color: HEX.dk1 });
s.addText([
  { text: "Watch: ", options: { bold: true } },
  { text: "PMMS below 6.5% for 4 weeks by Jun 2027 → Bull. Unemployment at or above 4.6% (3-mo avg) or a Sahm-rule trigger → Bear. New listings YoY above +5% = the lock-in is unlocking." },
], { x: 5.0, y: 4.85, w: 7.8, h: 1.4, fontSize: 14, color: C.text1, isTextBox: true, valign: "top" });
source(s, "Source: code/05_forecast.py; data/derived/forecast_scenarios.csv. Intervals = 80%. Estimates, not guarantees.");

s = add("CONTENT", "Outlook", "What to tell clients: say 'weakest since 2012', never 'worse than 2008'",
  "Full list with sources in Agent_Playbook.md. Fair Housing: describe market conditions only, never neighbourhood demographics. Use only aggregate MLS figures.");
const col = (x, title, items, color) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.45, w: 6.0, h: 5.05, fill: { color: HEX.lt2 }, line: { color: HEX.lt2 }, rectRadius: 0.08 });
  s.addText(title, { x: x + 0.25, y: 1.6, w: 5.5, h: 0.5, fontSize: 20, bold: true, color, isTextBox: true, margin: 0 });
  s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
    { x: x + 0.25, y: 2.2, w: 5.5, h: 4.2, fontSize: 17, color: C.text1, paraSpaceAfter: 8, isTextBox: true, valign: "top" });
};
col(0.5, "Safe to say", [
  "\"Redfin's gap is the widest since its data began in 2013.\"",
  "\"About 1 in 5 listings has a price cut, the most since 2012.\"",
  "\"Foreclosures are about a tenth of 2009 levels.\"",
  "\"OC has about 3 months of supply; in 2007–08 it was about 17.\"",
  "\"Buyers have the most leverage since the early 2010s.\"",
], C.accent1);
col(6.8, "Avoid", [
  "\"Worse than 2008\" / \"worst market ever\": disproved",
  "\"Prices are crashing\": real −5%, nominal still slightly up",
  "Rate or price predictions stated as fact",
  "\"Best/worst time to buy or sell\": advice language",
  "Any neighbourhood description about who lives there",
], C.accent2);
source(s, "Source: Agent_Playbook.md.");

s = add("SECTION", "Outlook", "Gaps and next steps", null);
s.addText("No Redfin data before 2013 (2008 values are estimates) · NAR 2007–11 monthly history from press releases only · SoCal distress uses state proxies · CRMLS complete only from Jul 2026 (no MLS history for 2006–12; withdrawn/expired not served) · Refresh monthly: Redfin mid-month, C.A.R. ~17th, NMDB quarterly",
  { placeholder: "body" });
s.addText("Market research only, not investment, legal or tax advice. Forecasts and pre-2013 gap values are estimates. Aggregates only (n ≥ 10); no listing-level or personal data.",
  { x: 0.8, y: 6.3, w: 11.7, h: 0.5, fontSize: 12, italic: true, color: C.background2, isTextBox: true, margin: 0 });
s.addNotes("Full gaps list: gaps.md. Post-mortem with 23 raw-file spot checks: 99_postmortem.md. Code and reproducibility: code/README.md.");

(async () => {
  await pres.writeFile({ fileName: OUTFILE });
  await applyTheme(OUTFILE, THEME);
  console.log("wrote", OUTFILE);
})();
