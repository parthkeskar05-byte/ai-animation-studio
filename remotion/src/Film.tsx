import React from "react";
import { AbsoluteFill, interpolate, spring, useCurrentFrame } from "remotion";
import { AGENTS, SCENES, STATS, SUBS, activeScene } from "./story";

const BG = "#0a0c14";
const CARD = "#141826";
const INK = "#f4f6fb";
const MUTED = "#8b93a8";
const ACCENT = "#4ade80";

const FONT = "'SF Pro Display', -apple-system, 'Inter', system-ui, sans-serif";
const MONO = "'SF Mono', 'JetBrains Mono', Menlo, monospace";

// ---------------------------------------------------------------------------
// SCENE 1 - HOOK (0-3s): bold type rising into frame
// ---------------------------------------------------------------------------
const HookScene: React.FC = () => {
  const f = useCurrentFrame();
  const inT = spring({ frame: f, fps: 30, config: { damping: 14, stiffness: 200 } });
  const out = interpolate(f, [80, 90], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: BG, opacity: out }}>
      <AbsoluteFill style={{ opacity: 0.08, backgroundImage: "linear-gradient(#3b4a6b 1px, transparent 1px), linear-gradient(90deg, #3b4a6b 1px, transparent 1px)", backgroundSize: "80px 80px" }} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: 96 }}>
        <div style={{ transform: `translateY(${interpolate(inT, [0, 1], [120, 0])}px)`, opacity: inT, textAlign: "center" }}>
          <div style={{ fontFamily: MONO, fontSize: 22, letterSpacing: 6, color: ACCENT, textTransform: "uppercase", marginBottom: 40 }}>
            // overnight run
          </div>
          <div style={{ fontFamily: FONT, fontSize: 96, fontWeight: 800, color: INK, lineHeight: 1.06, letterSpacing: -2 }}>
            While I slept,
            <br />
            my AI shipped a
            <br />
            <span style={{ color: ACCENT }}>whole agency.</span>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// SCENE 2 - TERMINAL (3-14s): auto-typing glowing shell
// ---------------------------------------------------------------------------
const TERMINAL_LINES = [
  { p: "$ claude agents --stack full", d: 30 },
  { p: "✓ Director      online", d: 10 },
  { p: "✓ Writer        online", d: 10 },
  { p: "✓ Character     online", d: 10 },
  { p: "✓ Animator      online", d: 10 },
  { p: "✓ Editor        online", d: 10 },
  { p: "✓ Publisher     online", d: 10 },
  { p: "$ task run --count 524 --unattended", d: 30 },
  { p: "▸ building... 524/524", d: 40 },
  { p: "✓ 524 tasks shipped · 0 humans", d: 40 },
  { p: "$ exit", d: 20 },
];

const TerminalScene: React.FC = () => {
  const f = useCurrentFrame();
  const enter = spring({ frame: f - SCENES[1].start, fps: 30, config: { damping: 20, stiffness: 120 } });
  const out = interpolate(f, [410, 420], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  // build cumulative timeline
  let cursor = 0;
  const rows = TERMINAL_LINES.map((l) => {
    const start = cursor;
    cursor += l.d + 6;
    const typedChars = Math.floor(interpolate(f - SCENES[1].start, [start, start + l.d], [0, l.p.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
    return { ...l, show: typedChars > 0, text: l.p.slice(0, typedChars), complete: typedChars >= l.p.length };
  });
  const blink = Math.floor(f / 15) % 2 === 0;

  return (
    <AbsoluteFill style={{ backgroundColor: BG, opacity: out }}>
      <AbsoluteFill style={{ padding: 88, justifyContent: "center" }}>
        <div style={{
          transform: `translateY(${interpolate(enter, [0, 1], [80, 0])}px) scale(${interpolate(enter, [0, 1], [0.96, 1])})`,
          opacity: enter,
          backgroundColor: "#0d1018", borderRadius: 28, border: "1px solid #1f2740",
          boxShadow: "0 40px 80px -20px rgba(0,0,0,0.8), 0 0 0 1px rgba(74,222,128,0.06)",
          overflow: "hidden",
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12, padding: "22px 28px", borderBottom: "1px solid #1a2136" }}>
            <span style={{ width: 14, height: 14, borderRadius: 7, background: "#ff5f57" }} />
            <span style={{ width: 14, height: 14, borderRadius: 7, background: "#febc2e" }} />
            <span style={{ width: 14, height: 14, borderRadius: 7, background: "#28c840" }} />
            <span style={{ marginLeft: 16, fontFamily: MONO, fontSize: 20, color: MUTED }}>agency — zsh</span>
          </div>
          <div style={{ padding: "36px 32px", minHeight: 900, fontFamily: MONO, fontSize: 27, lineHeight: 1.85 }}>
            {rows.map((r, i) =>
              r.show ? (
                <div key={i} style={{ color: r.p.startsWith("$") ? INK : r.p.startsWith("✓") ? ACCENT : r.p.startsWith("▸") ? "#fbbf24" : MUTED, whiteSpace: "pre-wrap" }}>
                  {r.text}
                  {!r.complete && blink && <span style={{ color: ACCENT }}>▊</span>}
                </div>
              ) : null,
            )}
            <div style={{ color: ACCENT }}>{blink ? "▊" : " "}</div>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// SCENE 3 - AGENTS (14-26s): 6 cards stacking with spring physics
// ---------------------------------------------------------------------------
const AgentsScene: React.FC = () => {
  const f = useCurrentFrame();
  const base = SCENES[2].start;
  const out = interpolate(f, [770, 780], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

  return (
    <AbsoluteFill style={{ backgroundColor: BG, opacity: out }}>
      <AbsoluteFill style={{ padding: 88, justifyContent: "center" }}>
        <div style={{ fontFamily: MONO, fontSize: 22, letterSpacing: 6, color: ACCENT, textTransform: "uppercase", marginBottom: 44 }}>
          // the 6 agents
        </div>
        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          {AGENTS.map((a, i) => {
            const d = base + 24 + i * 52;
            const s = spring({ frame: f - d, fps: 30, config: { damping: 14, stiffness: 200, mass: 0.7 } });
            const slide = 1 - s;
            return (
              <div key={a.name} style={{
                display: "flex", alignItems: "center", gap: 22,
                backgroundColor: CARD, borderRadius: 22, padding: "26px 28px",
                border: `1px solid ${a.color}33`,
                opacity: s,
                transform: `translateX(${slide * 60}px) translateY(${slide * 30}px)`,
              }}>
                <div style={{ width: 62, height: 62, borderRadius: 16, backgroundColor: `${a.color}22`, border: `1px solid ${a.color}55`, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: MONO, fontSize: 26, color: a.color, fontWeight: 700 }}>
                  {String(i + 1).padStart(2, "0")}
                </div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontFamily: FONT, fontSize: 34, fontWeight: 700, color: INK }}>{a.name}</div>
                  <div style={{ fontFamily: FONT, fontSize: 21, color: MUTED, marginTop: 2 }}>{a.role}</div>
                </div>
                <div style={{ fontFamily: MONO, fontSize: 21, color: a.color, backgroundColor: `${a.color}18`, borderRadius: 10, padding: "8px 14px" }}>{a.stat}</div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// SCENE 4 - STATS (26-36s): big counted-up numbers
// ---------------------------------------------------------------------------
const pick = <T,>(arr: T[], i: number) => arr[i % arr.length];

const StatsScene: React.FC = () => {
  const f = useCurrentFrame();
  const base = SCENES[3].start;
  const out = interpolate(f, [1070, 1080], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const headerIn = spring({ frame: f - base, fps: 30, config: { damping: 16 } });

  return (
    <AbsoluteFill style={{ backgroundColor: BG, opacity: out }}>
      <AbsoluteFill style={{ padding: 88, justifyContent: "center" }}>
        <div style={{ fontFamily: MONO, fontSize: 22, letterSpacing: 6, color: ACCENT, textTransform: "uppercase", marginBottom: 52, opacity: headerIn }}>
          // results · before coffee
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 24 }}>
          {STATS.map((s, i) => {
            const d = base + 20 + i * 26;
            const sp = spring({ frame: f - d, fps: 30, config: { damping: 14, stiffness: 160 } });
            const target = parseInt(s.value, 10);
            const shown = Math.round(target * Math.min(1, (f - d) / 40));
            return (
              <div key={s.label} style={{
                backgroundColor: CARD, borderRadius: 26, padding: "40px 32px",
                border: "1px solid #1f2740",
                opacity: sp, transform: `scale(${interpolate(sp, [0, 1], [0.86, 1])})`,
              }}>
                <div style={{ fontFamily: FONT, fontSize: 96, fontWeight: 800, color: pick(["#4ade80", "#38bdf8", "#f472b6", "#fbbf24"], i), lineHeight: 1, letterSpacing: -3 }}>
                  {shown}
                </div>
                <div style={{ fontFamily: FONT, fontSize: 23, color: MUTED, marginTop: 12 }}>{s.label}</div>
              </div>
            );
          })}
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// SCENE 5 - CTA (36-45s): comment keyword
// ---------------------------------------------------------------------------
const CtaScene: React.FC = () => {
  const f = useCurrentFrame();
  const inT = spring({ frame: f - SCENES[4].start, fps: 30, config: { damping: 13 } });
  const glow = 0.5 + 0.25 * Math.sin(f * 0.12);

  return (
    <AbsoluteFill style={{ backgroundColor: BG }}>
      <AbsoluteFill style={{ opacity: 0.07, backgroundImage: "linear-gradient(#3b4a6b 1px, transparent 1px), linear-gradient(90deg, #3b4a6b 1px, transparent 1px)", backgroundSize: "80px 80px" }} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", padding: 80 }}>
        <div style={{ opacity: inT, transform: `translateY(${interpolate(inT, [0, 1], [60, 0])}px)`, textAlign: "center" }}>
          <div style={{ fontFamily: MONO, fontSize: 22, letterSpacing: 6, color: ACCENT, textTransform: "uppercase", marginBottom: 36 }}>
            // the full stack
          </div>
          <div style={{ fontFamily: FONT, fontSize: 68, fontWeight: 800, color: INK, lineHeight: 1.15 }}>
            The agents don't
            <br />
            sleep. So neither
            <br />
            do you.
          </div>
          <div style={{
            marginTop: 56, display: "inline-block",
            fontFamily: MONO, fontSize: 44, fontWeight: 700, color: BG,
            backgroundColor: ACCENT, borderRadius: 18, padding: "26px 56px",
            boxShadow: `0 0 60px rgba(74,222,128,${glow})`,
          }}>
            Comment “CLAUDE”
          </div>
          <div style={{ fontFamily: FONT, fontSize: 24, color: MUTED, marginTop: 30 }}>
            and I’ll send you the full 6 agent stack.
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ---------------------------------------------------------------------------
// Root film - routes scenes and burns in word-level captions in the safe zone
// ---------------------------------------------------------------------------
export const Film: React.FC = () => {
  const f = useCurrentFrame();
  const scene = activeScene(f);

  const sub = SUBS.find(([a, b]) => f >= a && f < b);
  const subOpacity = sub ? Math.min(interpolate(f, [sub[0], sub[0] + 5], [0, 1]), interpolate(f, [sub[1] - 5, sub[1]], [1, 0])) : 0;

  return (
    <AbsoluteFill style={{ backgroundColor: BG }}>
      {scene === "hook" && <HookScene />}
      {scene === "terminal" && <TerminalScene />}
      {scene === "agents" && <AgentsScene />}
      {scene === "stats" && <StatsScene />}
      {scene === "cta" && <CtaScene />}

      {/* burned-in caption - sits in the safe zone above the platform buttons */}
      {sub && scene !== "cta" && (
        <AbsoluteFill style={{ justifyContent: "flex-end", alignItems: "center", paddingBottom: 300, paddingLeft: 72, paddingRight: 72, opacity: subOpacity }}>
          <div style={{
            fontFamily: FONT, fontSize: 40, fontWeight: 700, color: "#ffffff",
            textAlign: "center", lineHeight: 1.3,
            textShadow: "0 2px 0 rgba(0,0,0,0.9), 0 0 24px rgba(0,0,0,0.9)",
            backgroundColor: "rgba(0,0,0,0.45)", borderRadius: 14, padding: "14px 24px",
          }}>
            {sub[2]}
          </div>
        </AbsoluteFill>
      )}

      {/* progress bar */}
      <AbsoluteFill style={{ justifyContent: "flex-start", alignItems: "flex-start", padding: 40 }}>
        <div style={{ width: interpolate(f, [0, 1350], [0, 1]) * 1000, height: 6, borderRadius: 3, backgroundColor: ACCENT, opacity: 0.85 }} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};