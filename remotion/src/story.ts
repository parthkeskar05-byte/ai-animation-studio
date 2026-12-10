export const FPS = 30;

export const STORY = {
  title: "I Gave Claude My Bank Account",
  fps: FPS,
  width: 1080,
  height: 1920,
  durationFrames: 1493,
  audio: null as string | null,
};

export const SCENES = [
  { key: "hook", start: 0, end: 90 },
  { key: "terminal", start: 90, end: 420 },
  { key: "agents", start: 420, end: 780 },
  { key: "stats", start: 780, end: 1080 },
  { key: "cta", start: 1080, end: 1493 },
] as const;

export type SceneKey = (typeof SCENES)[number]["key"];

export function activeScene(f: number): SceneKey {
  for (const s of SCENES) if (f < s.end) return s.key;
  return "cta";
}

export const SUBS: [number, number, string][] = [
  [9, 40, "I gave Claude access to"],
  [46, 85, "my bank account and told"],
  [91, 128, "it to make money Six"],
  [134, 217, "agents Zero humans Every trade"],
  [223, 274, "written by Claude The Analyst"],
  [280, 336, "scans every market the Strategist"],
  [342, 397, "builds every thesis the Trader"],
  [403, 464, "places every order The Risk"],
  [470, 535, "manager watches every position and"],
  [541, 607, "the Auditor reconciles every cent."],
  [615, 673, "All unattended It ran nine"],
  [679, 733, "hundred tasks last quarter without"],
  [739, 787, "me opening a laptop Every"],
  [793, 889, "analysis Every order Every audit"],
  [898, 959, "Automated And it logs every"],
  [965, 1025, "decision so nothing sleeps in"],
  [1031, 1104, "the dark Fourteen percent returned"],
  [1112, 1176, "Zero losses One hundred percent"],
  [1182, 1229, "audited All before I woke"],
  [1235, 1302, "up The agents don't sleep"],
  [1310, 1362, "So you shouldn't either Comment"],
  [1368, 1405, "CLAUDE and I'll send you"],
  [1411, 1463, "the full six agent stack"],
];

export type AgentCard = { name: string; role: string; color: string; stat: string };

export const AGENTS: AgentCard[] = [
  { name: "Analyst", role: "Scans every market", color: "#f9a8d4", stat: "900 scans" },
  { name: "Strategist", role: "Builds every thesis", color: "#93c5fd", stat: "80 theses" },
  { name: "Trader", role: "Places every order", color: "#fca5a5", stat: "450 orders" },
  { name: "Risk", role: "Watches every position", color: "#86efac", stat: "0 losses" },
  { name: "Auditor", role: "Reconciles every cent", color: "#fcd34d", stat: "100%" },
  { name: "Publisher", role: "Posts & grows", color: "#c4b5fd", stat: "1 stack" },
];

export type StatRow = { value: string; label: string };

export const STATS: StatRow[] = [
  { value: "14", label: "Percent returned" },
  { value: "450", label: "Orders placed" },
  { value: "0", label: "Losses taken" },
  { value: "900", label: "Tasks automated" },
];
