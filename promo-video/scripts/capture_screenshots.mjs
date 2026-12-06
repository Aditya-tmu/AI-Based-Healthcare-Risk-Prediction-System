import { chromium } from "playwright-core";
import fs from "node:fs";
import path from "node:path";

const EDGE_PATH = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const BASE_URL = process.env.APP_URL || "http://localhost:5173";
const OUT_DIR = path.resolve("public/screenshots");

function makeSyntheticPdfBuffer() {
  const lines = [
    "Sparkers Diagnostics Lab Report",
    "Report Date: 2026-11-28",
    "Patient Age: 46 years",
    "2-Hour OGTT Glucose    158 mg/dL    (70 - 139)",
    "Diastolic Blood Pressure   84 mmHg   (60 - 80)",
    "Body Mass Index (BMI)    29.4 kg/m2",
    "Serum Insulin   110 uIU/mL",
  ];
  const ops = [];
  let y = 740;
  for (const line of lines) {
    const safe = line.replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
    ops.push(`BT /F1 12 Tf 50 ${y} Td (${safe}) Tj ET`);
    y -= 22;
  }
  const stream = ops.join("\n");
  const objs = [
    "1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
    "2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
    "3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
    `4 0 obj << /Length ${Buffer.byteLength(stream, "latin1")} >> stream\n${stream}\nendstream endobj\n`,
    "5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  for (const obj of objs) {
    offsets.push(Buffer.byteLength(pdf, "latin1"));
    pdf += obj;
  }
  const xref = Buffer.byteLength(pdf, "latin1");
  pdf += `xref\n0 ${offsets.length}\n0000000000 65535 f \n`;
  for (let i = 1; i < offsets.length; i++) {
    pdf += `${String(offsets[i]).padStart(10, "0")} 00000 n \n`;
  }
  pdf += `trailer << /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(pdf, "latin1");
}

async function createSampleReportPng(page, outPath) {
  const dataUrl = await page.evaluate(() => {
    const c = document.createElement("canvas");
    c.width = 900;
    c.height = 1100;
    const ctx = c.getContext("2d");
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(0, 0, c.width, c.height);
    ctx.fillStyle = "#101A28";
    ctx.font = "bold 28px Georgia, serif";
    ctx.fillText("Sparkers Diagnostics — Lab Report", 54, 80);
    ctx.strokeStyle = "#0B7270";
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(54, 102);
    ctx.lineTo(846, 102);
    ctx.stroke();

    ctx.font = "20px monospace";
    ctx.fillStyle = "#566272";
    ctx.fillText("Report Date: 2026-11-28   |   Patient Age: 46 years", 54, 148);

    const lines = [
      ["Test Name", "Result", "Reference Range"],
      ["2-Hour OGTT Glucose", "158 mg/dL", "70 - 139 mg/dL"],
      ["Diastolic Blood Pressure", "84 mmHg", "60 - 80 mmHg"],
      ["Body Mass Index (BMI)", "29.4 kg/m2", "18.5 - 24.9"],
      ["Serum Insulin", "110 uIU/mL", "16 - 166 uIU/mL"],
    ];
    let y = 230;
    lines.forEach(([a, b, r], idx) => {
      ctx.font = idx === 0 ? "bold 22px sans-serif" : "22px monospace";
      ctx.fillStyle = idx === 0 ? "#0B7270" : "#101A28";
      ctx.fillText(a, 54, y);
      ctx.fillText(b, 430, y);
      ctx.fillStyle = "#566272";
      ctx.fillText(r, 640, y);
      ctx.strokeStyle = "#E2DDD2";
      ctx.lineWidth = 1;
      ctx.beginPath();
      ctx.moveTo(54, y + 18);
      ctx.lineTo(846, y + 18);
      ctx.stroke();
      y += 72;
    });
    return c.toDataURL("image/png");
  });
  const base64 = dataUrl.replace(/^data:image\/png;base64,/, "");
  fs.writeFileSync(outPath, Buffer.from(base64, "base64"));
}

async function run() {
  fs.mkdirSync(OUT_DIR, { recursive: true });
  const imgPath = path.resolve("scripts/sample-lab-report.png");

  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: true,
    args: ["--no-sandbox", "--disable-gpu"],
  });

  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 1.5,
  });

  // Skip intro overlay when capturing landing screenshots
  await context.addInitScript(() => {
    sessionStorage.setItem("sparkers_intro_seen", "1");
    localStorage.setItem("sparkers_lang", "en");
    localStorage.setItem("sparkers_theme", "light");
  });

  const page = await context.newPage();
  await page.goto(BASE_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(1200);
  await createSampleReportPng(page, imgPath);

  // 1. Landing Hero
  await page.screenshot({ path: path.join(OUT_DIR, "landing-hero.png") });
  console.log("Captured landing-hero.png");

  // 2. Click "Check a report" -> Step 1 -> select Diabetes (Lab Values)
  await page.getByRole("button", { name: /Check a report/i }).first().click();
  await page.waitForTimeout(500);
  await page.getByRole("button", { name: /Diabetes \(Lab Values/i }).click();
  await page.waitForTimeout(400);

  // 3. Upload synthetic PNG report in Step 2 -> automatically lands on Step 3 (Confirm Values)
  const fileInput = page.locator('input[type="file"]');
  await fileInput.setInputFiles(imgPath);
  await page.waitForSelector("text=Step 3 of 4", { timeout: 25000 });
  await page.waitForTimeout(800);
  // Focus glucose input so source line snippet highlights cleanly
  const glucoseInput = page.locator("#field-glucose");
  if (await glucoseInput.count()) {
    await glucoseInput.focus();
    await page.waitForTimeout(300);
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(OUT_DIR, "confirm-values.png") });
  console.log("Captured confirm-values.png");

  // 4. Click Calculate estimate -> Step 4 ResultView (scroll to top to show Estimated Risk + RiskScale + FactorBars)
  await page.getByRole("button", { name: /Calculate estimate/i }).click();
  await page.waitForSelector("text=Estimated risk", { timeout: 15000 });
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(900); // Let spring RiskScale settle
  await page.screenshot({ path: path.join(OUT_DIR, "result-top.png") });
  console.log("Captured result-top.png");

  // 5. Scroll down to Reference Ranges + What-If sliders
  await page.locator("text=Try changing a value").scrollIntoViewIfNeeded();
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(OUT_DIR, "result-whatif.png") });
  console.log("Captured result-whatif.png");

  // 6. Navigate to Model Facts & toggle Hindi (हिं)
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.getByRole("button", { name: "Model facts" }).click();
  await page.waitForTimeout(600);
  await page.screenshot({ path: path.join(OUT_DIR, "model-facts.png") });
  console.log("Captured model-facts.png");

  // Toggle to Hindi
  await page.getByRole("button", { name: /Toggle language/i }).click();
  await page.waitForTimeout(900);
  await page.screenshot({ path: path.join(OUT_DIR, "hindi-facts.png") });
  console.log("Captured hindi-facts.png");

  // Switch back to EN & capture Settings
  await page.getByRole("button", { name: /Toggle language/i }).click();
  await page.waitForTimeout(300);
  await page.getByRole("button", { name: "Settings" }).click();
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(OUT_DIR, "settings.png") });
  console.log("Captured settings.png");

  await browser.close();
  fs.unlinkSync(imgPath);
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
