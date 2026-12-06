import React from "react";
import { Img, staticFile } from "remotion";
import { COLORS, fontFamily } from "../theme";
import { RealisticCursor } from "./Overlays";

interface HighlightBox {
  xPct: number;
  yPct: number;
  wPct: number;
  hPct: number;
  opacity?: number;
}

export const AppWindow: React.FC<{
  screenshot: string;
  zoom?: number;
  panX?: number;
  panY?: number;
  tiltX?: number;
  tiltY?: number;
  highlight?: HighlightBox;
  cursor?: { xPct: number; yPct: number; clickProgress?: number };
  isVertical?: boolean;
}> = ({
  screenshot,
  zoom = 1,
  panX = 0,
  panY = 0,
  highlight,
  cursor,
  isVertical = false,
}) => {
  const frameW = isVertical ? 920 : 1580;
  const frameH = isVertical ? 611 : 730;

  return (
    <div
      style={{
        width: frameW,
        height: frameH,
        borderRadius: 8,
        border: `1.5px solid rgba(16, 26, 40, 0.2)`,
        backgroundColor: COLORS.paper,
        boxShadow: "0 24px 60px rgba(16, 26, 40, 0.14)",
        overflow: "hidden",
        display: "flex",
        flexDirection: "column",
        position: "relative",
      }}
    >
      {/* Minimal browser chrome */}
      <div
        style={{
          height: 36,
          borderBottom: "1px solid rgba(16, 26, 40, 0.14)",
          backgroundColor: COLORS.paper,
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0 16px",
          flexShrink: 0,
        }}
      >
        <div style={{ display: "flex", gap: 7 }}>
          {[0, 1, 2].map((d) => (
            <span
              key={d}
              style={{
                width: 9,
                height: 9,
                borderRadius: "50%",
                border: "1.2px solid rgba(16, 26, 40, 0.35)",
              }}
            />
          ))}
        </div>
        <span
          style={{
            fontFamily,
            fontWeight: 400,
            fontSize: 13,
            color: "rgba(16, 26, 40, 0.6)",
          }}
        >
          localhost:5173 · Sparkers Health
        </span>
        <span style={{ width: 32 }} />
      </div>

      {/* Viewport with smooth camera zoom + pan */}
      <div style={{ flex: 1, position: "relative", overflow: "hidden", backgroundColor: COLORS.paper }}>
        <div
          style={{
            width: "100%",
            height: "100%",
            position: "relative",
            transform: `scale(${zoom}) translate(${panX}%, ${panY}%)`,
            transformOrigin: "center center",
          }}
        >
          <Img
            src={staticFile(`screenshots/${screenshot}`)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: isVertical ? "cover" : "cover",
              objectPosition: "top center",
              filter: "contrast(1.02) saturate(1.03)",
            }}
          />

          {highlight && (highlight.opacity ?? 1) > 0 && (
            <div
              style={{
                position: "absolute",
                left: `${highlight.xPct}%`,
                top: `${highlight.yPct}%`,
                width: `${highlight.wPct}%`,
                height: `${highlight.hPct}%`,
                border: `3px solid ${COLORS.teal}`,
                backgroundColor: "rgba(11, 114, 112, 0.10)",
                borderRadius: 4,
                opacity: highlight.opacity ?? 1,
                pointerEvents: "none",
              }}
            />
          )}

          {cursor && (
            <RealisticCursor
              x={(cursor.xPct / 100) * frameW}
              y={(cursor.yPct / 100) * (frameH - 36)}
              clickProgress={cursor.clickProgress}
            />
          )}
        </div>
      </div>
    </div>
  );
};
