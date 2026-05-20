import React, { useState } from "react";
import { useDropzone } from "react-dropzone";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import LanguageSelector from "../components/LanguageSelector";

type UploadResp = {
  document_id: string;
  extracted_fields: any;
  detected_language: string;
  requested_language: string;
};

/** Public-folder URL (works with Vite base path and dev server port, e.g. http://localhost:3000/samples/...). */
function samplePdfUrl(filename: string): string {
  const base = import.meta.env.BASE_URL || "/";
  return `${base}${`samples/${filename}`.replace(/^\//, "")}`;
}

const SAMPLE_DEEDS: Array<{ name: string; label: string }> = [
  {
    name: "sample_case_01_clean_title.pdf",
    label: "Case 01 — Clean title (LOW)"
  },
  {
    name: "sample_case_02_active_litigation.pdf",
    label: "Case 02 — Prior civil record + clause flag (MEDIUM)"
  },
  {
    name: "sample_case_03_mortgage_undischarged.pdf",
    label: "Case 03 — Undischarged mortgage (MEDIUM)"
  },
  {
    name: "sample_case_04_heirship_missing_consent.pdf",
    label: "Case 04 — Heirship / missing consent (HIGH)"
  },
  {
    name: "sample_case_05_undervaluation_ec_gap.pdf",
    label: "Case 05 — Undervaluation + EC gap (HIGH)"
  }
];

export default function Upload() {
  const nav = useNavigate();
  const [files, setFiles] = useState<File[]>([]);
  const [language, setLanguage] = useState("eng_Latn");
  const [err, setErr] = useState<string | null>(null);
  const [fields, setFields] = useState<any>({
    seller_name: "",
    survey_number: "",
    khata_number: "",
    district: "",
    registration_date: "",
    property_area: "",
    document_type: ""
  });
  const [busy, setBusy] = useState(false);

  const dz = useDropzone({
    accept: { "application/pdf": [".pdf"] },
    multiple: true,
    onDrop: (accepted, rejected) => {
      if (rejected.length) {
        setErr("Only PDF files are accepted.");
        return;
      }
      setErr(null);
      setFiles(accepted);
    }
  });

  async function loadSample(filename: string) {
    setErr(null);
    const path = samplePdfUrl(filename);
    const res = await fetch(path);
    if (!res.ok) {
      setErr(
        `Could not load sample (${path}). Start the frontend dev server (npm run dev in frontend; default port 3000) ` +
          `and open this app from that server—not as a raw file. Files live in frontend/public/samples/.`
      );
      return;
    }
    const blob = await res.blob();
    const file = new File([blob], filename, { type: "application/pdf" });
    setFiles([file]);
  }

  async function start() {
    setErr(null);
    if (!files.length) {
      setErr("Please drop at least one PDF (sale deed first).");
      return;
    }
    setBusy(true);
    try {
      const fd = new FormData();
      files.forEach((f) => fd.append("files", f));
      fd.append("language", language);
      const up = await api.post<UploadResp>("/api/upload", fd, {
        headers: { "Content-Type": "multipart/form-data" }
      });
      const docId = up.data.document_id;
      setFields((prev: any) => ({ ...prev, ...(up.data.extracted_fields ?? {}) }));

      const vr = await api.post<{ verification_id: string }>(`/api/verify/${docId}`, { language });
      nav(`/dashboard/${vr.data.verification_id}`);
    } catch (e: any) {
      setErr(e?.response?.data?.detail ?? e?.message ?? "Upload failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-5xl px-6 py-10">
      <div className="flex items-center justify-between">
        <div className="text-xl font-extrabold tracking-tight text-slate-900">
          <span className="text-blue-700">PropChain</span> <span className="text-slate-500">BhoomiScan</span>
        </div>
        <div className="text-sm text-slate-600">AI + Blockchain property title verification</div>
      </div>

      <div className="mt-8 grid grid-cols-1 gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-200 bg-white p-6">
          <div className="text-sm font-semibold text-slate-800">Upload PDFs</div>
          <div className="mt-3 rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="text-xs font-semibold text-slate-700">Demo sample deeds (click to load)</div>
            <div className="mt-1 text-[11px] text-slate-500">
              PDFs are served only while this app runs (Vite default: <span className="font-mono">http://localhost:3000</span>). Use{" "}
              <span className="font-semibold">Download</span> or <span className="font-semibold">Open</span> with the dev server running.
            </div>
            <div className="mt-2 space-y-2">
              {SAMPLE_DEEDS.map((s) => {
                const href = samplePdfUrl(s.name);
                return (
                  <div key={s.name} className="flex flex-col gap-1 rounded-lg bg-white p-2 sm:flex-row sm:items-center sm:justify-between">
                    <div className="text-xs text-slate-700">{s.label}</div>
                    <div className="flex flex-wrap gap-2">
                      <button
                        type="button"
                        className="rounded-md bg-slate-900 px-3 py-1 text-xs font-bold text-white"
                        onClick={() => void loadSample(s.name)}
                      >
                        Load
                      </button>
                      <a
                        className="rounded-md border border-slate-300 px-3 py-1 text-xs font-semibold text-slate-800"
                        href={href}
                        target="_blank"
                        rel="noreferrer"
                      >
                        Open
                      </a>
                      <a
                        className="rounded-md border border-blue-600 bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-900"
                        href={href}
                        download={s.name}
                      >
                        Download
                      </a>
                    </div>
                  </div>
                );
              })}
            </div>
            <div className="mt-2 text-[11px] text-slate-500">
              Tip: after loading a sample, click <span className="font-semibold">Start Verification</span>. Each sample is crafted to match the offline demo datasets in{" "}
              <span className="font-mono">propchain/data/demo_cases</span>.
            </div>
          </div>
          <div
            {...dz.getRootProps()}
            className="mt-3 flex h-44 cursor-pointer items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50 p-4 text-center text-sm text-slate-600"
          >
            <input {...dz.getInputProps()} />
            <div>
              <div className="font-semibold">Drag & drop deed PDFs here</div>
              <div className="mt-1 text-xs">Sale deed should be the first file</div>
            </div>
          </div>
          <div className="mt-3 space-y-2">
            {files.map((f) => (
              <div key={f.name} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-xs">
                <div className="truncate">{f.name}</div>
                <div className="text-slate-500">{Math.round(f.size / 1024)} KB</div>
              </div>
            ))}
          </div>
          {err ? <div className="mt-3 rounded-lg bg-red-50 p-3 text-sm text-red-700">{err}</div> : null}
        </div>

        <div className="space-y-6">
          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <LanguageSelector value={language} onChange={setLanguage} />
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-6">
            <div className="text-sm font-semibold text-slate-800">Property details</div>
            <div className="mt-4 grid grid-cols-1 gap-3">
              {[
                ["seller_name", "Seller Name"],
                ["survey_number", "Survey Number"],
                ["khata_number", "Khata Number"],
                ["district", "District"],
                ["registration_date", "Registration Date"],
                ["property_area", "Property Area"],
                ["document_type", "Document Type"]
              ].map(([k, label]) => (
                <label key={k} className="text-xs font-medium text-slate-700">
                  {label}
                  <input
                    value={fields[k] ?? ""}
                    onChange={(e) => setFields((p: any) => ({ ...p, [k]: e.target.value }))}
                    className="mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm shadow-sm focus:border-blue-500 focus:outline-none"
                  />
                </label>
              ))}
            </div>
          </div>

          <button
            disabled={busy}
            onClick={start}
            className="w-full rounded-2xl bg-blue-700 px-5 py-4 text-sm font-bold text-white shadow-sm hover:bg-blue-800 disabled:opacity-60"
          >
            {busy ? "Starting…" : "Start Verification"}
          </button>
        </div>
      </div>
    </div>
  );
}

