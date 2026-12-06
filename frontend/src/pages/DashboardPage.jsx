import React, { useEffect, useState } from "react";
import { ArrowRight } from "lucide-react";
import { api } from "../lib/api";
import { useI18n } from "../i18n/I18nContext";
import { ConditionGlyph } from "../components/OrganGlyphs";
import { RiskShapeBadge, Sparkline, StorageMeter } from "../components/SignatureCharts";

const CONDITIONS = [
  { disease: "diabetes", title: "Diabetes", defaultKey: "diabetes_lab", subtitle: "Lab values (OGTT) or lifestyle questionnaire" },
  { disease: "heart", title: "Heart disease", defaultKey: "heart", subtitle: "Blood pressure, cholesterol, ECG and stress values" },
  { disease: "kidney", title: "Kidney disease", defaultKey: "kidney", subtitle: "Creatinine, urea, hemoglobin, urine findings" },
  { disease: "liver", title: "Liver disease", defaultKey: "liver", subtitle: "Bilirubin, ALP, SGPT, SGOT, protein and albumin" },
  { disease: "cancer", title: "Breast tumour (FNA)", defaultKey: "cancer_breast", subtitle: "Cell-nucleus measurements from a pathology report" },
];

export function DashboardPage({ token, onStartCheck, onOpenAssessment, onNavigate }) {
  const { t } = useI18n();
  const [assessments, setAssessments] = useState([]);
  const [storage, setStorage] = useState({ total_kb: 0, assessment_count: 0 });
  const [loading, setLoading] = useState(Boolean(token));

  useEffect(() => {
    let active = true;
    if (!token) {
      setLoading(false);
      return;
    }
    Promise.all([
      api.listAssessments(token, { limit: 100 }).catch(() => ({ items: [] })),
      api.getStorage(token).catch(() => ({ total_kb: 0, assessment_count: 0 })),
    ]).then(([aRes, sRes]) => {
      if (!active) return;
      setAssessments(aRes.items || []);
      setStorage(sRes || { total_kb: 0, assessment_count: 0 });
      setLoading(false);
    });
    return () => {
      active = false;
    };
  }, [token]);

  const byDisease = {};
  for (const row of assessments) {
    byDisease[row.disease] = byDisease[row.disease] || [];
    byDisease[row.disease].push(row);
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl sm:text-4xl">{t.dashboard.title}</h1>
          <p className="text-[var(--ink-2)] mt-1">{t.dashboard.subtitle}</p>
        </div>
        <button
          type="button"
          onClick={() => onStartCheck()}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-[var(--brand)] text-white rounded-sm text-sm font-medium cursor-pointer min-h-[44px] self-start"
        >
          <span>{t.dashboard.startCheck}</span>
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {loading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="h-16 bg-[var(--paper-2)] border border-[var(--rule)] rounded-sm animate-pulse" />
          ))}
        </div>
      ) : (
        <>
          {assessments.length === 0 && (
            <div className="surface-card p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <p className="text-sm text-[var(--ink-2)]">{t.dashboard.empty}</p>
              <button
                type="button"
                onClick={() => onStartCheck()}
                className="text-sm font-medium text-[var(--brand)] underline underline-offset-4 cursor-pointer self-start"
              >
                {t.dashboard.startCheck}
              </button>
            </div>
          )}

          <div className="hairline-t">
            {CONDITIONS.map((cond) => {
              const rows = byDisease[cond.disease] || [];
              const latest = rows[0];
              const sparkValues = rows
                .slice(0, 8)
                .reverse()
                .map((r) => r.risk_prob);
              const levelLabel = latest
                ? t.result[latest.risk_level] || latest.risk_level
                : null;

              return (
                <div
                  key={cond.disease}
                  className="hairline-b py-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
                >
                  <div className="flex items-start sm:items-center gap-4">
                    <div className="p-2.5 surface-card text-[var(--brand)] shrink-0">
                      <ConditionGlyph disease={cond.disease} className="w-6 h-6" />
                    </div>
                    <div>
                      <h2 className="text-xl font-display">{cond.title}</h2>
                      <p className="text-xs text-[var(--ink-2)] mt-0.5">{cond.subtitle}</p>
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-4 sm:gap-6">
                    {latest ? (
                      <>
                        <Sparkline values={sparkValues} />
                        <div className="text-right">
                          <div className="flex items-center gap-2 justify-end">
                            <span className="font-mono-num text-sm font-medium">
                              {Math.round(latest.risk_prob * 100)}%
                            </span>
                            <RiskShapeBadge level={latest.risk_level} label={levelLabel} />
                          </div>
                          <p className="font-mono-num text-[11px] text-[var(--ink-2)] mt-1">
                            {t.dashboard.lastChecked}: {(latest.report_date || latest.created_at || "").slice(0, 10)}
                          </p>
                        </div>
                        <button
                          type="button"
                          onClick={() => onOpenAssessment(latest)}
                          className="text-xs px-3 py-1.5 border border-[var(--rule)] rounded-sm hover:border-[var(--brand)] cursor-pointer min-h-[36px]"
                        >
                          {t.history.viewBtn}
                        </button>
                      </>
                    ) : (
                      <span className="font-mono-num text-xs text-[var(--ink-2)]">
                        {t.dashboard.neverChecked}
                      </span>
                    )}

                    <button
                      type="button"
                      onClick={() => onStartCheck(cond.defaultKey)}
                      className="text-xs px-3 py-1.5 bg-[var(--paper-2)] border border-[var(--rule)] hover:border-[var(--brand)] text-[var(--ink)] rounded-sm cursor-pointer min-h-[36px]"
                    >
                      {t.nav.newCheck}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      )}

      {token && (
        <div className="pt-4 max-w-sm">
          <StorageMeter totalKb={storage.total_kb || 0} label={t.dashboard.storageLabel} />
          <button
            type="button"
            onClick={() => onNavigate("settings")}
            className="text-xs text-[var(--ink-2)] underline underline-offset-4 mt-1.5 cursor-pointer"
          >
            {t.nav.settings}
          </button>
        </div>
      )}
    </div>
  );
}
