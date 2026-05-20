/** Must match backend `main.verification_progress_pct` module keys and order. */
const MODULE_KEYS = [
  "ocr",
  "nlp",
  "llm",
  "court_trail",
  "encumbrance",
  "family_tree",
  "risk_score",
  "blockchain",
  "report"
] as const;

/** Same weighting as backend: processing = 0.5, done/error = 1. */
export function verificationProgressPct(modules: Record<string, string> | undefined): number {
  if (!modules) return 0;
  let acc = 0;
  for (const k of MODULE_KEYS) {
    const v = String(modules[k] ?? "pending").toLowerCase();
    if (v === "done" || v === "error") acc += 1;
    else if (v === "processing") acc += 0.5;
  }
  return Math.min(100, Math.round((100 * acc) / MODULE_KEYS.length));
}
