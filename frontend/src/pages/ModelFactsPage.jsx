import React from "react";
import { ExternalLink } from "lucide-react";
import { useI18n } from "../i18n/I18nContext";

export function ModelFactsPage({ models = [] }) {
  const { t } = useI18n();

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl sm:text-4xl">{t.modelFacts.title}</h1>
        <p className="text-[var(--ink-2)] mt-1 max-w-2xl">{t.modelFacts.subtitle}</p>
      </div>

      <div className="space-y-6">
        {models.map((m) => {
          const tm = m.test_metrics || {};
          const cv = m.cv_metrics || {};
          const subs = m.subgroup_metrics || {};
          return (
            <section key={m.model_key} className="surface-card p-6 space-y-4">
              <div className="flex flex-col sm:flex-row sm:items-baseline justify-between gap-2 hairline-b pb-3">
                <div>
                  <h2 className="text-2xl">{m.title}</h2>
                  <p className="font-mono-num text-xs text-[var(--ink-2)] mt-0.5">
                    key: {m.model_key} · version: {m.version} · algorithm: {m.model_type} · calibration: {m.calibration_method}
                  </p>
                </div>
                <span
                  className="font-mono-num text-xs px-2.5 py-0.5 border rounded-full self-start"
                  style={{
                    borderColor: m.gate_passed ? "var(--brand)" : "var(--risk-mid)",
                    color: m.gate_passed ? "var(--brand)" : "var(--risk-mid)",
                  }}
                >
                  {m.gate_passed ? "Gate: PASS" : "Lower-reliability flag"}
                </span>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6 text-sm">
                <div className="space-y-2">
                  <p>
                    <span className="text-[var(--ink-2)]">Dataset: </span>
                    <a
                      href={m.dataset_url}
                      target="_blank"
                      rel="noreferrer"
                      className="text-[var(--brand)] underline underline-offset-4 inline-flex items-center gap-1"
                    >
                      {m.dataset_name}
                      <ExternalLink className="w-3 h-3" />
                    </a>
                  </p>
                  <p>
                    <span className="text-[var(--ink-2)]">Rows: </span>
                    <span className="font-mono-num">{m.n_rows?.toLocaleString()}</span>
                    <span className="text-[var(--ink-2)]"> · Positive rate: </span>
                    <span className="font-mono-num">{((m.positive_rate || 0) * 100).toFixed(1)}%</span>
                  </p>
                  <p>
                    <span className="text-[var(--ink-2)]">Licence: </span>
                    <span>{m.license}</span>
                  </p>
                  <p className="text-xs text-[var(--ink-2)]">{m.citation}</p>
                  <p className="font-mono-num text-xs text-[var(--ink-2)]">
                    Trained: {(m.trained_at || "").slice(0, 10)} · Artifact: {m.artifact_size_kb} KB
                  </p>
                </div>

                <div className="space-y-3">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    <div className="p-2.5 bg-[var(--paper)] border border-[var(--rule)] rounded-sm">
                      <div className="text-[11px] text-[var(--ink-2)]">CV ROC-AUC</div>
                      <div className="font-mono-num text-sm font-medium mt-0.5">
                        {cv.roc_auc?.mean?.toFixed(3)} ± {cv.roc_auc?.std?.toFixed(3)}
                      </div>
                    </div>
                    <div className="p-2.5 bg-[var(--paper)] border border-[var(--rule)] rounded-sm">
                      <div className="text-[11px] text-[var(--ink-2)]">Test ROC-AUC</div>
                      <div className="font-mono-num text-sm font-medium mt-0.5">
                        {tm.roc_auc?.toFixed(3)}
                      </div>
                    </div>
                    <div className="p-2.5 bg-[var(--paper)] border border-[var(--rule)] rounded-sm">
                      <div className="text-[11px] text-[var(--ink-2)]">Test PR-AUC</div>
                      <div className="font-mono-num text-sm font-medium mt-0.5">
                        {tm.pr_auc?.toFixed(3)}
                      </div>
                    </div>
                    <div className="p-2.5 bg-[var(--paper)] border border-[var(--rule)] rounded-sm">
                      <div className="text-[11px] text-[var(--ink-2)]">Recall @ low</div>
                      <div className="font-mono-num text-sm font-medium mt-0.5">
                        {tm.at_low_cutoff?.recall?.toFixed(3)}
                      </div>
                    </div>
                  </div>

                  {/* Subgroup metrics */}
                  {subs.sex && !subs.sex.note && (
                    <div className="text-xs font-mono-num text-[var(--ink-2)]">
                      Sex subgroups (test ROC-AUC):{" "}
                      {Object.entries(subs.sex).map(([k, v]) => (
                        <span key={k} className="mr-3">
                          {k}: {v.roc_auc ?? v.note} (n={v.n})
                        </span>
                      ))}
                    </div>
                  )}
                  {subs.age_band && (
                    <div className="text-xs font-mono-num text-[var(--ink-2)]">
                      Age bands (test ROC-AUC):{" "}
                      {Object.entries(subs.age_band).map(([k, v]) => (
                        <span key={k} className="mr-3">
                          {k}: {v.roc_auc ?? v.note} (n={v.n})
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className="pt-2 hairline-t">
                <h3 className="text-xs font-mono-num uppercase text-[var(--ink-2)] mb-1.5">
                  Known limits
                </h3>
                <ul className="list-disc pl-5 text-sm text-[var(--ink-2)] space-y-1">
                  {(m.known_limits || []).map((lim, i) => (
                    <li key={i}>{lim}</li>
                  ))}
                </ul>
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
