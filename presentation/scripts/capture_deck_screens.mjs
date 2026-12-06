import { createRequire } from "node:module";
import fs from "node:fs";
import path from "node:path";

const require = createRequire(import.meta.url);
const { chromium } = require(
  path.resolve("../promo-video/node_modules/playwright-core")
);

const EDGE_PATH = "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe";
const BASE_URL = process.env.APP_URL || "http://localhost:5173";
const OUT_DIR = path.resolve("assets");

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
  const imgPath = path.resolve("scripts/_tmp_report.png");

  const browser = await chromium.launch({
    executablePath: EDGE_PATH,
    headless: true,
    args: ["--no-sandbox", "--disable-gpu"],
  });

  const context = await browser.newContext({
    viewport: { width: 1440, height: 900 },
    deviceScaleFactor: 1,
  });

  await context.addInitScript(() => {
    sessionStorage.setItem("sparkers_intro_seen", "1");
    localStorage.setItem("sparkers_lang", "en");
    localStorage.setItem("sparkers_theme", "light");
  });

  const page = await context.newPage();
  await page.goto(BASE_URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(1000);
  await createSampleReportPng(page, imgPath);

  // 1. Landing hero (cropped below header)
  await page.screenshot({
    path: path.join(OUT_DIR, "screen_landing.jpg"),
    type: "jpeg",
    quality: 88,
    clip: { x: 60, y: 65, width: 1320, height: 740 },
  });

  // 2. Step 1: Choose condition
  await page.getByRole("button", { name: /Check a report/i }).first().click();
  await page.waitForTimeout(500);
  await page.screenshot({
    path: path.join(OUT_DIR, "screen_step1.jpg"),
    type: "jpeg",
    quality: 88,
    clip: { x: 80, y: 70, width: 1280, height: 690 },
  });

  // 3. Step 2: Upload or type values
  await page.getByRole("button", { name: /Diabetes \(Lab Values/i }).click();
  await page.waitForTimeout(450);
  await page.screenshot({
    path: path.join(OUT_DIR, "screen_step2.jpg"),
    type: "jpeg",
    quality: 88,
    clip: { x: 80, y: 70, width: 1280, height: 640 },
  });

  // 4. Step 3: Confirm Values (real OCR extraction)
  await page.locator('input[type="file"]').setInputFiles(imgPath);
  await page.waitForSelector("text=Step 3 of 4", { timeout: 25000 });
  await page.waitForTimeout(700);
  if (await page.locator("#field-glucose").count()) {
    await page.locator("#field-glucose").focus();
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(250);
  await page.screenshot({
    path: path.join(OUT_DIR, "screen_confirm.jpg"),
    type: "jpeg",
    quality: 90,
    clip: { x: 80, y: 120, width: 1280, height: 730 },
  });

  // 5. Step 4: Result screen
  await page.getByRole("button", { name: /Calculate estimate/i }).click();
  await page.waitForSelector("text=Estimated risk", { timeout: 15000 });
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(900);
  await page.screenshot({
    path: path.join(OUT_DIR, "screen_result.jpg"),
    type: "jpeg",
    quality: 90,
    clip: { x: 80, y: 120, width: 1280, height: 760 },
  });

  // 6. What-If & Reference Ranges
  await page.locator("text=Try changing a value").scrollIntoViewIfNeeded();
  await page.waitForTimeout(500);
  await page.screenshot({
    path: path.join(OUT_DIR, "screen_whatif.jpg"),
    type: "jpeg",
    quality: 88,
    clip: { x: 80, y: 140, width: 1280, height: 640 },
  });

  // 7. Print-as-PDF preview of Result
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.emulateMedia({ media: "print" });
  await page.waitForTimeout(300);
  await page.screenshot({
    path: path.join(OUT_DIR, "screen_print.jpg"),
    type: "jpeg",
    quality: 88,
    clip: { x: 80, y: 0, width: 1280, height: 760 },
  });
  await page.emulateMedia({ media: "screen" });

  // 8. Hindi Model Facts toggle
  await page.getByRole("button", { name: "Model facts" }).click();
  await page.waitForTimeout(400);
  await page.getByRole("button", { name: /Toggle language/i }).click();
  await page.waitForTimeout(900);
  await page.screenshot({
    path: path.join(OUT_DIR, "screen_hindi.jpg"),
    type: "jpeg",
    quality: 88,
    clip: { x: 80, y: 0, width: 1280, height: 720 },
  });

  await browser.close();
  fs.unlinkSync(imgPath);
  console.log("Captured all deck screenshots into presentation/assets");
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
