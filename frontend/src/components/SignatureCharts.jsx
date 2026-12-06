import React, { useState } from "react";
import { m } from "framer-motion";

/** Colour-independent risk badge: hollow circle (Low), half-circle (Medium), filled triangle (High). */
export function RiskShapeBadge({ level, label, size = "md" }) {
  const norm = (level || "low").toLowerCase();
  const colorVar =
    norm === "high"
      ? "var(--risk-high)"
      : norm === "medium"
        ? "var(--risk-mid)"
        : "var(--risk-low)";

  const textSize = size === "lg" ? "text-sm font-medium" : "text-xs font-medium";

  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full border ${textSize}`}
      style={{
        color: colorVar,
        borderColor: colorVar,
        backgroundColor: "var(--paper-2)",
      }}
    >
      <svg viewBox="0 0 14 14" className="w-3.5 h-3.5 shrink-0" aria-hidden="true">
        {norm === "low" && (
          <circle cx="7" cy="7" r="4.5" fill="none" stroke="currentColor" strokeWidth="1.75" />
        )}
        {norm === "medium" && (
          <>
            <circle cx="7" cy="7" r="4.5" fill="none" stroke="currentColor" strokeWidth="1.5" />
            <path d="M7 2.5A4.5 4.5 0 0 0 7 11.5Z" fill="currentColor" />
          </>
        )}
        {norm === "high" && <polygon points="7,2 12.2,11.5 1.8,11.5" fill="currentColor" />}
      </svg>
      <span>{label || norm}</span>
    </span>
  );
}

/** Horizontal 1px rule with three tinted zones and a spring-animated triangle marker. */
export function RiskScale({ prob, lowCutoff = 0.3, highCutoff = 0.6, level, lowReliability = false }) {
  const pct = Math.max(0, Math.min(100, Math.round((prob || 0) * 100)));
  const lowPct = Math.round(lowCutoff * 100);
  const highPct = Math.round(highCutoff * 100);

  return (
    <div className="w-full pt-7 pb-3">
      <div className="relative h-2.5 w-full rounded-sm overflow-visible border border-[var(--rule)] bg-[var(--paper)]">
        {/* Three zone tints */}
        <div
          className="absolute inset-y-0 left-0 opacity-20"
          style={{ width: `${lowPct}%`, backgroundColor: "var(--risk-low)" }}
        />
        <div
          className="absolute inset-y-0 opacity-20"
          style={{
            left: `${lowPct}%`,
            width: `${Math.max(0, highPct - lowPct)}%`,
            backgroundColor: "var(--risk-mid)",
          }}
        />
        <div
          className="absolute inset-y-0 right-0 opacity-20"
          style={{ left: `${highPct}%`, backgroundColor: "var(--risk-high)" }}
        />

        {/* Cutoff ticks */}
        <div
          className="absolute -top-1 -bottom-1 w-px bg-[var(--ink-2)]"
          style={{ left: `${lowPct}%` }}
          title={`Low cutoff ${lowPct}%`}
        />
        <div
          className="absolute -top-1 -bottom-1 w-px bg-[var(--ink-2)]"
          style={{ left: `${highPct}%` }}
          title={`High cutoff ${highPct}%`}
        />

        {/* Spring-animated marker above rule */}
        <m.div
          className="absolute -top-7 flex flex-col items-center"
          initial={{ left: "0%" }}
          animate={{ left: `${pct}%` }}
          transition={{ type: "spring", stiffness: 170, damping: 22, mass: 1 }}
          style={{ transform: "translateX(-50%)" }}
        >
          <span className="font-mono-num text-xs font-medium text-[var(--ink)] whitespace-nowrap">
            {pct}%
          </span>
          <svg viewBox="0 0 12 10" className="w-3 h-2.5" aria-hidden="true">
            <polygon
              points="6,9 1,1 11,1"
              fill={lowReliability ? "var(--paper-2)" : "var(--ink)"}
              stroke="var(--ink)"
              strokeWidth="1.5"
            />
          </svg>
        </m.div>
      </div>
      <div className="flex justify-between text-[11px] font-mono-num text-[var(--ink-2)] mt-1.5">
        <span>0%</span>
        <span>{lowPct}%</span>
        <span>{highPct}%</span>
        <span>100%</span>
      </div>
    </div>
  );
}

/** Diverging horizontal bars around a centre axis with ▲ / ▼ indicators. */
export function FactorBars({ topFactors = [], allFactors = [], showAllLabel = "Show all", showTopLabel = "Show top 5" }) {
  const [expanded, setExpanded] = useState(false);
  const items = expanded && allFactors.length ? allFactors : topFactors;

  return (
    <div className="space-y-2.5">
      {items.map((item) => {
        const isUp = item.direction === "up";
        const widthPct = Math.max(4, Math.min(100, item.relative_size || 0));
        return (
          <div key={item.field} className="grid grid-cols-12 items-center gap-2 text-sm">
            <div className="col-span-5 sm:col-span-4 truncate" title={item.label}>
              <span className="text-[var(--ink)]">{item.label}</span>
              {item.value !== null && item.value !== undefined && (
                <span className="ml-1.5 font-mono-num text-xs text-[var(--ink-2)]">
                  ({item.value}{item.unit ? ` ${item.unit}` : ""})
                </span>
              )}
            </div>
            <div className="col-span-5 sm:col-span-6 flex items-center">
              {/* Left side (lowers risk) */}
              <div className="w-1/2 flex justify-end pr-1">
                {!isUp && (
                  <div
                    className="h-2.5 rounded-l-sm"
                    style={{ width: `${widthPct}%`, backgroundColor: "var(--risk-low)" }}
                  />
                )}
              </div>
              <div className="w-px h-4 bg-[var(--rule)] shrink-0" />
              {/* Right side (raises risk) */}
              <div className="w-1/2 flex justify-start pl-1">
                {isUp && (
                  <div
                    className="h-2.5 rounded-r-sm"
                    style={{ width: `${widthPct}%`, backgroundColor: "var(--risk-high)" }}
                  />
                )}
              </div>
            </div>
            <div
              className="col-span-2 text-right font-mono-num text-xs whitespace-nowrap"
              style={{ color: isUp ? "var(--risk-high)" : "var(--risk-low)" }}
            >
              {isUp ? "▲" : "▼"} {isUp ? "+" : ""}
              {Number(item.contribution).toFixed(2)}
            </div>
          </div>
        );
      })}
      {allFactors.length > topFactors.length && (
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          className="text-xs text-[var(--brand)] underline underline-offset-4 pt-1 cursor-pointer"
        >
          {expanded ? showTopLabel : `${showAllLabel} (${allFactors.length})`}
        </button>
      )}
    </div>
  );
}

/** Reference range bar for a single lab measurement. */
export function RangeBar({ flag, labels = { above: "above range", below: "below range", normal: "in range" } }) {
  const { label, value, unit, status, normal_min, normal_max } = flag;
  if (normal_min === null || normal_max === null || typeof value !== "number") {
    return (
      <div className="flex items-center justify-between py-2 hairline-b text-sm">
        <span>{label}</span>
        <span className="font-mono-num text-xs">
          {String(value)} {status === "abnormal" ? `— ${labels.above}` : ""}
        </span>
      </div>
    );
  }

  const span = Math.max(normal_max - normal_min, 1e-6);
  const viewMin = normal_min - span * 0.5;
  const viewMax = normal_max + span * 0.5;
  const toPct = (v) => Math.max(2, Math.min(98, ((v - viewMin) / (viewMax - viewMin)) * 100));
  const bandLeft = toPct(normal_min);
  const bandRight = toPct(normal_max);
  const dotPct = toPct(value);
  const isOut = status === "high" || status === "low";

  return (
    <div className="py-2.5 hairline-b space-y-1.5">
      <div className="flex items-baseline justify-between gap-2 text-sm">
        <span className="text-[var(--ink)]">{label}</span>
        <div className="flex items-center gap-2 font-mono-num text-xs">
          <span className="text-[var(--ink)] font-medium">
            {value} {unit}
          </span>
          {isOut ? (
            <span style={{ color: "var(--risk-high)" }}>
              ({status === "high" ? labels.above : labels.below})
            </span>
          ) : (
            <span className="text-[var(--ink-2)]">({labels.normal})</span>
          )}
        </div>
      </div>
      <div className="relative h-2 w-full rounded-sm bg-[var(--paper)] border border-[var(--rule)]">
        <div
          className="absolute inset-y-0 bg-[var(--brand)] opacity-25"
          style={{ left: `${bandLeft}%`, width: `${Math.max(4, bandRight - bandLeft)}%` }}
        />
        <div
          className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 w-3 h-3 rounded-full"
          style={{
            left: `${dotPct}%`,
            backgroundColor: isOut ? "var(--risk-high)" : "var(--brand)",
            boxShadow: isOut ? "0 0 0 2px var(--paper-2), 0 0 0 3.5px var(--risk-high)" : "none",
          }}
        />
      </div>
      <div className="flex justify-between font-mono-num text-[11px] text-[var(--ink-2)]">
        <span>
          Ref: {normal_min}–{normal_max} {unit}
        </span>
      </div>
    </div>
  );
}

/** Lightweight custom SVG line chart with accessible summary text. */
export function TrendLineChart({ points = [], label = "Estimated risk (%)" }) {
  if (!points.length) return null;
  const width = 460;
  const height = 160;
  const padL = 36;
  const padR = 16;
  const padT = 16;
  const padB = 28;
  const innerW = width - padL - padR;
  const innerH = height - padT - padB;

  const coords = points.map((pt, idx) => {
    const x =
      points.length === 1
        ? padL + innerW / 2
        : padL + (idx / (points.length - 1)) * innerW;
    const yVal = Math.max(0, Math.min(100, (pt.risk_prob || 0) * 100));
    const y = padT + innerH - (yVal / 100) * innerH;
    return { x, y, yVal: Math.round(yVal), date: pt.date || "" };
  });

  const pathD = coords.map((c, i) => `${i === 0 ? "M" : "L"} ${c.x} ${c.y}`).join(" ");
  const summaryText =
    coords.length >= 2
      ? `${label} moved from ${coords[0].yVal}% on ${coords[0].date} to ${coords[coords.length - 1].yVal}% on ${coords[coords.length - 1].date}.`
      : `${label}: ${coords[0].yVal}% on ${coords[0].date}.`;

  return (
    <div>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full h-auto overflow-visible"
        role="img"
        aria-label={summaryText}
      >
        {[0, 50, 100].map((tick) => {
          const y = padT + innerH - (tick / 100) * innerH;
          return (
            <g key={tick}>
              <line x1={padL} y1={y} x2={width - padR} y2={y} stroke="var(--rule)" strokeWidth="1" />
              <text
                x={padL - 6}
                y={y + 3}
                textAnchor="end"
                fontSize="10"
                fill="var(--ink-2)"
                fontFamily="var(--font-mono)"
              >
                {tick}%
              </text>
            </g>
          );
        })}
        {coords.length > 1 && (
          <path d={pathD} fill="none" stroke="var(--brand)" strokeWidth="2" strokeLinecap="round" />
        )}
        {coords.map((c, i) => (
          <g key={i}>
            <circle cx={c.x} cy={c.y} r="4" fill="var(--paper-2)" stroke="var(--brand)" strokeWidth="2" />
            {(i === 0 || i === coords.length - 1 || coords.length <= 5) && (
              <text
                x={c.x}
                y={height - 6}
                textAnchor="middle"
                fontSize="10"
                fill="var(--ink-2)"
                fontFamily="var(--font-mono)"
              >
                {c.date.slice(5)}
              </text>
            )}
          </g>
        ))}
      </svg>
      <p className="sr-only">{summaryText}</p>
    </div>
  );
}

/** Tiny inline sparkline for Dashboard condition tiles. */
export function Sparkline({ values = [] }) {
  if (values.length < 2) return null;
  const w = 72;
  const h = 22;
  const coords = values.map((v, i) => {
    const x = (i / (values.length - 1)) * (w - 4) + 2;
    const y = h - 2 - Math.max(0, Math.min(1, v)) * (h - 4);
    return `${x},${y}`;
  });
  return (
    <svg viewBox={`0 0 ${w} ${h}`} className="w-[72px] h-[22px]" aria-hidden="true">
      <polyline
        fill="none"
        stroke="var(--brand)"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
        points={coords.join(" ")}
      />
    </svg>
  );
}

/** Plain storage meter bar (no percentage rings). */
export function StorageMeter({ totalKb = 0, label = "kept files", capKb = 51200 }) {
  const pct = Math.min(100, Math.max(totalKb > 0 ? 2 : 0, (totalKb / capKb) * 100));
  const formatted = totalKb >= 1024 ? `${(totalKb / 1024).toFixed(1)} MB` : `${totalKb} KB`;
  return (
    <div className="space-y-1.5">
      <div className="flex justify-between text-xs font-mono-num text-[var(--ink-2)]">
        <span>
          {formatted} {label}
        </span>
      </div>
      <div className="h-1.5 w-full bg-[var(--paper)] border border-[var(--rule)] rounded-sm overflow-hidden">
        <div className="h-full bg-[var(--brand)]" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
