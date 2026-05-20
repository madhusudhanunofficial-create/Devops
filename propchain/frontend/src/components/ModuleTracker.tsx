import React from "react";

const ORDER: Array<{ key: string; label: string }> = [
  { key: "ocr", label: "Document OCR" },
  { key: "nlp", label: "NLP Field Extraction" },
  { key: "llm", label: "LLM Clause Analysis" },
  { key: "court_trail", label: "Court Trail Detection" },
  { key: "encumbrance", label: "Encumbrance Scan" },
  { key: "family_tree", label: "Family Tree Reconstruction" },
  { key: "risk_score", label: "Risk Score Calculation" },
  { key: "blockchain", label: "Blockchain Certificate" },
  { key: "report", label: "Report Generation" }
];

function Icon({ status }: { status: string }) {
  if (status === "processing")
    return <div className="h-4 w-4 animate-spin rounded-full border-2 border-slate-300 border-t-blue-600" />;
  if (status === "done") return <div className="h-4 w-4 rounded-full bg-green-500" />;
  if (status === "error") return <div className="h-4 w-4 rounded-full bg-red-500" />;
  return <div className="h-4 w-4 rounded-full bg-slate-300" />;
}

export default function ModuleTracker(props: { modules: Record<string, string>; timestamps?: Record<string, string> }) {
  return (
    <div className="space-y-2">
      {ORDER.map((m) => {
        const st = props.modules?.[m.key] ?? "pending";
        const ts = props.timestamps?.[m.key];
        return (
          <div
            key={m.key}
            className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-4 py-3 transition-opacity"
          >
            <div className="flex items-center gap-3">
              <div className="transition-opacity">
                <Icon status={st} />
              </div>
              <div className="text-sm font-medium text-slate-800">{m.label}</div>
            </div>
            <div className="text-xs text-slate-500">{ts ? new Date(ts).toLocaleString() : st}</div>
          </div>
        );
      })}
    </div>
  );
}

