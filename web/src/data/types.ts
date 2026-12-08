export type Verdict = "harmful" | "beneficial" | "neutral";
export type LogEntry = { change: string; stage: string; shipped: boolean; why: string; true_delta: number; verdict: Verdict };
export type Trajectory = { round: number; kappa: number; [k: string]: number };
export type Rule = { round: number; cases: number; min_sources: number; onset_needs_history: boolean; agreement: number };
export type Attribution = { accuracy: number; matched: number; share_est: Record<string, number>; share_true: Record<string, number> };
export type Curve = { labels: "single" | "refs"; cases: number; harmful_caught: number; beneficial_shipped: number; harm_estimate: number; harm_true: number };
export type World = {
  seed: number;
  trajectory: Trajectory[];
  rules: Rule[];
  ledger: Record<"judge_aggregate" | "reference_aggregate" | "standard", LogEntry[]>;
  attribution: Attribution;
  learning_curve: Curve[];
  intake: { threshold: number; elicited: Record<string, number>; book_all: Record<string, number> };
};
export type Claim = { id: string; text: string; held: boolean; value: number; min?: number; max?: number };
export type Report = {
  which: "dev" | "held-out";
  seeds: number[];
  summary: Record<string, number>;
  labels: Record<string, string>;
  order: string[];
  worlds: World[];
  claims: Claim[];
  rubric: Record<string, string>;
  clinician: Record<string, number>;
  base_attribution: (Attribution & { seed: number })[];
};
