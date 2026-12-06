import React from "react";

/** Continuous pulse-to-four-point-spark mark on a 24px grid. */
export function SparkersMark({ className = "w-7 h-7", strokeWidth = 1.75 }) {
  return (
    <svg
      viewBox="0 0 36 24"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <path
        d="M2 13.5H9.5L12.5 5.5L16.2 19L19.5 11.5L22 13.5H27.5M30.5 7.5V16.5M26 12H35"
        stroke="currentColor"
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/** Five custom hand-drawn organ glyphs on a 24px grid, 1.5px round-cap stroke. */
export function ConditionGlyph({ disease, className = "w-6 h-6", animateDraw = false }) {
  const strokeClass = animateDraw ? "glyph-draw" : "";
  switch (disease) {
    case "diabetes":
      // Blood drop with subtle measurement notch
      return (
        <svg viewBox="0 0 24 24" fill="none" aria-hidden="true" className={className}>
          <path
            className={strokeClass}
            d="M12.2 3.2C9.5 7.3 6.3 10.7 6.3 14.3C6.3 17.7 8.9 20.4 12.1 20.4C15.4 20.4 17.8 17.6 17.8 14.1C17.8 10.6 14.8 7.1 12.2 3.2Z"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M9.7 14.8C9.8 16.2 10.8 17.2 12.1 17.3"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
      );
    case "heart":
      // Asymmetric anatomical-leaning heart contour + subtle pulse
      return (
        <svg viewBox="0 0 24 24" fill="none" aria-hidden="true" className={className}>
          <path
            className={strokeClass}
            d="M11.9 19.6C8.2 16.9 4.2 13.5 4.2 9.1C4.2 6.6 6.1 4.7 8.5 4.7C10.1 4.7 11.4 5.6 12.1 6.8C12.8 5.5 14.1 4.8 15.7 4.8C18.1 4.8 19.8 6.8 19.8 9.2C19.8 13.6 15.7 16.8 11.9 19.6Z"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
    case "kidney":
      // Bean-shaped renal outline with hilum curve
      return (
        <svg viewBox="0 0 24 24" fill="none" aria-hidden="true" className={className}>
          <path
            className={strokeClass}
            d="M14.8 4.4C11.1 3.7 7.1 5.9 6.2 10.1C5.3 14.3 7.5 18.8 11.5 19.6C14.1 20.1 16.3 18.7 16.4 16.4C16.5 14.7 14.8 14.1 14.6 12.2C14.4 10.4 16.5 9.8 16.9 7.8C17.2 6.1 16.2 4.7 14.8 4.4Z"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M15.1 12.2H18.4"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
      );
    case "liver":
      // Two-lobed liver silhouette
      return (
        <svg viewBox="0 0 24 24" fill="none" aria-hidden="true" className={className}>
          <path
            className={strokeClass}
            d="M3.8 12.1C3.9 8.2 7.4 5.9 12.4 6.1C16.6 6.2 20.2 7.9 20.2 10.6C20.2 13.2 17.5 14.6 14.6 15.1C11.8 15.6 9.8 17.9 6.8 18.1C4.6 18.2 3.7 15.3 3.8 12.1Z"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M11.6 6.4C11.3 9.2 11.4 12.1 12.1 15.2"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
      );
    case "cancer":
    default:
      // Awareness ribbon drawn as one open stroke
      return (
        <svg viewBox="0 0 24 24" fill="none" aria-hidden="true" className={className}>
          <path
            className={strokeClass}
            d="M8.1 19.5L14.5 10.1C15.6 8.4 14.8 5.2 12 5.2C9.2 5.2 8.4 8.4 9.5 10.1L15.9 19.5"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );
  }
}
