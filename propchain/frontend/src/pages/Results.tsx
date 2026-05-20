import React, { useMemo, useState } from "react";
import { useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import RiskGauge from "../components/RiskGauge";
import FamilyTree from "../components/FamilyTree";
import QRDisplay from "../components/QRDisplay";
import { getResultsUiPack } from "../i18n/resultsUi";

/** Mumbai explorer is defunct; Polygon testnet txs are on Amoy. Override with VITE_POLYGONSCAN_TX_BASE. */
function polygonscanTxHref(txHash: string): string {
  const base =
    (import.meta.env.VITE_POLYGONSCAN_TX_BASE as string | undefined)?.replace(/\/$/, "") ||
    "https://amoy.polygonscan.com/tx";
  return `${base}/${txHash}`;
}

type Tab = "Overview" | "Litigation" | "Encumbrance" | "Family Tree" | "Clause Flags" | "Blockchain";

export default function Results() {
  const { verificationId } = useParams();
  const [tab, setTab] = useState<Tab>("Overview");
  const [filter, setFilter] = useState<string>("ALL");
  const [selectedNode, setSelectedNode] = useState<any>(null);

  const q = useQuery({
    queryKey: ["results", verificationId],
    queryFn: async () => {
      const r = await api.get(`/api/results/${verificationId}`);
      return r.data;
    },
    refetchInterval: 600
  });

  const data = q.data;
  const risk = data?.risk_score ?? { risk_score: 0, risk_level: "LOW" };
  const level = (risk.risk_level ?? "LOW").toUpperCase();

  const flags = useMemo(() => {
    const items = (data?.clause_flags ?? []) as any[];
    if (filter === "ALL") return items;
    return items.filter((x) => (x.risk_level ?? "").toUpperCase() === filter);
  }, [data, filter]);

  if (!data || q.isLoading) {
    return (
      <div className="mx-auto max-w-5xl px-6 py-10">
        <div className="rounded-2xl border border-slate-200 bg-white p-6">Loading results…</div>
      </div>
    );
  }

  const ui = getResultsUiPack(data.language as string | undefined);
  const prop = data?.property_details ?? {};
  const court = data?.court_trail ?? {};
  const enc = data?.encumbrance ?? {};
  const fam = data?.family_tree ?? {};
  const bc = data?.blockchain ?? {};

  return (
    <div className="mx-auto max-w-6xl px-6 py-10">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="text-xl font-extrabold text-slate-900">{ui.title}</div>
          <div className="mt-1 text-sm text-slate-600">
            {ui.propertyPrefix} <span className="font-mono">{prop.property_id}</span> • {prop.district}, {prop.state}
          </div>
          <div className="mt-1 text-xs text-slate-500 font-mono">{verificationId}</div>
        </div>
        <button
          className="rounded-xl bg-blue-700 px-4 py-3 text-sm font-bold text-white"
          onClick={() => window.open(`/api/report/${verificationId}`, "_blank")}
        >
          {ui.downloadReport}
        </button>
      </div>

      <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="lg:col-span-1">
          <RiskGauge
            score={Number(risk.risk_score ?? 0)}
            level={level}
            riskScoreLabel={ui.riskScore}
            levelDisplay={ui.riskLevelLabel[level] ?? level}
          />
          <div className="mt-4 rounded-xl border border-slate-200 bg-white p-4">
            <div className="text-sm font-semibold text-slate-800">{ui.recommendedAction}</div>
            <div className="mt-2 text-sm text-slate-700">{risk.recommended_action ?? "—"}</div>
          </div>
        </div>

        <div className="lg:col-span-2">
          <div className="flex flex-wrap gap-2 rounded-2xl border border-slate-200 bg-white p-2">
            {(["Overview", "Litigation", "Encumbrance", "Family Tree", "Clause Flags", "Blockchain"] as Tab[]).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`rounded-xl px-4 py-2 text-sm font-semibold ${
                  tab === t ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-800"
                }`}
              >
                {ui.tabs[t]}
              </button>
            ))}
          </div>

          <div className="mt-4">
            {tab === "Overview" ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                  {Object.entries({
                    "Seller Name": prop.seller_name,
                    "Survey Number": prop.survey_number,
                    "Khata Number": prop.khata_number,
                    District: prop.district,
                    "Registration Date": prop.registration_date,
                    "Property Area": `${prop.property_area ?? ""} ${prop.property_area_unit ?? ""}`.trim(),
                    "Document Type": prop.document_type
                  }).map(([k, v]) => (
                    <div key={k} className="rounded-xl bg-slate-50 p-4">
                      <div className="text-xs font-semibold text-slate-600">{ui.overviewFields[k] ?? k}</div>
                      <div className="mt-1 text-sm font-semibold text-slate-900">{(v as any) || "—"}</div>
                    </div>
                  ))}
                </div>
              </div>
            ) : null}

            {tab === "Litigation" ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                {(court.cases ?? []).length === 0 ? (
                  <div className="text-sm text-slate-700">{ui.noLitigation}</div>
                ) : (
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-left text-sm">
                      <thead>
                        <tr className="border-b border-slate-200 text-xs text-slate-600">
                          <th className="py-2 pr-3">{ui.tableCnr}</th>
                          <th className="py-2 pr-3">{ui.tableCourt}</th>
                          <th className="py-2 pr-3">{ui.tableType}</th>
                          <th className="py-2 pr-3">{ui.tableStatus}</th>
                          <th className="py-2 pr-3">{ui.tableFiling}</th>
                          <th className="py-2 pr-3">{ui.tableNextHearing}</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(court.cases ?? []).map((c: any) => (
                          <tr
                            key={c.cnr_number}
                            className={`border-b border-slate-100 ${
                              (c.current_status ?? "").toUpperCase() === "PENDING" ? "border-l-4 border-l-red-500" : ""
                            }`}
                          >
                            <td className="py-2 pr-3 font-mono text-xs">{c.cnr_number}</td>
                            <td className="py-2 pr-3">{c.court_name}</td>
                            <td className="py-2 pr-3">{c.case_type}</td>
                            <td className="py-2 pr-3 font-semibold">{c.current_status}</td>
                            <td className="py-2 pr-3">{c.filing_date}</td>
                            <td className="py-2 pr-3">{c.next_hearing_date || "—"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>
            ) : null}

            {tab === "Encumbrance" ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 space-y-4">
                <div className="rounded-xl bg-slate-50 p-4">
                  <div className="text-sm font-semibold text-slate-800">{ui.encumbranceSummary}</div>
                  <div className="mt-1 text-sm text-slate-700">{enc.encumbrance_summary}</div>
                </div>
                <div className="grid grid-cols-1 gap-3 md:grid-cols-3">
                  <div className="rounded-xl border border-slate-200 p-4">
                    <div className="text-xs text-slate-600">{ui.encumbranceType}</div>
                    <div className="mt-1 text-sm font-bold">{enc.encumbrance_type}</div>
                  </div>
                  <div className="rounded-xl border border-slate-200 p-4">
                    <div className="text-xs text-slate-600">{ui.mortgage}</div>
                    <div className="mt-1 text-sm font-bold">{enc.mortgage_found ? ui.yes : ui.no}</div>
                  </div>
                  <div className="rounded-xl border border-slate-200 p-4">
                    <div className="text-xs text-slate-600">{ui.undischargedAmount}</div>
                    <div className="mt-1 text-sm font-bold">Rs. {enc.undischarged_amount ?? 0}</div>
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 p-4">
                  <div className="text-sm font-semibold text-slate-800">{ui.ecCoverageDemo}</div>
                  <div className="mt-2 h-3 w-full rounded-full bg-slate-200">
                    <div className="h-3 rounded-full bg-green-500" style={{ width: "100%" }} />
                  </div>
                  <div className="mt-2 text-xs text-slate-600">{ui.ecCoverageNote}</div>
                </div>
              </div>
            ) : null}

            {tab === "Family Tree" ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
                  <div className="lg:col-span-2">
                    <FamilyTree data={fam.d3_tree} onNodeClick={setSelectedNode} />
                  </div>
                  <div className="lg:col-span-1">
                    <div className="rounded-xl border border-slate-200 p-4">
                      <div className="text-sm font-semibold text-slate-800">{ui.personDetails}</div>
                      <div className="mt-2 text-sm text-slate-700">
                        {selectedNode ? (
                          <>
                            <div className="font-semibold">{selectedNode.name}</div>
                            <div className="text-xs text-slate-500">
                              {ui.statusPrefix} {selectedNode.status}
                            </div>
                          </>
                        ) : (
                          ui.clickNodeHint
                        )}
                      </div>
                    </div>
                    <div className="mt-4 rounded-xl border border-slate-200 p-4">
                      <div className="text-sm font-semibold text-slate-800">{ui.missingConsent}</div>
                      <div className="mt-2 text-sm text-slate-700">
                        {(fam.missing_consent_signatures ?? []).length ? (
                          <ul className="list-disc pl-5">
                            {(fam.missing_consent_signatures ?? []).map((x: string) => (
                              <li key={x}>{x}</li>
                            ))}
                          </ul>
                        ) : (
                          ui.none
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            ) : null}

            {tab === "Clause Flags" ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6">
                <div className="flex items-center gap-2">
                  <div className="text-sm font-semibold text-slate-800">{ui.filter}</div>
                  {(["ALL", "LOW", "MEDIUM", "HIGH"] as const).map((f) => (
                    <button
                      key={f}
                      onClick={() => setFilter(f)}
                      className={`rounded-full px-3 py-1 text-xs font-bold ${
                        filter === f ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-800"
                      }`}
                    >
                      {ui.riskFilters[f]}
                    </button>
                  ))}
                </div>
                <div className="mt-4 space-y-3">
                  {!flags.length ? (
                    <div className="text-sm text-slate-700">{ui.noClauseRisks}</div>
                  ) : (
                    flags.map((c: any) => (
                      <div key={c.clause_id} className="rounded-xl border border-slate-200 p-4">
                        <div className="flex flex-wrap items-center gap-2">
                          <div className="font-mono text-xs">{c.clause_id}</div>
                          <div className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold">{c.risk_category}</div>
                          <div
                            className={`rounded-full px-3 py-1 text-xs font-bold ${
                              c.risk_level === "HIGH"
                                ? "bg-red-100 text-red-800"
                                : c.risk_level === "MEDIUM"
                                  ? "bg-amber-100 text-amber-800"
                                  : "bg-green-100 text-green-800"
                            }`}
                          >
                            {ui.riskLevelLabel[(c.risk_level ?? "LOW").toUpperCase()] ?? c.risk_level}
                          </div>
                        </div>
                        <div className="mt-2 text-sm text-slate-800">{c.explanation}</div>
                        <div className="mt-2 text-xs text-slate-600">{c.applicable_law_section}</div>
                        <div className="mt-2 text-sm font-semibold text-slate-900">{c.recommended_action}</div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            ) : null}

            {tab === "Blockchain" ? (
              <div className="rounded-2xl border border-slate-200 bg-white p-6 grid grid-cols-1 gap-6 lg:grid-cols-2">
                <div className="space-y-3">
                  <div className="rounded-xl bg-slate-50 p-4">
                    <div className="text-xs text-slate-600">{ui.transactionHash}</div>
                    <div className="mt-1 font-mono text-xs break-all">{bc.tx_hash}</div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-4">
                    <div className="text-xs text-slate-600">{ui.network}</div>
                    <div className="mt-1 text-sm font-semibold">{bc.network}</div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-4">
                    <div className="text-xs text-slate-600">{ui.documentHash}</div>
                    <div className="mt-1 font-mono text-xs break-all">{bc.document_hash_hex}</div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-4">
                    <div className="text-xs text-slate-600">{ui.courtTrailHash}</div>
                    <div className="mt-1 font-mono text-xs break-all">{bc.court_trail_hash_hex}</div>
                  </div>
                  <a
                    className="inline-block rounded-xl bg-blue-700 px-4 py-3 text-sm font-bold text-white"
                    href={polygonscanTxHref(bc.tx_hash)}
                    target="_blank"
                    rel="noreferrer"
                  >
                    {ui.verifyPolygon}
                  </a>
                </div>
                <QRDisplay qrBase64={bc.qr_code_base64} txHash={bc.tx_hash} copyLabel={ui.copyHash} />
              </div>
            ) : null}
          </div>
        </div>
      </div>
    </div>
  );
}
