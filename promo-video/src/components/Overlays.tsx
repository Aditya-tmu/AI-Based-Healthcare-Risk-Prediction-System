import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { CAPTIONS, COLORS, EASE_IN_OUT, EASE_OUT, fontFamily } from "../theme";

/** Subtle warm film/paper grain & color grade */
export const PaperGrainGrade: React.FC = () => {
  return (
    <AbsoluteFill
      style={{
        pointerEvents: "none",
        backgroundImage:
          "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='128' height='128'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.85' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='128' height='128' filter='url(%23n)' opacity='0.04'/%3E%3C/svg%3E\")",
        mixBlendMode: "multiply",
      }}
    />
  );
};

/** Burned-in captions anchored inside safe margin (>= 80px) */
export const BurnedCaptions: React.FC<{ isVertical?: boolean }> = ({ isVertical = false }) => {
  const frame = useCurrentFrame();
  const active = CAPTIONS.find((c) => frame >= c.from && frame <= c.to);
  if (!active) return null;

  const fadeIn = interpolate(frame, [active.from, active.from + 6], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });
  const fadeOut = interpolate(frame, [active.to - 6, active.to], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_IN_OUT,
  });
  const opacity = Math.min(fadeIn, fadeOut);

  return (
    <div
      style={{
        position: "absolute",
        left: 80,
        right: 80,
        bottom: isVertical ? 110 : 52,
        display: "flex",
        justifyContent: "center",
        pointerEvents: "none",
        opacity,
      }}
    >
      <div
        style={{
          fontFamily,
          fontWeight: 400,
          fontSize: isVertical ? 30 : 26,
          lineHeight: 1.35,
          color: COLORS.paper,
          backgroundColor: "rgba(16, 26, 40, 0.92)",
          padding: isVertical ? "14px 24px" : "10px 22px",
          borderRadius: 4,
          borderLeft: `4px solid ${COLORS.teal}`,
          maxWidth: isVertical ? 880 : 1100,
          textAlign: "center",
        }}
      >
        {active.text}
      </div>
    </div>
  );
};

/** Realistic pointer cursor with optional click ring */
export const RealisticCursor: React.FC<{
  x: number;
  y: number;
  clickProgress?: number; // 0..1 when clicking
  visible?: boolean;
}> = ({ x, y, clickProgress = 0, visible = true }) => {
  if (!visible) return null;
  const pressScale = clickProgress > 0 && clickProgress < 0.4 ? 0.88 : 1;
  const ringOpacity = clickProgress > 0 ? Math.max(0, 1 - clickProgress) : 0;
  const ringScale = 0.4 + clickProgress * 1.4;

  return (
    <div
      style={{
        position: "absolute",
        left: x,
        top: y,
        pointerEvents: "none",
        transform: `translate(-2px, -2px) scale(${pressScale})`,
        zIndex: 40,
      }}
    >
      {ringOpacity > 0 && (
        <div
          style={{
            position: "absolute",
            left: -18,
            top: -18,
            width: 36,
            height: 36,
            borderRadius: "50%",
            border: `2.5px solid ${COLORS.teal}`,
            opacity: ringOpacity,
            transform: `scale(${ringScale})`,
          }}
        />
      )}
      <svg width="28" height="28" viewBox="0 0 24 24" fill="none">
        <path
          d="M5 3L19 11.5L12.5 13.5L9.5 20L5 3Z"
          fill={COLORS.ink}
          stroke={COLORS.paper}
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
};

/** Clean top-left feature pill inside safe margins */
export const FeatureBadge: React.FC<{
  tag: string;
  title: string;
  isVertical?: boolean;
}> = ({ tag, title, isVertical = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const p = interpolate(frame, [0, Math.round(0.35 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: EASE_OUT,
  });

  return (
    <div
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: 14,
        opacity: p,
        transform: `translateY(${(1 - p) * 16}px)`,
      }}
    >
      <span
        style={{
          fontFamily,
          fontWeight: 600,
          fontSize: isVertical ? 22 : 18,
          letterSpacing: "0.06em",
          color: COLORS.paper,
          backgroundColor: COLORS.teal,
          padding: "6px 14px",
          borderRadius: 3,
          fontVariantNumeric: "tabular-nums",
        }}
      >
        {tag}
      </span>
      <span
        style={{
          fontFamily,
          fontWeight: 600,
          fontSize: isVertical ? 36 : 32,
          color: COLORS.ink,
          letterSpacing: "-0.02em",
        }}
      >
        {title}
      </span>
    </div>
  );
};
