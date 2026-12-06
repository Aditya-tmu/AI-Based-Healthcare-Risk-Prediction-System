import React, { useEffect, useState } from "react";
import { Printer, AlertCircle, CheckCircle2 } from "lucide-react";
import { api } from "../lib/api";
import { useI18n } from "../i18n/I18nContext";
import { FactorBars, RangeBar, RiskScale, RiskShapeBadge } from "../components/SignatureCharts";

export function ResultView({
  result,
  modelCard,
  inputValues,
  token,
  onSaveNow,
  onModifyValues,
  onBackToDashboard,
}) {
  const { t } = useI18n();
  const [whatIfValues, setWhatIfValues] = useState(inputValues || {});
  const [whatIfResult, setWhatIfResult] = useState(null);
  const [feedbackSent, setFeedbackSent] = useState(false);
  const [feedbackComment, setFeedbackComment] = useState("");
  const [savingRetry, setSavingRetry] = useState(false);

  useEffect(() => {
    setWhatIfValues(inputValues || {});
    setWhatIfResult(null);
    setFeedbackSent(false);
  }, [result]);

  if (!result) return null;

  const activeResult = whatIfResult || result;
  const pct = Math.round((activeResult.risk_prob || 0) * 100);
  const levelKey = (activeResult.risk_level || "low").toLowerCase();
  const levelText = t.result[levelKey] || levelKey;

  const guidanceText =
    levelKey === "high"
      ? t.result.highGuidance
      : levelKey === "medium"
        ? t.result.mediumGuidance
        : t.result.lowGuidance;

  const numericSliders = (modelCard?.fields || [])
    .filter((f) => f.type === "number" && f.allowed_min != null && f.allowed_max != null)
    .slice(0, 4);

  const handleSliderChange = async (field, nextVal) => {
    const updated = { ...whatIfValues, [field]: Number(nextVal) };
    setWhatIfValues(updated);
    try {
      const sim = await api.whatIf({
        model_key: result.model_key,
        values: updated,
      });
      setWhatIfResult(sim);
    } catch {
      // Ignore transient slider validation errors
    }
  };

  const handleFeedback = async (decision) => {
    if (decision === "modify" && onModifyValues) {
      onModifyValues();
      return;
    }
    if (!token || !result.assessment_id) {
      setFeedbackSent(true);
      return;
    }
    try {
      await api.submitFeedback(token, result.assessment_id, {
        decision,
        comment: feedbackComment || undefined,
      });
      setFeedbackSent(true);
    } catch {
      setFeedbackSent(true);
    }
  };

  const handleRetrySave = async () => {
    if (!onSaveNow) return;
    setSavingRetry(true);
    try {
      await onSaveNow();
    } finally {
      setSavingRetry(false);
    }
  };

  const rangeLabels = {
    above: t.result.aboveRange,
    below: t.result.belowRange,
    normal: t.result.normalRange,
  };

  return (
    <div className="space-y-6">
      {/* Screen-reader live announcement */}
      <div className="sr-only" aria-live="polite">
        {`${t.result.estimatedRisk}: ${pct}%, ${levelText}. ${guidanceText}`}
      </div>

      {/* Print-only header */}
      <div className="hidden print-only hairline-b pb-3 mb-4">
        <div className="flex justify-between items-baseline">
          <strong className="font-display text-xl">Sparkers Health</strong>
          <span className="font-mono-num text-xs">
            {(result.created_at || new Date().toISOString()).slice(0, 10)}
          </span>
        </div>
        <p className="text-xs text-[var(--ink-2)]">{modelCard?.title || result.model_key}</p>
      </div>

      {/* Not-saved / offline notice */}
      {result.saved === false && token && (
        <div className="no-print surface-card p-3.5 flex flex-wrap items-center justify-between gap-3 border-l-4" style={{ borderLeftColor: "var(--risk-mid)" }}>
          <div className="flex items-center gap-2 text-sm">
            <AlertCircle className="w-4 h-4 shrink-0" style={{ color: "var(--risk-mid)" }} />
            <span>{t.result.notSavedTag}</span>
          </div>
          {onSaveNow && (
            <button
              type="button"
              onClick={handleRetrySave}
              disabled={savingRetry}
              className="px-3 py-1.5 text-xs bg-[var(--brand)] text-white rounded-sm cursor-pointer min-h-[36px]"
            >
              {savingRetry ? "..." : t.result.saveNow}
            </button>
          )}
        </div>
      )}

      {/* Low reliability band */}
      {result.reliability === "low" && (
        <div
          className="surface-card p-3.5 text-sm border-l-4"
          style={{ borderLeftColor: "var(--risk-mid)" }}
        >
          Many values were left blank or fell outside the training range, so treat this estimate with extra care.
        </div>
      )}

      {/* Main Estimate Card */}
      <section className="surface-card p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div>
            <p className="font-mono-num text-xs uppercase tracking-wider text-[var(--ink-2)]">
              {modelCard?.title || result.model_key}
            </p>
            <div className="flex items-baseline gap-3 mt-1">
              <h2 className="text-3xl sm:text-4xl font-display">
                {t.result.estimatedRisk}{" "}
                <span className="font-mono-num">{pct}%</span>
              </h2>
              <RiskShapeBadge level={levelKey} label={levelText} size="lg" />
            </div>
          </div>

          <button
            type="button"
            onClick={() => window.print()}
            className="no-print inline-flex items-center gap-2 px-3.5 py-2 border border-[var(--rule)] hover:border-[var(--brand)] rounded-sm text-sm cursor-pointer min-h-[44px] self-start"
          >
            <Printer className="w-4 h-4" />
            <span>{t.result.printBtn}</span>
          </button>
        </div>

        <RiskScale
          prob={activeResult.risk_prob}
          lowCutoff={activeResult.thresholds?.low_cutoff ?? 0.3}
          highCutoff={activeResult.thresholds?.high_cutoff ?? 0.6}
          level={levelKey}
          lowReliability={result.reliability === "low"}
        />

        <p className="text-sm font-medium text-[var(--ink)]">{guidanceText}</p>

        {/* Reliability & population warning */}
        <div className="pt-3 hairline-t space-y-1.5 text-sm text-[var(--ink-2)]">
          <p>
            <strong className="text-[var(--ink)]">
              {t.result.reliabilityPrefix}:{" "}
              <span className="capitalize">{result.reliability}</span>
            </strong>
            {result.reliability_reasons?.length ? ` — ${result.reliability_reasons.join(" ")}` : ""}
          </p>
          {result.population_warning && (
            <p style={{ color: "var(--risk-mid)" }}>{result.population_warning}</p>
          )}
        </div>

        {/* Fixed Disclaimer Strip inside the card */}
        <div className="p-3 bg-[var(--paper)] border border-[var(--rule)] rounded-sm text-xs text-[var(--ink-2)]">
          {t.result.disclaimer}
        </div>
      </section>

      {/* Top Contributing Factors */}
      <section className="surface-card p-6 space-y-4">
        <h3 className="text-lg">{t.result.whatPushed}</h3>
        <FactorBars
          topFactors={activeResult.top_factors || []}
          allFactors={activeResult.all_factors || []}
          showAllLabel={t.result.showAll}
          showTopLabel={t.result.showTop}
        />
      </section>

      {/* Reference Range Bars */}
      {activeResult.abnormal_flags?.length > 0 && (
        <section className="surface-card p-6 space-y-2">
          <h3 className="text-lg mb-2">{t.result.yourValues}</h3>
          {activeResult.abnormal_flags.map((flag) => (
            <RangeBar key={flag.field} flag={flag} labels={rangeLabels} />
          ))}
        </section>
      )}

      {/* What-if Sliders (no-print) */}
      {numericSliders.length > 0 && (
        <section className="no-print surface-card p-6 space-y-4">
          <div>
            <h3 className="text-lg">{t.result.whatIfTitle}</h3>
            <p className="text-xs text-[var(--ink-2)] mt-0.5">{t.result.whatIfNote}</p>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            {numericSliders.map((f) => {
              const currentVal =
                whatIfValues[f.name] !== undefined && whatIfValues[f.name] !== ""
                  ? Number(whatIfValues[f.name])
                  : Number(f.training_median ?? f.allowed_min);
              const step = f.allowed_max - f.allowed_min <= 5 ? 0.01 : f.allowed_max <= 10 ? 0.1 : 1;
              return (
                <div key={f.name} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <label htmlFor={`whatif-${f.name}`}>{f.label}</label>
                    <span className="font-mono-num">
                      {currentVal} {f.unit}
                    </span>
                  </div>
                  <input
                    id={`whatif-${f.name}`}
                    type="range"
                    min={f.allowed_min}
                    max={f.allowed_max}
                    step={step}
                    value={currentVal}
                    onChange={(e) => handleSliderChange(f.name, e.target.value)}
                    className="w-full accent-[var(--brand)] cursor-pointer"
                  />
                </div>
              );
            })}
          </div>
        </section>
      )}

      {/* Feedback Control (no-print) */}
      <section className="no-print surface-card p-6 space-y-3">
        <h3 className="text-base">{t.result.feedbackTitle}</h3>
        {feedbackSent ? (
          <p className="inline-flex items-center gap-2 text-sm text-[var(--brand)]">
            <CheckCircle2 className="w-4 h-4" />
            <span>{t.result.feedbackSaved}</span>
          </p>
        ) : (
          <div className="space-y-3">
            <input
              type="text"
              value={feedbackComment}
              onChange={(e) => setFeedbackComment(e.target.value)}
              placeholder="Optional note (up to 500 characters)"
              maxLength={500}
              className="w-full px-3 py-2 bg-[var(--paper)] border border-[var(--rule)] rounded-sm text-sm"
            />
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => handleFeedback("accept")}
                className="px-3.5 py-2 border border-[var(--rule)] hover:border-[var(--brand)] rounded-sm text-sm cursor-pointer min-h-[40px]"
              >
                {t.result.accept}
              </button>
              <button
                type="button"
                onClick={() => handleFeedback("modify")}
                className="px-3.5 py-2 border border-[var(--rule)] hover:border-[var(--brand)] rounded-sm text-sm cursor-pointer min-h-[40px]"
              >
                {t.result.modify}
              </button>
              <button
                type="button"
                onClick={() => handleFeedback("reject")}
                className="px-3.5 py-2 border border-[var(--rule)] hover:border-[var(--risk-high)] rounded-sm text-sm cursor-pointer min-h-[40px]"
              >
                {t.result.reject}
              </button>
            </div>
          </div>
        )}
      </section>

      {/* Print footer credit */}
      <div className="hidden print-only pt-4 hairline-t text-xs text-[var(--ink-2)] flex justify-between">
        <span>{t.result.disclaimer}</span>
        <span>Built by Aditya Kumar & Akshat Saxena · hpaditya87857@gmail.com · 7505762707</span>
      </div>

      {onBackToDashboard && (
        <div className="no-print">
          <button
            type="button"
            onClick={onBackToDashboard}
            className="text-sm text-[var(--brand)] underline underline-offset-4 cursor-pointer"
          >
            Back to dashboard
          </button>
        </div>
      )}
    </div>
  );
}
