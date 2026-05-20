import React, { useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";

export default function Verify() {
  const { txHash } = useParams();
  const [copied, setCopied] = useState(false);

  const q = useQuery({
    queryKey: ["verify", txHash],
    queryFn: async () => {
      const r = await api.get(`/api/verify-qr/${txHash}`);
      return r.data;
    },
    retry: false
  });

  if (q.isError) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-10">
        <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center">
          <div className="text-2xl font-extrabold text-slate-900">PropChain</div>
          <div className="mt-6 inline-block rounded-2xl bg-red-100 px-6 py-4 text-lg font-extrabold text-red-800">
            CERTIFICATE NOT FOUND
          </div>
          <div className="mt-4 font-mono text-xs text-slate-600 break-all">{txHash}</div>
          <button
            className="mt-6 rounded-xl bg-slate-900 px-4 py-3 text-sm font-bold text-white"
            onClick={async () => {
              await navigator.clipboard.writeText(window.location.href);
              setCopied(true);
              setTimeout(() => setCopied(false), 1500);
            }}
          >
            {copied ? "Copied" : "Share"}
          </button>
        </div>
      </div>
    );
  }

  if (q.isLoading || !q.data) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-10">
        <div className="rounded-2xl border border-slate-200 bg-white p-6">Loading certificate…</div>
      </div>
    );
  }

  const verification = q.data.verification ?? {};
  const risk = verification.risk_score ?? {};
  const bc = verification.blockchain ?? {};
  const prop = verification.property_details ?? {};
  const level = (risk.risk_level ?? "LOW").toUpperCase();
  const badgeColor = level === "HIGH" ? "bg-red-100 text-red-800" : level === "MEDIUM" ? "bg-amber-100 text-amber-800" : "bg-green-100 text-green-800";

  return (
    <div className="mx-auto max-w-3xl px-6 py-10">
      <div className="rounded-2xl border border-slate-200 bg-white p-8">
        <div className="text-2xl font-extrabold text-slate-900 text-center">PropChain</div>
        <div className="mt-2 text-center text-sm text-slate-600">Blockchain certificate verification</div>

        <div className="mt-6 grid grid-cols-1 gap-4">
          <div className="rounded-xl bg-slate-50 p-4">
            <div className="text-xs text-slate-600">Property ID</div>
            <div className="mt-1 font-mono text-sm">{prop.property_id}</div>
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <div className="text-xs text-slate-600">Verification date</div>
            <div className="mt-1 text-sm">{verification.completed_at}</div>
          </div>
          <div className={`rounded-xl p-4 ${badgeColor}`}>
            <div className="text-xs opacity-80">Risk level</div>
            <div className="mt-1 text-lg font-extrabold">{level}</div>
            <div className="mt-1 text-sm">Score: {risk.risk_score}</div>
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <div className="text-xs text-slate-600">Language</div>
            <div className="mt-1 font-mono text-sm">{verification.language}</div>
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <div className="text-xs text-slate-600">Document hash</div>
            <div className="mt-1 font-mono text-xs break-all">{bc.document_hash_hex}</div>
          </div>
        </div>

        <div className="mt-6 text-center">
          <div className="inline-block rounded-2xl bg-green-100 px-6 py-4 text-lg font-extrabold text-green-800">
            CERTIFICATE VERIFIED
          </div>
          <div className="mt-3 font-mono text-xs text-slate-600 break-all">{txHash}</div>
          <button
            className="mt-6 rounded-xl bg-slate-900 px-4 py-3 text-sm font-bold text-white"
            onClick={async () => {
              await navigator.clipboard.writeText(window.location.href);
              setCopied(true);
              setTimeout(() => setCopied(false), 1500);
            }}
          >
            {copied ? "Copied" : "Share"}
          </button>
        </div>
      </div>
    </div>
  );
}

