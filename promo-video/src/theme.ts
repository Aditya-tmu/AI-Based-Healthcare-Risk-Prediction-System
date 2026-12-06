import { Easing } from "remotion";
import { loadFont } from "@remotion/google-fonts/InstrumentSans";

export const { fontFamily } = loadFont("normal", {
  weights: ["400", "600"],
  subsets: ["latin"],
});

/** Strict 3-color palette taken directly from Sparkers Health UI */
export const COLORS = {
  paper: "#F4F1EA",
  ink: "#101A28",
  teal: "#0B7270",
} as const;

/** Consistent easing curves — never linear, never bouncy */
export const EASE_OUT = Easing.bezier(0.22, 1, 0.36, 1);
export const EASE_IN_OUT = Easing.bezier(0.65, 0, 0.35, 1);

export const FPS = 30;
export const TOTAL_FRAMES = 1200; // 40.0 seconds

export const SHOTS = {
  hook: { from: 0, duration: 120 }, // 0:00 - 0:04 (4.0s)
  problem: { from: 120, duration: 150 }, // 0:04 - 0:09 (5.0s)
  solution: { from: 270, duration: 150 }, // 0:09 - 0:14 (5.0s)
  feature1: { from: 420, duration: 180 }, // 0:14 - 0:20 (6.0s)
  feature2: { from: 600, duration: 180 }, // 0:20 - 0:26 (6.0s)
  feature3: { from: 780, duration: 180 }, // 0:26 - 0:32 (6.0s)
  arch: { from: 960, duration: 120 }, // 0:32 - 0:36 (4.0s)
  closing: { from: 1080, duration: 120 }, // 0:36 - 0:40 (4.0s)
} as const;

export interface CaptionCue {
  from: number;
  to: number;
  text: string;
}

export const CAPTIONS: CaptionCue[] = [
  { from: 5, to: 112, text: "Sparkers Health. Your lab report, read carefully." },
  { from: 124, to: 264, text: "Most lab sheets hand you raw numbers, with no clue which values matter." },
  { from: 274, to: 414, text: "Sparkers turns any report into a calibrated screening estimate across five conditions." },
  { from: 424, to: 594, text: "Upload a PDF or photo. Verify every extracted value beside its original report line." },
  { from: 604, to: 774, text: "See your risk scale, top contributing factors, and test changes live with What-If sliders." },
  { from: 784, to: 954, text: "Track trends over time, switch to Hindi anytime, and export or erase data." },
  { from: 963, to: 1074, text: "React talks to FastAPI and local models, backed by Supabase." },
  { from: 1084, to: 1192, text: "Sparkers Health. Screening support, built by Aditya and Akshat." },
];
