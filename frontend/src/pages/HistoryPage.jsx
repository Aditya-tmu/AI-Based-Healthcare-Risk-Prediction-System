import React, { useEffect, useState } from "react";
import { Trash2 } from "lucide-react";
import { api } from "../lib/api";
import { useI18n } from "../i18n/I18nContext";
import { RiskShapeBadge, TrendLineChart } from "../components/SignatureCharts";

export function HistoryPage({ token, models = [], onOpenAssessment, onRequireAuth }) {
  const { t } = useI18n();
  const [items, setItems] = useState([]);
  const [trends, setTrends] = useState({});
  const [filterDisease, setFilterDisease] = useState("");
  const [selectedIds, setSelectedIds] = useState([]);
  const [loading, setLoading] = useState(Boolean(token));

  const loadData = async () => {
    if (!token) return;
    setLoading(true);
    try {
      const [aRes, tRes] = await Promise.all([
        api.listAssessments(token, { disease: filterDisease, limit: 100 }),
        api.getTrends(token, filterDisease),
      ]);
      setItems(aRes.items || []);
      setTrends(tRes.trends || {});
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [token, filterDisease]);

  if (!token) {
    return (
      <div className="surface-card p-6 max-w-lg space-y-3">
        <h1 className="text-2xl">{t.history.title}</h1>
        <p className="text-sm text-[var(--ink-2)]">Sign in to see your saved assessments and trends.</p>
        <button
          type="button"
          onClick={onRequireAuth}
          className="px-4 py-2 bg-[var(--brand)] text-white text-sm rounded-sm cursor-pointer min-h-[44px]"
        >
          {t.nav.signIn}
        </button>
      </div>
    );
  }

  const toggleCompare = (id) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 2 ? [...prev, id] : [prev[1], id]
    );
  };

  const handleDelete = async (id) => {
    await api.deleteAssessment(token, id);
    setSelectedIds((prev) => prev.filter((x) => x !== id));
    await loadData();
  };

  const compared = selectedIds.map((id) => items.find((r) => r.id === id)).filter(Boolean);

  // Group items by month (YYYY-MM)
  const grouped = {};
  for (const row of items) {
    const month = (row.report_date || row.created_at || "").slice(0, 7) || "Unknown";
    grouped[month] = grouped[month] || [];
    grouped[month].push(row);
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
        <h1 className="text-3xl sm:text-4xl">{t.history.title}</h1>
        <div className="flex flex-wrap gap-2">
          {["", "diabetes", "heart", "kidney", "liver", "cancer"].map((d) => (
            <button
              key={d || "all"}
              type="button"
              onClick={() => setFilterDisease(d)}
              className={`px-3 py-1.5 text-xs rounded-full border cursor-pointer capitalize ${
                filterDisease === d
                  ? "bg-[var(--brand)] text-white border-[var(--brand)]"
                  : "border-[var(--rule)] text-[var(--ink-2)]"
              }`}
            >
              {d || t.history.all}
            </button>
          ))}
        </div>
      </div>

      {/* Per-condition trend charts */}
      {Object.keys(trends).length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {Object.entries(trends).map(([disease, pts]) => (
            <div key={disease} className="surface-card p-5 space-y-2">
              <h2 className="text-lg capitalize">{disease} trend</h2>
              <TrendLineChart points={pts} label={`${disease} estimated risk`} />
            </div>
          ))}
        </div>
      )}

      {/* Side-by-side comparison */}
      {compared.length === 2 && (
        <section className="surface-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-xl">{t.history.compareTitle}</h2>
            <button
              type="button"
              onClick={() => setSelectedIds([])}
              className="text-xs underline underline-offset-4 cursor-pointer text-[var(--ink-2)]"
            >
              Clear
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="hairline-b text-left font-mono-num text-xs text-[var(--ink-2)]">
                  <th className="py-2 pr-4">Field</th>
                  <th className="py-2 pr-4">
                    {(compared[0].report_date || compared[0].created_at || "").slice(0, 10)} ({compared[0].model_key})
                  </th>
                  <th className="py-2 pr-4">
                    {(compared[1].report_date || compared[1].created_at || "").slice(0, 10)} ({compared[1].model_key})
                  </th>
                  <th className="py-2">Difference</th>
                </tr>
              </thead>
              <tbody>
                <tr className="hairline-b font-mono-num">
                  <td className="py-2 pr-4 font-sans font-medium">Estimated risk</td>
                  <td className="py-2 pr-4">{Math.round(compared[0].risk_prob * 100)}%</td>
                  <td className="py-2 pr-4">{Math.round(compared[1].risk_prob * 100)}%</td>
                  <td className="py-2">
                    {Math.round((compared[1].risk_prob - compared[0].risk_prob) * 100)}%
                  </td>
                </tr>
                {Array.from(
                  new Set([
                    ...Object.keys(compared[0].input_values || {}),
                    ...Object.keys(compared[1].input_values || {}),
                  ])
                ).map((k) => {
                  const v0 = compared[0].input_values?.[k];
                  const v1 = compared[1].input_values?.[k];
                  const diff =
                    typeof v0 === "number" && typeof v1 === "number"
                      ? (v1 - v0).toFixed(2)
                      : "—";
                  return (
                    <tr key={k} className="hairline-b font-mono-num text-xs">
                      <td className="py-2 pr-4 font-sans">{k}</td>
                      <td className="py-2 pr-4">{v0 ?? "—"}</td>
                      <td className="py-2 pr-4">{v1 ?? "—"}</td>
                      <td className="py-2">{diff}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>
      )}

      {/* Results list grouped by month */}
      {loading ? (
        <div className="h-28 surface-card animate-pulse" />
      ) : items.length === 0 ? (
        <div className="surface-card p-6 text-sm text-[var(--ink-2)]">{t.history.empty}</div>
      ) : (
        <div className="space-y-6">
          <p className="text-xs font-mono-num text-[var(--ink-2)]">{t.history.comparePrompt}</p>
          {Object.entries(grouped).map(([month, rows]) => (
            <div key={month} className="space-y-2">
              <h2 className="font-mono-num text-xs uppercase text-[var(--ink-2)]">{month}</h2>
              <div className="hairline-t">
                {rows.map((row) => {
                  const isSel = selectedIds.includes(row.id);
                  return (
                    <div
                      key={row.id}
                      className="hairline-b py-3.5 flex flex-wrap items-center justify-between gap-3"
                    >
                      <div className="flex items-center gap-3">
                        <input
                          type="checkbox"
                          checked={isSel}
                          onChange={() => toggleCompare(row.id)}
                          aria-label={`Select ${row.disease} result for comparison`}
                          className="w-4 h-4 accent-[var(--brand)] cursor-pointer"
                        />
                        <div>
                          <div className="font-medium capitalize">
                            {row.disease}{" "}
                            <span className="font-mono-num text-xs text-[var(--ink-2)]">
                              ({row.model_key})
                            </span>
                          </div>
                          <div className="font-mono-num text-xs text-[var(--ink-2)]">
                            {(row.report_date || row.created_at || "").slice(0, 10)} · {row.source_type}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center gap-3">
                        <span className="font-mono-num text-sm font-medium">
                          {Math.round(row.risk_prob * 100)}%
                        </span>
                        <RiskShapeBadge
                          level={row.risk_level}
                          label={t.result[row.risk_level] || row.risk_level}
                        />
                        <button
                          type="button"
                          onClick={() => onOpenAssessment(row)}
                          className="text-xs px-3 py-1.5 border border-[var(--rule)] rounded-sm hover:border-[var(--brand)] cursor-pointer min-h-[36px]"
                        >
                          {t.history.viewBtn}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(row.id)}
                          aria-label={t.history.deleteBtn}
                          className="p-2 text-[var(--ink-2)] hover:text-[var(--risk-high)] cursor-pointer min-w-[36px] min-h-[36px]"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
