import React, { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api/client";
import ModuleTracker from "../components/ModuleTracker";
import { verificationProgressPct } from "../lib/verificationProgress";

export default function Dashboard() {
  const { verificationId } = useParams();
  const nav = useNavigate();
  const [modules, setModules] = useState<Record<string, string>>({});
  const [pct, setPct] = useState(0);
  const [status, setStatus] = useState("processing");
  const [timestamps, setTimestamps] = useState<Record<string, string>>({});
  const [err, setErr] = useState<string | null>(null);

  const doneOrError = useMemo(() => {
    const vals = Object.values(modules ?? {});
    const anyErr = vals.includes("error");
    const allDone = vals.length >= 9 && vals.every((v) => v === "done");
    return { anyErr, allDone };
  }, [modules]);

  useEffect(() => {
    if (!verificationId) return;
    let intervalId: ReturnType<typeof setInterval> | null = null;
    const poll = async () => {
      try {
        const r = await api.get(`/api/status/${verificationId}`);
        const mods = (r.data.modules ?? {}) as Record<string, string>;
        setModules(mods);
        const serverPct = r.data.percentage_complete ?? 0;
        const localPct = verificationProgressPct(mods);
        setPct(Math.max(serverPct, localPct));
        const st = r.data.status ?? "processing";
        setStatus(st);
        setTimestamps(r.data.module_timestamps ?? {});
        setErr(null);
        if (st === "completed" || st === "error") {
          if (intervalId != null) clearInterval(intervalId);
        }
      } catch (e: any) {
        setErr(e?.response?.data?.detail ?? e?.message ?? "Status failed");
      }
    };
    void poll();
    intervalId = setInterval(() => void poll(), 450);
    return () => {
      if (intervalId != null) clearInterval(intervalId);
    };
  }, [verificationId]);

  useEffect(() => {
    if (doneOrError.anyErr || doneOrError.allDone) {
      // stop polling handled by unmount/interval clear in future enhancement
    }
  }, [doneOrError]);

  return (
    <div className="mx-auto max-w-4xl px-6 py-10">
      <div className="flex items-center justify-between">
        <div className="text-lg font-extrabold text-slate-900">Live verification progress</div>
        <div className="text-xs text-slate-500 font-mono">{verificationId}</div>
      </div>

      <div className="mt-5 rounded-2xl border border-slate-200 bg-white p-5">
        <div className="flex items-center justify-between gap-3">
          <div>
            <div className="text-sm font-semibold text-slate-700">Overall progress</div>
            <div className="mt-0.5 text-[11px] text-slate-500">
              Updates while steps run (in-progress steps count toward the bar).
            </div>
          </div>
          <div className="shrink-0 text-2xl font-black tabular-nums text-blue-800">{pct}%</div>
        </div>
        <div className="mt-4 h-4 w-full overflow-hidden rounded-full bg-slate-100 shadow-inner">
          <div
            className="h-4 rounded-full bg-gradient-to-r from-blue-600 to-blue-800 transition-[width] duration-500 ease-out"
            style={{ width: `${pct}%` }}
            role="progressbar"
            aria-valuenow={pct}
            aria-valuemin={0}
            aria-valuemax={100}
          />
        </div>
        <div className="mt-2 text-xs text-slate-500">
          Status: <span className="font-semibold text-slate-700">{status}</span>
        </div>
      </div>

      {err ? <div className="mt-4 rounded-xl bg-red-50 p-4 text-sm text-red-700">{err}</div> : null}

      <div className="mt-6">
        <ModuleTracker modules={modules} timestamps={timestamps} />
      </div>

      {doneOrError.allDone ? (
        <button
          className="mt-6 w-full rounded-2xl bg-slate-900 px-5 py-4 text-sm font-bold text-white"
          onClick={() => nav(`/results/${verificationId}`)}
        >
          View Results
        </button>
      ) : null}
    </div>
  );
}

