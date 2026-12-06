import React from "react";
import { Composition } from "remotion";
import { SparkersPromo } from "./SparkersPromo";
import { FPS, TOTAL_FRAMES } from "./theme";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="SparkersPromo"
        component={SparkersPromo}
        durationInFrames={TOTAL_FRAMES}
        fps={FPS}
        width={1920}
        height={1080}
        defaultProps={{ orientation: "landscape" as const, withAudio: true }}
      />
      <Composition
        id="SparkersPromoVertical"
        component={SparkersPromo}
        durationInFrames={TOTAL_FRAMES}
        fps={FPS}
        width={1080}
        height={1920}
        defaultProps={{ orientation: "vertical" as const, withAudio: true }}
      />
    </>
  );
};
