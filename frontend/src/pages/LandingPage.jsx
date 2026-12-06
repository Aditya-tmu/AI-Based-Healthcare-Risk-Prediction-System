import React, { useEffect, useMemo, useRef, useState } from "react";
import { m } from "framer-motion";
import { ArrowRight } from "lucide-react";
import { useI18n } from "../i18n/I18nContext";
import { ConditionGlyph, SparkersMark } from "../components/OrganGlyphs";

const CONDITION_ITEMS = [
  {
    key: "diabetes",
    name: "Diabetes",
    reads: "reads: glucose · BMI · age · blood pressure",
    looksAt:
      "Evaluates 2-hour oral glucose tolerance test plasma glucose, diastolic blood pressure, body mass index, age, and optional insulin or lifestyle survey indicators.",
    dataset:
      "Lab mode trained on Pima Indians Diabetes (768 rows); Lifestyle mode trained on CDC Diabetes Health Indicators, UCI #891 (253,680 rows).",
    limit:
      "The lab dataset contains women aged 21+ only and uses 2-hour OGTT glucose rather than fasting blood sugar; non-matching users receive a reliability notice.",
  },
  {
    key: "heart",
    name: "Heart",
    reads: "reads: age · chest pain · BP · cholesterol · ECG",
    looksAt:
      "Combines resting systolic blood pressure, serum cholesterol, chest pain classification, maximum heart rate, and optional stress ECG or imaging measures.",
    dataset: "Trained on Heart Disease — Cleveland, UCI #45 (303 clinical records).",
    limit:
      "Small cohort size (303 rows) causes wider cross-validation variance, and stress-test or fluoroscopy columns are optional when absent from routine panels.",
  },
  {
    key: "kidney",
    name: "Kidney",
    reads: "reads: creatinine · urea · hemoglobin · urine albumin",
    looksAt:
      "Inspects serum creatinine, blood urea, hemoglobin, urine specific gravity, urine albumin, electrolytes, and hypertension or diabetes history.",
    dataset: "Trained on Chronic Kidney Disease, UCI #336 (400 patient records).",
    limit:
      "Benchmark rows separate sharply, so high validation scores do not guarantee identical accuracy across general outpatient screenings.",
  },
  {
    key: "liver",
    name: "Liver",
    reads: "reads: bilirubin · ALP · SGPT · SGOT · albumin",
    looksAt:
      "Uses total and direct bilirubin, alkaline phosphatase, SGPT (ALT), SGOT (AST), total protein, albumin, and A/G ratio (auto-derived if omitted).",
    dataset: "Trained on the Indian Liver Patient Dataset (ILPD), UCI #225 (583 records).",
    limit:
      "Modest discrimination (ROC-AUC around 0.72–0.83) and published differences in female-patient performance; shown strictly as a supporting screening cue.",
  },
  {
    key: "cancer",
    name: "Cancer",
    reads: "reads: FNA cell-nucleus radius · texture · concavity",
    looksAt:
      "Evaluates ten mean cell-nucleus geometry measurements extracted from fine-needle aspirate (FNA) breast mass cytology reports.",
    dataset: "Trained on Breast Cancer Wisconsin (Diagnostic), UCI #17 (569 biopsy records).",
    limit:
      "Breast-tumour measurements from a pathology (FNA) report. Not a blood test, and always needs a pathologist’s confirmation.",
  },
];

const HOW_BEATS = [
  {
    num: "01",
    title: "Add your report",
    desc: "Upload a lab PDF or phone photo, or type numbers directly. Photos are compressed on your device first.",
  },
  {
    num: "02",
    title: "We read the numbers",
    desc: "Text layers or English Tesseract OCR match lab names against synonyms and normalize units automatically.",
  },
  {
    num: "03",
    title: "You check them",
    desc: "Every extracted number sits beside its original report line so you can verify or fix anything before running.",
  },
  {
    num: "04",
    title: "The estimate and the reasons",
    desc: "A calibrated model estimates screening risk and lists the top factors that pulled the number up or down.",
  },
  {
    num: "05",
    title: "Come back to it",
    desc: "Your results are saved to your account so you can watch trends over time or print a summary for your doctor.",
  },
];

export function LandingPage({ models = [], onStartCheck, onNavigate, lang, setLang }) {
  const { t } = useI18n();
  const prefersReduced =
    typeof window !== "undefined" &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const [showIntro, setShowIntro] = useState(() => {
    if (prefersReduced) return false;
    return !sessionStorage.getItem("sparkers_intro_seen");
  });
  const [showSkip, setShowSkip] = useState(false);
  const [heroReplay, setHeroReplay] = useState(0);
  const [activeBeat, setActiveBeat] = useState(0);
  const [openCondition, setOpenCondition] = useState("diabetes");

  // Interactive What-If demo state (Section 4.5 — fixed illustrative formula, no backend call)
  const [demoGlucose, setDemoGlucose] = useState(142);
  const [demoBmi, setDemoBmi] = useState(29);
  const [demoAge, setDemoAge] = useState(46);

  const rootRef = useRef(null);
  const storyTriggerRef = useRef(null);
  const progressBarRef = useRef(null);
  const heroReportRef = useRef(null);

  const demoCalc = useMemo(() => {
    const zGlucose = (demoGlucose - 120) / 32;
    const zBmi = (demoBmi - 28) / 6.5;
    const zAge = (demoAge - 35) / 14;
    const cG = zGlucose * 0.95;
    const cB = zBmi * 0.55;
    const cA = zAge * 0.35;
    const logit = -0.75 + cG + cB + cA;
    const prob = 1 / (1 + Math.exp(-logit));
    const maxAbs = Math.max(Math.abs(cG), Math.abs(cB), Math.abs(cA), 0.25);
    return {
      prob,
      pct: Math.round(prob * 100),
      factors: [
        { label: "Blood sugar (glucose)", val: `${demoGlucose} mg/dL`, c: cG, w: Math.min(100, (Math.abs(cG) / maxAbs) * 100) },
        { label: "Body mass index (BMI)", val: `${demoBmi} kg/m²`, c: cB, w: Math.min(100, (Math.abs(cB) / maxAbs) * 100) },
        { label: "Age", val: `${demoAge} years`, c: cA, w: Math.min(100, (Math.abs(cA) / maxAbs) * 100) },
      ],
    };
  }, [demoGlucose, demoBmi, demoAge]);

  // First-visit ECG intro timer
  useEffect(() => {
    if (!showIntro) return;
    const skipTimer = setTimeout(() => setShowSkip(true), 600);
    const endTimer = setTimeout(() => {
      sessionStorage.setItem("sparkers_intro_seen", "1");
      setShowIntro(false);
    }, 2400);
    return () => {
      clearTimeout(skipTimer);
      clearTimeout(endTimer);
    };
  }, [showIntro]);

  // Dynamic import GSAP + ScrollTrigger + Lenis on landing route only
  useEffect(() => {
    if (prefersReduced) return;
    let ctx;
    let lenis;
    let rafId;
    let cancelled = false;

    (async () => {
      try {
        const [{ gsap }, { ScrollTrigger }, { default: Lenis }] = await Promise.all([
          import("gsap"),
          import("gsap/ScrollTrigger"),
          import("lenis"),
        ]);
        if (cancelled) return;
        gsap.registerPlugin(ScrollTrigger);

        // Smooth scroll only when not low-core / save-data
        const saveData = navigator.connection?.saveData;
        const lowCores = (navigator.hardwareConcurrency || 4) <= 2;
        if (!saveData && !lowCores) {
          lenis = new Lenis({ lerp: 0.1, smoothWheel: true });
          const raf = (time) => {
            lenis.raf(time);
            rafId = requestAnimationFrame(raf);
          };
          rafId = requestAnimationFrame(raf);
        }

        ctx = gsap.context(() => {
          // Hero subtle parallax (0.85x)
          if (heroReportRef.current) {
            gsap.to(heroReportRef.current, {
              y: -36,
              ease: "none",
              scrollTrigger: {
                trigger: heroReportRef.current,
                start: "top bottom",
                end: "bottom top",
                scrub: true,
              },
            });
          }

          // Pinned 5-beat scroll story on desktop (>= 900px)
          if (window.innerWidth >= 900 && storyTriggerRef.current) {
            ScrollTrigger.create({
              trigger: storyTriggerRef.current,
              start: "top top",
              end: "+=2600",
              pin: true,
              scrub: 0.6,
              onUpdate: (self) => {
                const idx = Math.min(4, Math.floor(self.progress * 5));
                setActiveBeat(idx);
                if (progressBarRef.current) {
                  progressBarRef.current.style.transform = `scaleY(${Math.max(0.05, self.progress)})`;
                }
              },
            });
          }
        }, rootRef);
      } catch {
        // Fallback: all sections already visible statically
      }
    })();

    return () => {
      cancelled = true;
      if (ctx) ctx.revert();
      if (lenis) lenis.destroy();
      if (rafId) cancelAnimationFrame(rafId);
    };
  }, [prefersReduced]);

  const dismissIntro = () => {
    sessionStorage.setItem("sparkers_intro_seen", "1");
    setShowIntro(false);
  };

  return (
    <div ref={rootRef} className="min-h-screen bg-[var(--paper)] text-[var(--ink)]">
      {/* 1. First-visit ECG Intro Overlay */}
      {showIntro && (
        <div
          className="fixed inset-0 z-50 bg-[var(--paper)] flex flex-col items-center justify-center px-6"
          role="dialog"
          aria-label="Sparkers Health intro"
        >
          <div className="w-full max-w-md space-y-4 text-center">
            <svg viewBox="0 0 320 60" className="w-full h-14 text-[var(--brand)]" fill="none">
              <path
                d="M10 38 H105 L122 14 L138 50 L152 28 L164 38 H280"
                stroke="currentColor"
                strokeWidth="2.2"
                strokeLinecap="round"
                strokeLinejoin="round"
                style={{
                  strokeDasharray: 420,
                  strokeDashoffset: 0,
                  animation: "dashDraw 1.4s var(--ease-in-out) forwards",
                }}
              />
              <path d="M294 26 V48 M283 37 H305" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
            </svg>
            <div className="font-display text-3xl tracking-tight">Sparkers</div>
          </div>
          {showSkip && (
            <button
              type="button"
              onClick={dismissIntro}
              className="mt-8 font-mono-num text-xs text-[var(--ink-2)] underline underline-offset-4 cursor-pointer"
            >
              {t.landing.skipIntro}
            </button>
          )}
          <style>{`@keyframes dashDraw { from { stroke-dashoffset: 420; } to { stroke-dashoffset: 0; } }`}</style>
        </div>
      )}

      {/* Minimal Landing Header */}
      <header className="sticky top-0 z-30 bg-[var(--paper)]/95 backdrop-blur-xs hairline-b">
        <div className="max-w-[1200px] mx-auto px-4 sm:px-6 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <SparkersMark className="w-7 h-5 text-[var(--brand)]" />
            <span className="font-display text-lg font-semibold">{t.brand}</span>
          </div>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setLang(lang === "en" ? "hi" : "en")}
              className="font-mono-num text-xs px-2 py-1 border border-[var(--rule)] rounded-sm cursor-pointer"
            >
              {lang === "en" ? "EN | हिं" : "हिं | EN"}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("facts")}
              className="hidden sm:inline text-sm text-[var(--ink-2)] hover:text-[var(--ink)] cursor-pointer"
            >
              {t.nav.modelFacts}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("auth")}
              className="text-xs px-3 py-1.5 border border-[var(--rule)] hover:border-[var(--brand)] rounded-sm cursor-pointer"
            >
              {t.nav.signIn}
            </button>
          </div>
        </div>
      </header>

      <main id="main-content" className="max-w-[1200px] mx-auto px-4 sm:px-6">
        {/* 2. Hero */}
        <section className="py-16 sm:py-24 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-7 space-y-6">
            <p className="font-mono-num text-xs uppercase tracking-wider text-[var(--ink-2)]">
              {t.landing.eyebrow}
            </p>
            <h1 className="font-display text-4xl sm:text-6xl leading-[0.98]">
              {t.landing.headlinePrefix}
              <span className="relative inline-block">
                {t.landing.headlineAccent}
                <svg
                  viewBox="0 0 180 14"
                  className="absolute -bottom-2 left-0 w-full h-3 text-[var(--brand)]"
                  fill="none"
                  aria-hidden="true"
                >
                  <path
                    d="M3 9 C 45 4, 120 11, 177 5"
                    stroke="currentColor"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                  />
                </svg>
              </span>
              {t.landing.headlineSuffix}
            </h1>
            <p className="text-base sm:text-lg text-[var(--ink-2)] max-w-xl leading-relaxed">
              {t.landing.subtext}
            </p>
            <div className="flex flex-wrap items-center gap-5 pt-2">
              <button
                type="button"
                onClick={onStartCheck}
                className="inline-flex items-center gap-2 px-5 py-3 bg-[var(--brand)] text-white font-medium rounded-sm cursor-pointer min-h-[44px]"
              >
                <span>{t.landing.ctaPrimary}</span>
                <ArrowRight className="w-4 h-4" />
              </button>
              <a
                href="#how-it-works"
                className="text-sm text-[var(--ink)] underline underline-offset-4 py-2"
              >
                {t.landing.ctaSecondary}
              </a>
            </div>
            <p className="font-mono-num text-xs text-[var(--ink-2)]">{t.landing.reassurance}</p>
          </div>

          {/* Drawn Sample Lab Report Graphic */}
          <div
            ref={heroReportRef}
            onMouseEnter={() => setHeroReplay((n) => n + 1)}
            className="lg:col-span-5"
          >
            <div
              key={heroReplay}
              className="surface-card p-5 sm:p-6 space-y-4 lg:-rotate-2"
            >
              <div className="flex items-center justify-between hairline-b pb-2">
                <span className="font-mono-num text-xs uppercase text-[var(--ink-2)]">
                  Sample Lab Sheet
                </span>
                <span className="font-mono-num text-[10px] px-2 py-0.5 border border-[var(--rule)] rounded-full text-[var(--ink-2)]">
                  SAMPLE
                </span>
              </div>
              <div className="space-y-2 font-mono-num text-xs">
                {[
                  { name: "Fasting Glucose", val: "156 mg/dL", flag: "high" },
                  { name: "Serum Creatinine", val: "1.4 mg/dL", flag: "high" },
                  { name: "Hemoglobin", val: "11.8 g/dL", flag: "low" },
                  { name: "SGPT (ALT)", val: "58 U/L", flag: "high" },
                ].map((row, idx) => (
                  <div
                    key={row.name}
                    className="flex items-center justify-between py-1.5 px-2 rounded-sm border border-transparent"
                    style={{
                      backgroundColor: "color-mix(in srgb, var(--brand) 8%, transparent)",
                      animation: prefersReduced ? "none" : `fadeInRow 450ms ${idx * 140}ms both`,
                    }}
                  >
                    <span>{row.name}</span>
                    <span className="font-medium text-[var(--ink)]">{row.val}</span>
                  </div>
                ))}
              </div>
              <div className="pt-3 hairline-t space-y-1.5">
                <div className="flex justify-between text-xs">
                  <span className="text-[var(--ink-2)]">Sample screening marker</span>
                  <span className="font-mono-num font-medium">64% · High</span>
                </div>
                <div className="h-2 w-full bg-[var(--paper)] border border-[var(--rule)] rounded-sm relative">
                  <div className="absolute inset-y-0 left-0 w-[64%] bg-[var(--brand)] opacity-30" />
                  <div
                    className="absolute -top-1 w-2.5 h-4 bg-[var(--brand)] rounded-xs"
                    style={{ left: "64%" }}
                  />
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* 3. How It Works — Pinned 5-Beat Scroll Story */}
        <section id="how-it-works" ref={storyTriggerRef} className="py-16 sm:py-24 hairline-t">
          <div className="mb-10">
            <h2 className="text-3xl sm:text-4xl">{t.landing.howTitle}</h2>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
            {/* Left steps with teal vertical progress line */}
            <div className="lg:col-span-6 relative pl-6 space-y-6">
              <div className="absolute left-1.5 top-2 bottom-2 w-0.5 bg-[var(--rule)]">
                <div
                  ref={progressBarRef}
                  className="w-full h-full bg-[var(--brand)] origin-top"
                  style={{ transform: `scaleY(${(activeBeat + 1) / 5})` }}
                />
              </div>
              {HOW_BEATS.map((beat, idx) => {
                const isActive = idx === activeBeat;
                return (
                  <button
                    key={beat.num}
                    type="button"
                    onClick={() => setActiveBeat(idx)}
                    className={`block w-full text-left transition-opacity cursor-pointer ${
                      isActive ? "opacity-100" : "opacity-60 hover:opacity-90"
                    }`}
                  >
                    <div className="font-mono-num text-xs text-[var(--brand)]">{beat.num}</div>
                    <h3 className="font-display text-xl mt-0.5">{beat.title}</h3>
                    <p className="text-sm text-[var(--ink-2)] mt-1">{beat.desc}</p>
                  </button>
                );
              })}
            </div>

            {/* Right stage */}
            <div className="lg:col-span-6 surface-card p-6 sm:p-8 min-h-[280px] flex flex-col justify-between">
              <div className="font-mono-num text-xs text-[var(--ink-2)] uppercase">
                Step {HOW_BEATS[activeBeat].num} — {HOW_BEATS[activeBeat].title}
              </div>

              {activeBeat === 0 && (
                <div className="my-6 p-5 border border-dashed border-[var(--brand)] bg-[var(--paper)] rounded-sm space-y-2 font-mono-num text-xs">
                  <div className="text-[var(--ink-2)]">report_scan_04.jpg · compressed 184 KB</div>
                  <div className="h-2 w-3/4 bg-[var(--rule)]" />
                  <div className="h-2 w-1/2 bg-[var(--rule)]" />
                </div>
              )}

              {activeBeat === 1 && (
                <div className="my-6 space-y-2 font-mono-num text-xs">
                  <div className="p-2 border border-[var(--brand)] bg-[var(--paper)] flex justify-between">
                    <span>Glucose (2-hr OGTT)</span>
                    <span>158 mg/dL</span>
                  </div>
                  <div className="p-2 border border-[var(--brand)] bg-[var(--paper)] flex justify-between">
                    <span>Diastolic BP</span>
                    <span>84 mm Hg</span>
                  </div>
                </div>
              )}

              {activeBeat === 2 && (
                <div className="my-6 p-4 border rounded-sm bg-[var(--paper)] space-y-2 font-mono-num text-xs" style={{ borderColor: "var(--risk-mid)" }}>
                  <div className="flex justify-between items-center">
                    <span>Glucose</span>
                    <span className="px-2 py-0.5 rounded-full border" style={{ borderColor: "var(--risk-mid)", color: "var(--risk-mid)" }}>
                      Check this
                    </span>
                  </div>
                  <div className="text-sm">
                    <span className="line-through text-[var(--ink-2)] mr-2">12.6</span>
                    <span className="text-[var(--brand)] font-semibold">→ 126 mg/dL</span>
                  </div>
                </div>
              )}

              {activeBeat === 3 && (
                <div className="my-6 space-y-3 text-xs">
                  <div className="font-mono-num text-lg">Estimated risk: 62% (High)</div>
                  <div className="space-y-1.5">
                    <div className="flex items-center gap-2">
                      <span className="w-28">Glucose</span>
                      <div className="h-2.5 w-32 rounded-sm" style={{ backgroundColor: "var(--risk-high)" }} />
                      <span className="font-mono-num">▲</span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-28">Age</span>
                      <div className="h-2.5 w-14 rounded-sm" style={{ backgroundColor: "var(--risk-low)" }} />
                      <span className="font-mono-num">▼</span>
                    </div>
                  </div>
                </div>
              )}

              {activeBeat === 4 && (
                <div className="my-6">
                  <svg viewBox="0 0 320 90" className="w-full h-24" aria-hidden="true">
                    <line x1="20" y1="75" x2="300" y2="75" stroke="var(--rule)" />
                    <polyline
                      fill="none"
                      stroke="var(--brand)"
                      strokeWidth="2"
                      points="40,55 160,42 280,28"
                    />
                    <circle cx="40" cy="55" r="4" fill="var(--brand)" />
                    <circle cx="160" cy="42" r="4" fill="var(--brand)" />
                    <circle cx="280" cy="28" r="4" fill="var(--brand)" />
                    <text x="32" y="88" fontSize="10" fill="var(--ink-2)" fontFamily="var(--font-mono)">Mar</text>
                    <text x="152" y="88" fontSize="10" fill="var(--ink-2)" fontFamily="var(--font-mono)">Jun</text>
                    <text x="272" y="88" fontSize="10" fill="var(--ink-2)" fontFamily="var(--font-mono)">Sep</text>
                  </svg>
                </div>
              )}

              <p className="text-xs text-[var(--ink-2)]">{HOW_BEATS[activeBeat].desc}</p>
            </div>
          </div>
        </section>

        {/* 4. Conditions Index */}
        <section className="py-16 sm:py-24 hairline-t space-y-6">
          <div>
            <h2 className="text-3xl sm:text-4xl">{t.landing.conditionsTitle}</h2>
            <p className="text-[var(--ink-2)] mt-1 max-w-2xl">{t.landing.conditionsSubtitle}</p>
          </div>

          <div className="hairline-t">
            {CONDITION_ITEMS.map((item) => {
              const isOpen = openCondition === item.key;
              return (
                <div key={item.key} className="hairline-b">
                  <button
                    type="button"
                    onClick={() => setOpenCondition(isOpen ? "" : item.key)}
                    aria-expanded={isOpen}
                    className="w-full py-5 flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 text-left group cursor-pointer"
                  >
                    <span className="font-display text-2xl sm:text-4xl transition-transform duration-200 group-hover:translate-x-2">
                      {item.name}
                    </span>
                    <span className="font-mono-num text-xs text-[var(--ink-2)]">{item.reads}</span>
                  </button>
                  <div className="accordion-body" data-open={isOpen ? "true" : "false"}>
                    <div className="accordion-inner">
                      <div className="pb-6 pt-1 grid grid-cols-1 md:grid-cols-12 gap-6 items-start">
                        <div className="md:col-span-1 text-[var(--brand)]">
                          <ConditionGlyph disease={item.key} className="w-8 h-8" />
                        </div>
                        <div className="md:col-span-11 grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm text-[var(--ink-2)]">
                          <p>{item.looksAt}</p>
                          <p>{item.dataset}</p>
                          <p className="text-[var(--ink)]">{item.limit}</p>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        {/* 5. Explain the Number — Live What-If Illustration */}
        <section className="py-16 sm:py-24 hairline-t grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
          <div className="lg:col-span-5 space-y-4">
            <h2 className="text-3xl sm:text-4xl">{t.landing.explainTitle}</h2>
            <p className="text-[var(--ink-2)]">{t.landing.explainSubtitle}</p>
            <div className="space-y-4 pt-2">
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <label htmlFor="demo-glucose">Blood sugar (glucose)</label>
                  <span className="font-mono-num">{demoGlucose} mg/dL</span>
                </div>
                <input
                  id="demo-glucose"
                  type="range"
                  min="70"
                  max="260"
                  value={demoGlucose}
                  onChange={(e) => setDemoGlucose(Number(e.target.value))}
                  className="w-full accent-[var(--brand)] cursor-pointer"
                />
              </div>
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <label htmlFor="demo-bmi">Body mass index (BMI)</label>
                  <span className="font-mono-num">{demoBmi} kg/m²</span>
                </div>
                <input
                  id="demo-bmi"
                  type="range"
                  min="17"
                  max="48"
                  value={demoBmi}
                  onChange={(e) => setDemoBmi(Number(e.target.value))}
                  className="w-full accent-[var(--brand)] cursor-pointer"
                />
              </div>
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <label htmlFor="demo-age">Age</label>
                  <span className="font-mono-num">{demoAge} years</span>
                </div>
                <input
                  id="demo-age"
                  type="range"
                  min="21"
                  max="80"
                  value={demoAge}
                  onChange={(e) => setDemoAge(Number(e.target.value))}
                  className="w-full accent-[var(--brand)] cursor-pointer"
                />
              </div>
            </div>
            <p className="font-mono-num text-xs text-[var(--ink-2)]">{t.landing.explainFootnote}</p>
          </div>

          <div className="lg:col-span-7 surface-card p-6 space-y-6">
            <div className="flex items-baseline justify-between">
              <span className="text-sm text-[var(--ink-2)]">Illustrative screening estimate</span>
              <span className="font-mono-num text-3xl font-medium">{demoCalc.pct}%</span>
            </div>
            <div className="relative h-2.5 bg-[var(--paper)] border border-[var(--rule)] rounded-sm">
              <m.div
                className="absolute -top-1.5 w-4 h-5 bg-[var(--brand)] rounded-xs"
                animate={{ left: `${demoCalc.pct}%` }}
                transition={{ type: "spring", stiffness: 170, damping: 22, mass: 1 }}
                style={{ transform: "translateX(-50%)" }}
              />
            </div>
            <div className="space-y-3 pt-2">
              {demoCalc.factors.map((f) => {
                const up = f.c >= 0;
                return (
                  <div key={f.label} className="grid grid-cols-12 items-center gap-2 text-xs">
                    <div className="col-span-5">{f.label}</div>
                    <div className="col-span-5 flex items-center">
                      <div className="w-1/2 flex justify-end pr-1">
                        {!up && <div className="h-2 rounded-l-sm" style={{ width: `${f.w}%`, backgroundColor: "var(--risk-low)" }} />}
                      </div>
                      <div className="w-px h-4 bg-[var(--rule)]" />
                      <div className="w-1/2 pl-1">
                        {up && <div className="h-2 rounded-r-sm" style={{ width: `${f.w}%`, backgroundColor: "var(--risk-high)" }} />}
                      </div>
                    </div>
                    <div className="col-span-2 text-right font-mono-num" style={{ color: up ? "var(--risk-high)" : "var(--risk-low)" }}>
                      {up ? "▲" : "▼"} {f.val}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        {/* 6. What We Can and Can't Tell You + Real Model Metrics */}
        <section className="py-16 sm:py-24 hairline-t space-y-10">
          <h2 className="text-3xl sm:text-4xl">{t.landing.honestTitle}</h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            <div className="surface-card p-6 space-y-3">
              <h3 className="text-xl text-[var(--brand)]">{t.landing.weCan}</h3>
              <ul className="space-y-2 text-sm text-[var(--ink-2)] list-disc pl-5">
                {t.landing.canList.map((line, i) => (
                  <li key={i}>{line}</li>
                ))}
              </ul>
            </div>
            <div className="surface-card p-6 space-y-3">
              <h3 className="text-xl" style={{ color: "var(--risk-high)" }}>
                {t.landing.weCant}
              </h3>
              <ul className="space-y-2 text-sm text-[var(--ink-2)] list-disc pl-5">
                {t.landing.cantList.map((line, i) => (
                  <li key={i}>{line}</li>
                ))}
              </ul>
            </div>
          </div>

          {models.length > 0 && (
            <div className="surface-card p-6 overflow-x-auto space-y-3">
              <h3 className="text-lg">Published model metrics (from model cards)</h3>
              <table className="w-full text-sm">
                <thead>
                  <tr className="hairline-b text-left font-mono-num text-xs text-[var(--ink-2)]">
                    <th className="py-2 pr-4">Module</th>
                    <th className="py-2 pr-4">Algorithm</th>
                    <th className="py-2 pr-4">Rows</th>
                    <th className="py-2 pr-4">CV ROC-AUC</th>
                    <th className="py-2">Test Recall @ low</th>
                  </tr>
                </thead>
                <tbody>
                  {models.map((m) => (
                    <tr key={m.model_key} className="hairline-b font-mono-num text-xs">
                      <td className="py-2 pr-4 font-sans font-medium">{m.title}</td>
                      <td className="py-2 pr-4">{m.model_type}</td>
                      <td className="py-2 pr-4">{m.n_rows?.toLocaleString()}</td>
                      <td className="py-2 pr-4">
                        {m.cv_metrics?.roc_auc?.mean?.toFixed(3)} ± {m.cv_metrics?.roc_auc?.std?.toFixed(3)}
                      </td>
                      <td className="py-2">{m.test_metrics?.at_low_cutoff?.recall?.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="text-xs text-[var(--ink-2)]">{t.landing.metricsNote}</p>
            </div>
          )}
        </section>

        {/* 7. Privacy and Storage */}
        <section className="py-16 sm:py-24 hairline-t space-y-8">
          <h2 className="text-3xl sm:text-4xl">{t.landing.privacyTitle}</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            <div className="surface-card p-6 space-y-3">
              <h3 className="text-lg">{t.landing.keptTitle}</h3>
              <ul className="space-y-2 text-sm text-[var(--ink-2)] list-disc pl-5">
                {t.landing.keptList.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
            <div className="surface-card p-6 space-y-3">
              <h3 className="text-lg">{t.landing.notKeptTitle}</h3>
              <ul className="space-y-2 text-sm text-[var(--ink-2)] list-disc pl-5">
                {t.landing.notKeptList.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="max-w-md space-y-1.5">
            <div className="h-2 w-full bg-[var(--paper-2)] border border-[var(--rule)] rounded-sm overflow-hidden">
              <div className="h-full bg-[var(--brand)] w-[3%]" />
            </div>
            <p className="font-mono-num text-xs text-[var(--ink-2)]">{t.landing.storageCaption}</p>
          </div>
        </section>

        {/* 8. Built By */}
        <section className="py-16 sm:py-24 hairline-t space-y-6">
          <p className="font-mono-num text-xs uppercase text-[var(--ink-2)]">{t.landing.builtByTitle}</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-8">
            {["Aditya Kumar", "Akshat Saxena"].map((name) => (
              <div key={name} className="space-y-1">
                <div className="font-display text-3xl sm:text-5xl relative inline-block pb-2">
                  {name}
                  <span className="block h-0.5 w-full bg-[var(--brand)] mt-1" />
                </div>
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-6 font-mono-num text-xs text-[var(--ink-2)]">
            <a
              href="mailto:hpaditya87857@gmail.com"
              className="underline underline-offset-4 hover:text-[var(--brand)]"
            >
              Email: hpaditya87857@gmail.com
            </a>
            <a
              href="tel:7505762707"
              className="underline underline-offset-4 hover:text-[var(--brand)]"
            >
              Contact No: 7505762707
            </a>
          </div>
          <p className="text-base max-w-2xl">{t.landing.builtByNote}</p>
        </section>

        {/* 9. Closing */}
        <section className="py-16 sm:py-24 hairline-t space-y-6">
          <h2 className="font-display text-3xl sm:text-5xl max-w-2xl">
            {t.landing.closingHeadline}
          </h2>
          <button
            type="button"
            onClick={onStartCheck}
            className="inline-flex items-center gap-2 px-5 py-3 bg-[var(--brand)] text-white font-medium rounded-sm cursor-pointer min-h-[44px]"
          >
            <span>{t.landing.ctaPrimary}</span>
            <ArrowRight className="w-4 h-4" />
          </button>
        </section>
      </main>

      <footer className="hairline-t bg-[var(--paper-2)] py-8 px-4 sm:px-6">
        <div className="max-w-[1200px] mx-auto space-y-4 text-xs text-[var(--ink-2)]">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-2 font-display text-base text-[var(--ink)]">
              <SparkersMark className="w-6 h-4 text-[var(--brand)]" />
              <span>{t.brand}</span>
            </div>
            <div className="flex flex-wrap gap-5">
              <button type="button" onClick={() => onNavigate("facts")} className="underline underline-offset-4 cursor-pointer">
                {t.nav.modelFacts}
              </button>
              <button type="button" onClick={() => onNavigate("settings")} className="underline underline-offset-4 cursor-pointer">
                Privacy & Data Controls
              </button>
              <button type="button" onClick={() => onNavigate("check")} className="underline underline-offset-4 cursor-pointer">
                {t.landing.ctaPrimary}
              </button>
            </div>
          </div>
          <p>{t.footer.disclaimer}</p>
          <p className="font-mono-num">{t.footer.credits}</p>
        </div>
      </footer>
      <style>{`@keyframes fadeInRow { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }`}</style>
    </div>
  );
}
