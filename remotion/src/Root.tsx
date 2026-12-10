import React from "react";
import { Composition } from "remotion";
import { Film } from "./Film";
import { STORY } from "./story";

// One native 1080x1920 vertical composition (Shorts / Reels / TikTok).
export const RemotionRoot: React.FC = () => (
  <Composition
    id="Film"
    component={Film}
    width={STORY.width}
    height={STORY.height}
    fps={STORY.fps}
    durationInFrames={STORY.durationFrames}
  />
);