import React, { useEffect, useMemo, useRef, useState } from "react";
import { Upload, Keyboard, AlertTriangle, Check, HelpCircle } from "lucide-react";
import { api } from "../lib/api";
import { compressReportFile } from "../lib/imageCompress";
import { useI18n } from "../i18n/I18nContext";
import { ConditionGlyph } from "../components/OrganGlyphs";
import { ResultView } from "./ResultView";

function MatchChip({ status, t }) {
  if (status === "matched") {
    return (
      <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-mono-num border border-[var(--brand)] text-[var(--brand)] rounded-full">
        <Check className="w-3 h-3" />
        <span>{t.check.matched}</span>
      </span>
    );
  }
  if (status === "check") {
    return (
      <span
        className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-mono-num border rounded-full"
        style={{ borderColor: "var(--risk-mid)", color: "var(--risk-mid)" }}
      >
        <AlertTriangle className="w-3 h-3" />
        <span>{t.check.checkChip}</span>
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] font-mono-num border border-dashed border-[var(--rule)] text-[var(--ink-2)] rounded-full">
      <HelpCircle className="w-3 h-3" />
      <span>{t.check.notFound}</span>
    </span>
  );
}

export function NewCheckPage({ models = [], initialModelKey = null, token, onDone }) {
  const { t } = useI18n();
  const [step, setStep] = useState(initialModelKey ? 2 : 1);
  const [modelKey, setModelKey] = useState(initialModelKey || models[0]?.model_key || "diabetes_lab");
  const [sourceType, setSourceType] = useState("manual");
  const [keepCopy, setKeepCopy] = useState(false);
  const [uploadedFile, setUploadedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [extracting, setExtracting] = useState(false);
  const [extractError, setExtractError] = useState("");
  const [extractMeta, setExtractMeta] = useState({});
  const [values, setValues] = useState({});
  const [reportDate, setReportDate] = useState("");
  const [fieldErrors, setFieldErrors] = useState({});
  const [focusedField, setFocusedField] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [result, setResult] = useState(null);

  const inputRefs = useRef({});

  const activeCard = useMemo(
    () => models.find((m) => m.model_key === modelKey) || models[0],
    [models, modelKey]
  );

  useEffect(() => {
    if (initialModelKey) {
      setModelKey(initialModelKey);
      setStep(2);
    }
  }, [initialModelKey]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const validateField = (spec, val) => {
    if (val === undefined || val === null || String(val).trim() === "") {
      return "";
    }
    if (spec.type === "number") {
      const n = Number(val);
      if (Number.isNaN(n)) return "Enter a valid number.";
      if (spec.allowed_min != null && n < spec.allowed_min) {
        return `Must be at least ${spec.allowed_min} ${spec.unit || ""}.`;
      }
      if (spec.allowed_max != null && n > spec.allowed_max) {
        return `Cannot exceed ${spec.allowed_max} ${spec.unit || ""}.`;
      }
    }
    return "";
  };

  const handleSelectModel = (key) => {
    setModelKey(key);
    setValues({});
    setExtractMeta({});
    setFieldErrors({});
    setResult(null);
    setStep(2);
  };

  const handleFileChosen = async (e) => {
    const rawFile = e.target.files?.[0];
    if (!rawFile) return;
    setExtractError("");
    setExtracting(true);
    try {
      const compressed = await compressReportFile(rawFile);
      setUploadedFile(compressed);
      if (previewUrl) URL.revokeObjectURL(previewUrl);
      setPreviewUrl(URL.createObjectURL(compressed));
      setSourceType(compressed.type === "application/pdf" ? "pdf" : "image");

      const res = await api.extractReport(modelKey, compressed);
      const nextVals = {};
      const nextMeta = {};
      for (const item of res.extracted || []) {
        nextVals[item.field] = String(item.value);
        nextMeta[item.field] = item;
      }
      setValues(nextVals);
      setExtractMeta(nextMeta);
      if (res.report_date) setReportDate(res.report_date);
      setStep(3);
    } catch (err) {
      setExtractError(err.message || t.check.unreadable);
    } finally {
      setExtracting(false);
    }
  };

  const handleRunPredict = async (e) => {
    if (e) e.preventDefault();
    if (!activeCard) return;

    const errs = {};
    for (const f of activeCard.fields) {
      const msg = validateField(f, values[f.name]);
      if (msg) errs[f.name] = msg;
    }
    setFieldErrors(errs);
    if (Object.keys(errs).length > 0) return;

    const payloadValues = {};
    for (const f of activeCard.fields) {
      const raw = values[f.name];
      if (raw === undefined || raw === null || String(raw).trim() === "") continue;
      payloadValues[f.name] = f.is_numeric ? Number(raw) : raw;
    }

    setSubmitting(true);
    setSubmitError("");
    try {
      let res;
      if (token) {
        res = await api.predict(token, {
          model_key: modelKey,
          values: payloadValues,
          source_type: sourceType,
          report_date: reportDate || null,
        });
        if (keepCopy && uploadedFile && res.saved && res.assessment_id) {
          await api.attachFile(token, res.assessment_id, uploadedFile).catch(() => {});
        }
      } else {
        res = await api.whatIf({
          model_key: modelKey,
          values: payloadValues,
        });
      }
      setResult(res);
      setStep(4);
    } catch (err) {
      setSubmitError(err.message || "Could not run prediction.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleRetrySave = async () => {
    if (!token || !activeCard) return;
    const payloadValues = {};
    for (const f of activeCard.fields) {
      const raw = values[f.name];
      if (raw === undefined || raw === null || String(raw).trim() === "") continue;
      payloadValues[f.name] = f.is_numeric ? Number(raw) : raw;
    }
    const res = await api.predict(token, {
      model_key: modelKey,
      values: payloadValues,
      source_type: sourceType,
      report_date: reportDate || null,
    });
    if (keepCopy && uploadedFile && res.saved && res.assessment_id) {
      await api.attachFile(token, res.assessment_id, uploadedFile).catch(() => {});
    }
    setResult(res);
  };

  const requiredFields = (activeCard?.fields || []).filter((f) => f.required);
  const optionalFields = (activeCard?.fields || []).filter((f) => !f.required);
  const orderedFields = [...requiredFields, ...optionalFields];

  const handleEnterNext = (e, idx) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const next = orderedFields[idx + 1];
      if (next && inputRefs.current[next.name]) {
        inputRefs.current[next.name].focus();
      }
    }
  };

  const stepTitles = [t.check.step1, t.check.step2, t.check.step3, t.check.step4];

  return (
    <div className="space-y-6">
      {/* Hairline stepper */}
      <div className="no-print space-y-2">
        <div className="grid grid-cols-4 gap-2">
          {[1, 2, 3, 4].map((n) => (
            <div
              key={n}
              className="h-1 rounded-sm transition-colors"
              style={{ backgroundColor: n <= step ? "var(--brand)" : "var(--rule)" }}
            />
          ))}
        </div>
        <p className="font-mono-num text-xs text-[var(--ink-2)]">{stepTitles[step - 1]}</p>
      </div>

      {/* Step 1: Choose Condition */}
      {step === 1 && (
        <div className="space-y-4">
          <h1 className="text-3xl">{t.check.step1}</h1>
          <div className="hairline-t">
            {models.map((m) => (
              <button
                key={m.model_key}
                type="button"
                onClick={() => handleSelectModel(m.model_key)}
                className="w-full text-left hairline-b py-4 px-2 flex items-center justify-between gap-4 hover:bg-[var(--paper-2)] transition-colors cursor-pointer"
              >
                <div className="flex items-center gap-4">
                  <ConditionGlyph disease={m.disease} className="w-6 h-6 text-[var(--brand)] shrink-0" />
                  <div>
                    <div className="font-display text-xl">{m.title}</div>
                    <div className="text-xs text-[var(--ink-2)] mt-0.5">
                      {m.model_key === "cancer_breast"
                        ? "Needs a pathology (FNA) report, not a routine blood test."
                        : m.model_key === "diabetes_lab"
                          ? "Uses lab blood sugar (2-hr OGTT), blood pressure, BMI and age."
                          : m.model_key === "diabetes_lifestyle"
                            ? "Uses health history and lifestyle answers without lab blood values."
                            : `${m.fields?.length || 0} measurements · ${m.n_rows} training records`}
                    </div>
                  </div>
                </div>
                <span className="font-mono-num text-xs text-[var(--brand)]">Select →</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Step 2: Upload or Manual */}
      {step === 2 && activeCard && (
        <div className="space-y-6">
          <div className="flex items-baseline justify-between">
            <h1 className="text-3xl">{activeCard.title}</h1>
            <button
              type="button"
              onClick={() => setStep(1)}
              className="text-xs text-[var(--ink-2)] underline underline-offset-4 cursor-pointer"
            >
              Change condition
            </button>
          </div>

          {extractError && (
            <div
              role="alert"
              className="surface-card p-4 text-sm border-l-4"
              style={{ borderLeftColor: "var(--risk-high)", color: "var(--risk-high)" }}
            >
              {extractError}
            </div>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Upload Option */}
            <div className="surface-card p-6 space-y-4">
              <div className="flex items-center gap-2 text-[var(--brand)]">
                <Upload className="w-5 h-5" />
                <h2 className="text-xl">{t.check.uploadTitle}</h2>
              </div>
              <p className="text-sm text-[var(--ink-2)]">{t.check.uploadBody}</p>

              <label className="block border border-dashed border-[var(--rule)] hover:border-[var(--brand)] rounded-sm p-6 text-center cursor-pointer bg-[var(--paper)]">
                <input
                  type="file"
                  accept="application/pdf,image/jpeg,image/png,image/webp"
                  onChange={handleFileChosen}
                  disabled={extracting}
                  className="sr-only"
                />
                <span className="text-sm font-medium text-[var(--brand)]">
                  {extracting ? t.check.readingProgress : "Choose PDF or photo (max 2 MB)"}
                </span>
                <p className="font-mono-num text-xs text-[var(--ink-2)] mt-1">
                  Photos are compressed in your browser before upload.
                </p>
              </label>

              {token && (
                <label className="flex items-center gap-2 text-xs text-[var(--ink-2)] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={keepCopy}
                    onChange={(e) => setKeepCopy(e.target.checked)}
                    className="w-4 h-4 accent-[var(--brand)]"
                  />
                  <span>{t.check.keepCopy}</span>
                </label>
              )}
            </div>

            {/* Manual Option */}
            <div className="surface-card p-6 flex flex-col justify-between space-y-4">
              <div className="space-y-3">
                <div className="flex items-center gap-2 text-[var(--brand)]">
                  <Keyboard className="w-5 h-5" />
                  <h2 className="text-xl">{t.check.manualTitle}</h2>
                </div>
                <p className="text-sm text-[var(--ink-2)]">{t.check.manualBody}</p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setSourceType("manual");
                  setUploadedFile(null);
                  setExtractMeta({});
                  setStep(3);
                }}
                className="px-4 py-2.5 bg-[var(--brand)] text-white text-sm font-medium rounded-sm cursor-pointer min-h-[44px] self-start"
              >
                {t.check.continue}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Step 3: Confirm Values (2-pane on desktop when uploaded, clean dynamic form) */}
      {step === 3 && activeCard && (
        <form onSubmit={handleRunPredict} className="space-y-6">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <div>
              <h1 className="text-3xl">{t.check.step3}</h1>
              <p className="text-sm text-[var(--ink-2)] mt-0.5">{activeCard.title}</p>
            </div>
            <button
              type="button"
              onClick={() => setStep(2)}
              className="text-xs text-[var(--ink-2)] underline underline-offset-4 cursor-pointer"
            >
              {t.check.back}
            </button>
          </div>

          {submitError && (
            <div
              role="alert"
              className="surface-card p-4 text-sm border-l-4"
              style={{ borderLeftColor: "var(--risk-high)", color: "var(--risk-high)" }}
            >
              {submitError}
            </div>
          )}

          <div className={previewUrl ? "grid grid-cols-1 lg:grid-cols-12 gap-6 items-start" : ""}>
            {/* Left pane: report preview + focused snippet */}
            {previewUrl && (
              <div className="lg:col-span-5 surface-card p-4 space-y-3 lg:sticky lg:top-20">
                <p className="font-mono-num text-xs text-[var(--ink-2)] uppercase">Report preview</p>
                {uploadedFile?.type === "application/pdf" ? (
                  <iframe
                    src={previewUrl}
                    title="Uploaded report PDF preview"
                    className="w-full h-96 border border-[var(--rule)] bg-white"
                  />
                ) : (
                  <img
                    src={previewUrl}
                    alt="Uploaded lab report preview"
                    className="w-full max-h-96 object-contain border border-[var(--rule)] bg-white"
                  />
                )}
                {focusedField && extractMeta[focusedField]?.snippet && (
                  <div className="p-2.5 bg-[var(--paper)] border border-[var(--brand)] rounded-sm">
                    <div className="text-[11px] font-mono-num text-[var(--ink-2)]">Source line:</div>
                    <div className="font-mono-num text-xs text-[var(--ink)] mt-0.5">
                      {extractMeta[focusedField].snippet}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Right pane: editable fields */}
            <div className={previewUrl ? "lg:col-span-7 space-y-6" : "space-y-6 max-w-3xl"}>
              {[{ title: t.check.requiredSection, list: requiredFields, offset: 0 },
                { title: t.check.optionalSection, list: optionalFields, offset: requiredFields.length }]
                .filter((grp) => grp.list.length > 0)
                .map((grp) => (
                  <section key={grp.title} className="surface-card p-5 space-y-4">
                    <h2 className="text-lg hairline-b pb-2">{grp.title}</h2>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      {grp.list.map((spec, localIdx) => {
                        const globalIdx = grp.offset + localIdx;
                        const meta = extractMeta[spec.name];
                        const err = fieldErrors[spec.name];
                        const chipStatus = meta ? meta.status : sourceType !== "manual" ? "not_found" : null;

                        return (
                          <div key={spec.name} className="space-y-1">
                            <div className="flex items-center justify-between gap-2">
                              <label htmlFor={`field-${spec.name}`} className="text-sm font-medium">
                                {spec.label}
                                {!spec.required && (
                                  <span className="ml-1 text-xs font-normal text-[var(--ink-2)]">
                                    (optional)
                                  </span>
                                )}
                              </label>
                              {chipStatus && <MatchChip status={chipStatus} t={t} />}
                            </div>

                            {/* Mobile inline snippet for focused field */}
                            {meta?.snippet && (
                              <p className="font-mono-num text-[11px] text-[var(--ink-2)] bg-[var(--paper)] px-2 py-1 rounded-sm border border-[var(--rule)] truncate" title={meta.snippet}>
                                {meta.snippet}
                              </p>
                            )}

                            {spec.type === "select" && spec.options?.length ? (
                              <select
                                id={`field-${spec.name}`}
                                ref={(el) => (inputRefs.current[spec.name] = el)}
                                value={values[spec.name] ?? ""}
                                onFocus={() => setFocusedField(spec.name)}
                                onChange={(e) => setValues({ ...values, [spec.name]: e.target.value })}
                                className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm min-h-[44px]"
                              >
                                <option value="">— Select —</option>
                                {spec.options.map((opt) => (
                                  <option key={String(opt.value)} value={String(opt.value)}>
                                    {opt.label}
                                  </option>
                                ))}
                              </select>
                            ) : (
                              <div className="relative flex items-center">
                                <input
                                  id={`field-${spec.name}`}
                                  ref={(el) => (inputRefs.current[spec.name] = el)}
                                  type="number"
                                  step="any"
                                  value={values[spec.name] ?? ""}
                                  onFocus={() => setFocusedField(spec.name)}
                                  onKeyDown={(e) => handleEnterNext(e, globalIdx)}
                                  onBlur={() => {
                                    const msg = validateField(spec, values[spec.name]);
                                    setFieldErrors((prev) => ({ ...prev, [spec.name]: msg }));
                                  }}
                                  onChange={(e) => setValues({ ...values, [spec.name]: e.target.value })}
                                  className="w-full px-3 py-2 pr-16 bg-[var(--paper)] border rounded-sm font-mono-num min-h-[44px]"
                                  style={{ borderColor: err ? "var(--risk-high)" : "var(--rule)" }}
                                />
                                {spec.unit && (
                                  <span className="absolute right-3 font-mono-num text-xs text-[var(--ink-2)] pointer-events-none">
                                    {spec.unit}
                                  </span>
                                )}
                              </div>
                            )}

                            {err ? (
                              <p className="flex items-center gap-1 text-xs" style={{ color: "var(--risk-high)" }}>
                                <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                                <span>{err}</span>
                              </p>
                            ) : (
                              spec.hint && <p className="text-xs text-[var(--ink-2)]">{spec.hint}</p>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  </section>
                ))}

              <div className="surface-card p-5 flex flex-col sm:flex-row sm:items-end justify-between gap-4">
                <div>
                  <label htmlFor="report-date" className="block text-sm font-medium mb-1">
                    {t.check.reportDate}
                  </label>
                  <input
                    id="report-date"
                    type="date"
                    value={reportDate}
                    onChange={(e) => setReportDate(e.target.value)}
                    className="px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm font-mono-num min-h-[44px]"
                  />
                </div>

                <button
                  type="submit"
                  disabled={submitting}
                  className="px-6 py-2.5 bg-[var(--brand)] text-white font-medium rounded-sm cursor-pointer disabled:opacity-60 min-h-[44px]"
                >
                  {submitting ? "..." : t.check.runEstimate}
                </button>
              </div>
            </div>
          </div>
        </form>
      )}

      {/* Step 4: Result */}
      {step === 4 && result && (
        <ResultView
          result={result}
          modelCard={activeCard}
          inputValues={values}
          token={token}
          onSaveNow={handleRetrySave}
          onModifyValues={() => setStep(3)}
          onBackToDashboard={onDone}
        />
      )}
    </div>
  );
}
