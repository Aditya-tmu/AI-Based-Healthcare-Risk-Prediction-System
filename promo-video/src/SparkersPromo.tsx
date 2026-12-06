import React from "react";
import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CameraMotionBlur } from "@remotion/motion-blur";
import { COLORS, EASE_IN_OUT, EASE_OUT, SHOTS, fontFamily } from "./theme";
import { BurnedCaptions, FeatureBadge, PaperGrainGrade } from "./components/Overlays";
import { AppWindow } from "./components/AppWindow";

const SparkersSvgMark: React.FC<{ progress?: number; size?: number }> = ({
  progress = 1,
  size = 64,
}) => {
  const dashOffset = (1 - progress) * 180;
  return (
    <svg width={size * 1.5} height={size} viewBox="0 0 48 32" fill="none">
      <path
        d="M2 18H13L17 7L22 25L26.5 15L30 18H37M41 10V22M35 16H47"
        stroke={COLORS.teal}
        strokeWidth="2.4"
        strokeLinecap="round"
        strokeLinejoin="round"
        strokeDasharray="180"
        strokeDashoffset={dashOffset}
      />
    </svg>
  );
};

/* ---------------- Shot 1: Hook (0:00 - 0:04) ---------------- */
const ShotHook: React.FC<{ isVertical: boolean }> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const titleIn = interpolate(frame, [0, 14], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });
  const subIn = interpolate(frame, [12, 28], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });
  const lineDraw = interpolate(frame, [6, 52], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const exitSlide = interpolate(frame, [108, 120], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.paper,
        padding: isVertical ? "140px 80px" : "96px 110px",
        justifyContent: "center",
        transform: `translateY(${-exitSlide * 24}px)`,
        opacity: 1 - exitSlide * 0.35,
      }}
    >
      <div style={{ maxWidth: isVertical ? 900 : 1280 }}>
        <div style={{ marginBottom: 26 }}>
          <SparkersSvgMark progress={lineDraw} size={isVertical ? 56 : 52} />
        </div>
        <div style={{ overflow: "hidden" }}>
          <h1
            style={{
              fontFamily,
              fontWeight: 600,
              fontSize: isVertical ? 92 : 112,
              lineHeight: 0.96,
              letterSpacing: "-0.03em",
              color: COLORS.ink,
              margin: 0,
              transform: `translateY(${(1 - titleIn) * 100}%)`,
            }}
          >
            Sparkers Health
          </h1>
        </div>
        <div
          style={{
            height: 3,
            width: `${lineDraw * (isVertical ? 720 : 880)}px`,
            backgroundColor: COLORS.teal,
            marginTop: 28,
            marginBottom: 28,
          }}
        />
        <p
          style={{
            fontFamily,
            fontWeight: 400,
            fontSize: isVertical ? 44 : 48,
            lineHeight: 1.2,
            color: COLORS.ink,
            margin: 0,
            opacity: subIn,
            transform: `translateY(${(1 - subIn) * 20}px)`,
          }}
        >
          Your lab report, read carefully.
        </p>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- Shot 2: Problem (0:04 - 0:09) ---------------- */
const ShotProblem: React.FC<{ isVertical: boolean }> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const enter = interpolate(frame, [0, 18], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });
  const scanPos = interpolate(frame, [24, 125], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });

  const rows = [
    { name: "2-Hr OGTT Glucose", val: "158 mg/dL", flag: "70 - 139" },
    { name: "Serum Creatinine", val: "1.4 mg/dL", flag: "0.7 - 1.3" },
    { name: "SGPT (ALT)", val: "58 U/L", flag: "10 - 55" },
    { name: "Total Cholesterol", val: "238 mg/dL", flag: "< 200" },
    { name: "Hemoglobin", val: "11.8 g/dL", flag: "13.5 - 17.5" },
  ];

  const activeRow = Math.min(rows.length - 1, Math.floor(scanPos * rows.length));

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.paper,
        padding: isVertical ? "120px 80px 180px" : "90px 110px 120px",
        display: "flex",
        flexDirection: isVertical ? "column" : "row",
        alignItems: isVertical ? "stretch" : "center",
        justifyContent: "space-between",
        gap: isVertical ? 48 : 64,
      }}
    >
      <div
        style={{
          flex: isVertical ? "0 0 auto" : "1 1 42%",
          opacity: enter,
          transform: `translateY(${(1 - enter) * 24}px)`,
        }}
      >
        <div
          style={{
            fontFamily,
            fontWeight: 600,
            fontSize: 18,
            letterSpacing: "0.08em",
            textTransform: "uppercase",
            color: COLORS.teal,
            marginBottom: 16,
          }}
        >
          The Problem
        </div>
        <h2
          style={{
            fontFamily,
            fontWeight: 600,
            fontSize: isVertical ? 60 : 64,
            lineHeight: 1.05,
            letterSpacing: "-0.025em",
            color: COLORS.ink,
            margin: 0,
          }}
        >
          Raw numbers.
          <br />
          Zero context.
        </h2>
        <p
          style={{
            fontFamily,
            fontWeight: 400,
            fontSize: isVertical ? 28 : 26,
            lineHeight: 1.45,
            color: "rgba(16, 26, 40, 0.78)",
            marginTop: 24,
          }}
        >
          Printed lab sheets leave patients guessing which markers matter most.
        </p>
      </div>

      {/* Stylized lab sheet */}
      <div
        style={{
          flex: isVertical ? "1 1 auto" : "1 1 54%",
          backgroundColor: COLORS.paper,
          border: `1.5px solid rgba(16, 26, 40, 0.22)`,
          borderRadius: 6,
          padding: isVertical ? "32px 30px" : "34px 40px",
          boxShadow: "0 18px 46px rgba(16, 26, 40, 0.08)",
          opacity: enter,
          transform: `scale(${0.96 + enter * 0.04})`,
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            paddingBottom: 14,
            marginBottom: 14,
            borderBottom: `1.5px solid ${COLORS.ink}`,
            fontFamily,
            fontWeight: 600,
            fontSize: 16,
            color: COLORS.ink,
            letterSpacing: "0.06em",
            textTransform: "uppercase",
          }}
        >
          <span>Diagnostic Panel</span>
          <span>Value / Ref</span>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {rows.map((r, i) => {
            const isHighlighted = i === activeRow;
            return (
              <div
                key={r.name}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  alignItems: "center",
                  padding: "14px 16px",
                  borderRadius: 4,
                  border: isHighlighted
                    ? `2px solid ${COLORS.teal}`
                    : "1px solid rgba(16, 26, 40, 0.12)",
                  backgroundColor: isHighlighted ? "rgba(11, 114, 112, 0.08)" : "transparent",
                  fontFamily,
                  fontVariantNumeric: "tabular-nums",
                }}
              >
                <span style={{ fontWeight: isHighlighted ? 600 : 400, fontSize: 22, color: COLORS.ink }}>
                  {r.name}
                </span>
                <div style={{ textAlign: "right" }}>
                  <span style={{ fontWeight: 600, fontSize: 22, color: COLORS.ink }}>{r.val}</span>
                  <span
                    style={{
                      marginLeft: 14,
                      fontWeight: 400,
                      fontSize: 16,
                      color: "rgba(16, 26, 40, 0.58)",
                    }}
                  >
                    ({r.flag})
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- Shot 3: Solution Reveal (0:09 - 0:14) ---------------- */
const ShotSolution: React.FC<{ isVertical: boolean }> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const pushIn = interpolate(frame, [0, 22], [0.88, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });
  const driftZoom = interpolate(frame, [22, 150], [1.0, 1.08], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const opacity = interpolate(frame, [0, 14], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.paper,
        padding: isVertical ? "140px 80px 220px" : "60px 110px 100px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: isVertical ? "center" : "space-between",
        gap: isVertical ? 54 : 0,
      }}
    >
      <div style={{ width: "100%", maxWidth: isVertical ? 920 : 1580 }}>
        <FeatureBadge
          tag="SOLUTION"
          title="Five conditions. Calibrated screening."
          isVertical={isVertical}
        />
      </div>

      <div
        style={{
          opacity,
          transform: `scale(${pushIn})`,
          display: "flex",
          justifyContent: "center",
        }}
      >
        <AppWindow screenshot="landing-hero.png" zoom={driftZoom} isVertical={isVertical} />
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- Shot 4: Feature 1 — Report Extraction & Confirm (0:14 - 0:20) ---------------- */
const ShotFeature1: React.FC<{ isVertical: boolean }> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const zoom = interpolate(frame, [0, 180], [1.0, 1.18], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const panX = interpolate(frame, [0, 180], [0, -6.5], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const panY = interpolate(frame, [0, 180], [0, -4.5], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });

  // Realistic cursor glides to Blood sugar (158) field & clicks at f=42, then to Source line at f=108
  const cursorX = interpolate(frame, [10, 42, 108, 160], [24, 55, 26, 62], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const cursorY = interpolate(frame, [10, 42, 108, 160], [32, 42, 77, 58], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const click1 = frame >= 42 && frame <= 60 ? (frame - 42) / 18 : 0;
  const click2 = frame >= 108 && frame <= 126 ? (frame - 108) / 18 : 0;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.paper,
        padding: isVertical ? "140px 80px 220px" : "60px 110px 100px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: isVertical ? "center" : "space-between",
        gap: isVertical ? 54 : 0,
      }}
    >
      <div style={{ width: "100%", maxWidth: isVertical ? 920 : 1580 }}>
        <FeatureBadge
          tag="01"
          title="Read PDFs & photos — verify before predicting"
          isVertical={isVertical}
        />
      </div>

      <AppWindow
        screenshot="confirm-values.png"
        zoom={zoom}
        panX={panX}
        panY={panY}
        highlight={{ xPct: 44, yPct: 29, wPct: 46, hPct: 46, opacity: frame > 25 ? 1 : 0 }}
        cursor={{ xPct: cursorX, yPct: cursorY, clickProgress: Math.max(click1, click2) }}
        isVertical={isVertical}
      />
    </AbsoluteFill>
  );
};

/* ---------------- Shot 5: Feature 2 — Explained Risk & What-If (0:20 - 0:26) ---------------- */
const ShotFeature2: React.FC<{ isVertical: boolean }> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const showWhatIf = frame >= 90;
  const screenshot = showWhatIf ? "result-whatif.png" : "result-top.png";

  const zoom = interpolate(frame, [0, 90, 91, 180], [1.02, 1.14, 1.04, 1.15], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const panY = interpolate(frame, [0, 90, 91, 180], [0, -5, 2, -4], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });

  // Cursor inspects RiskScale, then drags Blood Sugar What-If slider right
  const cursorX = interpolate(frame, [20, 84, 100, 132, 165], [30, 48, 59, 69, 73], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const cursorY = interpolate(
    frame,
    [20, 84, 100, 132, 165],
    isVertical ? [34, 42, 60, 60, 60] : [40, 48, 84, 84, 84],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: EASE_IN_OUT,
    }
  );
  const click1 = frame >= 84 && frame <= 100 ? (frame - 84) / 16 : 0;
  const click2 = frame >= 132 && frame <= 148 ? (frame - 132) / 16 : 0;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.paper,
        padding: isVertical ? "140px 80px 220px" : "60px 110px 100px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: isVertical ? "center" : "space-between",
        gap: isVertical ? 54 : 0,
      }}
    >
      <div style={{ width: "100%", maxWidth: isVertical ? 920 : 1580 }}>
        <FeatureBadge
          tag="02"
          title="Calibrated risk scale, factor bars & live What-If"
          isVertical={isVertical}
        />
      </div>

      <AppWindow
        screenshot={screenshot}
        zoom={zoom}
        panY={panY}
        highlight={
          showWhatIf
            ? { xPct: 10, yPct: isVertical ? 49 : 71, wPct: 80, hPct: isVertical ? 23 : 27, opacity: 1 }
            : { xPct: 10, yPct: isVertical ? 22 : 30, wPct: 80, hPct: isVertical ? 28 : 38, opacity: 1 }
        }
        cursor={{ xPct: cursorX, yPct: cursorY, clickProgress: Math.max(click1, click2) }}
        isVertical={isVertical}
      />
    </AbsoluteFill>
  );
};

/* ---------------- Shot 6: Feature 3 — Trends, Hindi & Privacy (0:26 - 0:32) ---------------- */
const ShotFeature3: React.FC<{ isVertical: boolean }> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const screenshot =
    frame < 75 ? "model-facts.png" : frame < 135 ? "hindi-facts.png" : "settings.png";

  const zoom = interpolate(frame, [0, 180], [1.0, 1.12], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const panX = interpolate(frame, [0, 180], [0, -3], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });

  // Cursor moves to EN|हिं toggle at f=75 (28.5s), then to Settings at f=126 (30.2s)
  const cursorX = interpolate(frame, [10, 75, 126, 165], [50, 74, 59, 44], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const cursorY = interpolate(frame, [10, 75, 126, 165], [40, 3.8, 3.8, 45], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const click1 = frame >= 75 && frame <= 92 ? (frame - 75) / 17 : 0;
  const click2 = frame >= 126 && frame <= 143 ? (frame - 126) / 17 : 0;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.paper,
        padding: isVertical ? "140px 80px 220px" : "60px 110px 100px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: isVertical ? "center" : "space-between",
        gap: isVertical ? 54 : 0,
      }}
    >
      <div style={{ width: "100%", maxWidth: isVertical ? 920 : 1580 }}>
        <FeatureBadge
          tag="03"
          title="Model transparency, Hindi UI & data erasure"
          isVertical={isVertical}
        />
      </div>

      <AppWindow
        screenshot={screenshot}
        zoom={zoom}
        panX={panX}
        cursor={{ xPct: cursorX, yPct: cursorY, clickProgress: Math.max(click1, click2) }}
        isVertical={isVertical}
      />
    </AbsoluteFill>
  );
};

/* ---------------- Shot 7: Architecture & Tech Stack (0:32 - 0:36) ---------------- */
const ShotArchitecture: React.FC<{ isVertical: boolean }> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const nodes = [
    {
      step: "FRONTEND",
      title: "Vite + React + Tailwind",
      items: ["Dynamic forms from API", "Browser image compression", "EN / HI bilingual UI"],
    },
    {
      step: "BACKEND & LOCAL ML",
      title: "Python FastAPI",
      items: ["scikit-learn + LightGBM", "pdfplumber + Tesseract OCR", "In-memory extraction"],
    },
    {
      step: "DATABASE & AUTH",
      title: "Supabase",
      items: ["ES256 Auth + PostgreSQL RLS", "Private 2 MB bucket", "30-day auto-expiry"],
    },
  ];

  const flowProgress = interpolate(frame, [16, 98], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.paper,
        padding: isVertical ? "110px 80px 180px" : "76px 110px 110px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        gap: isVertical ? 40 : 54,
      }}
    >
      <div>
        <FeatureBadge
          tag="STACK"
          title="Local ML inference. Zero hosted model API."
          isVertical={isVertical}
        />
      </div>

      <div
        style={{
          display: "flex",
          flexDirection: isVertical ? "column" : "row",
          alignItems: "center",
          justifyContent: "space-between",
          gap: isVertical ? 24 : 20,
        }}
      >
        {nodes.map((node, idx) => {
          const cardIn = interpolate(frame, [idx * 10, idx * 10 + 18], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: EASE_OUT,
          });
          return (
            <React.Fragment key={node.step}>
              <div
                style={{
                  flex: 1,
                  width: isVertical ? "100%" : "auto",
                  border: `1.5px solid ${idx === 1 ? COLORS.teal : "rgba(16, 26, 40, 0.22)"}`,
                  borderRadius: 6,
                  padding: isVertical ? "28px 30px" : "34px 30px",
                  backgroundColor: idx === 1 ? "rgba(11, 114, 112, 0.06)" : COLORS.paper,
                  opacity: cardIn,
                  transform: `translateY(${(1 - cardIn) * 24}px)`,
                }}
              >
                <div
                  style={{
                    fontFamily,
                    fontWeight: 600,
                    fontSize: 15,
                    letterSpacing: "0.08em",
                    color: COLORS.teal,
                    marginBottom: 10,
                  }}
                >
                  {node.step}
                </div>
                <div
                  style={{
                    fontFamily,
                    fontWeight: 600,
                    fontSize: isVertical ? 34 : 30,
                    color: COLORS.ink,
                    marginBottom: 16,
                  }}
                >
                  {node.title}
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
                  {node.items.map((it) => (
                    <div
                      key={it}
                      style={{
                        fontFamily,
                        fontWeight: 400,
                        fontSize: isVertical ? 22 : 20,
                        color: "rgba(16, 26, 40, 0.8)",
                      }}
                    >
                      · {it}
                    </div>
                  ))}
                </div>
              </div>

              {idx < 2 && (
                <div
                  style={{
                    width: isVertical ? 4 : 76,
                    height: isVertical ? 38 : 4,
                    backgroundColor: "rgba(16, 26, 40, 0.16)",
                    position: "relative",
                    overflow: "hidden",
                    flexShrink: 0,
                  }}
                >
                  <div
                    style={{
                      position: "absolute",
                      inset: 0,
                      backgroundColor: COLORS.teal,
                      transformOrigin: isVertical ? "top" : "left",
                      transform: isVertical
                        ? `scaleY(${flowProgress})`
                        : `scaleX(${flowProgress})`,
                    }}
                  />
                </div>
              )}
            </React.Fragment>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- Shot 8: Closing (0:36 - 0:40) ---------------- */
const ShotClosing: React.FC<{ isVertical: boolean }> = ({ isVertical }) => {
  const frame = useCurrentFrame();
  const enter = interpolate(frame, [0, 18], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.paper,
        padding: isVertical ? "120px 80px 180px" : "90px 110px 120px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        textAlign: "center",
      }}
    >
      <div
        style={{
          opacity: enter,
          transform: `scale(${0.95 + enter * 0.05})`,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 20,
        }}
      >
        <SparkersSvgMark progress={1} size={isVertical ? 72 : 68} />
        <h2
          style={{
            fontFamily,
            fontWeight: 600,
            fontSize: isVertical ? 76 : 88,
            letterSpacing: "-0.03em",
            color: COLORS.ink,
            margin: 0,
          }}
        >
          Sparkers Health
        </h2>
        <p
          style={{
            fontFamily,
            fontWeight: 400,
            fontSize: isVertical ? 32 : 34,
            color: COLORS.teal,
            margin: 0,
          }}
        >
          Screening support — not a diagnosis.
        </p>
        <div
          style={{
            height: 1.5,
            width: 320,
            backgroundColor: "rgba(16, 26, 40, 0.2)",
            margin: "12px 0",
          }}
        />
        <p
          style={{
            fontFamily,
            fontWeight: 600,
            fontSize: isVertical ? 26 : 24,
            color: COLORS.ink,
            margin: 0,
          }}
        >
          Built by Aditya Kumar & Akshat Saxena
        </p>
        <p
          style={{
            fontFamily,
            fontWeight: 400,
            fontSize: isVertical ? 22 : 20,
            color: "rgba(16, 26, 40, 0.72)",
            margin: 0,
          }}
        >
          hpaditya87857@gmail.com · 7505762707
        </p>
      </div>
    </AbsoluteFill>
  );
};

/* ---------------- Main Composition ---------------- */
export const SparkersPromo: React.FC<{
  orientation?: "landscape" | "vertical";
  withAudio?: boolean;
}> = ({ orientation = "landscape", withAudio = true }) => {
  const { width, height } = useVideoConfig();
  const isVertical = orientation === "vertical" || height > width;

  return (
    <AbsoluteFill style={{ backgroundColor: COLORS.paper }}>
      {withAudio && <Audio src={staticFile("audio/master-audio.mp3")} />}

      <Sequence from={SHOTS.hook.from} durationInFrames={SHOTS.hook.duration}>
        <ShotHook isVertical={isVertical} />
      </Sequence>

      <Sequence from={SHOTS.problem.from} durationInFrames={SHOTS.problem.duration}>
        <ShotProblem isVertical={isVertical} />
      </Sequence>

      <Sequence from={SHOTS.solution.from} durationInFrames={SHOTS.solution.duration}>
        <CameraMotionBlur samples={6} shutterAngle={140}>
          <ShotSolution isVertical={isVertical} />
        </CameraMotionBlur>
      </Sequence>

      <Sequence from={SHOTS.feature1.from} durationInFrames={SHOTS.feature1.duration}>
        <ShotFeature1 isVertical={isVertical} />
      </Sequence>

      <Sequence from={SHOTS.feature2.from} durationInFrames={SHOTS.feature2.duration}>
        <ShotFeature2 isVertical={isVertical} />
      </Sequence>

      <Sequence from={SHOTS.feature3.from} durationInFrames={SHOTS.feature3.duration}>
        <ShotFeature3 isVertical={isVertical} />
      </Sequence>

      <Sequence from={SHOTS.arch.from} durationInFrames={SHOTS.arch.duration}>
        <ShotArchitecture isVertical={isVertical} />
      </Sequence>

      <Sequence from={SHOTS.closing.from} durationInFrames={SHOTS.closing.duration}>
        <ShotClosing isVertical={isVertical} />
      </Sequence>

      <BurnedCaptions isVertical={isVertical} />
      <PaperGrainGrade />
    </AbsoluteFill>
  );
};
