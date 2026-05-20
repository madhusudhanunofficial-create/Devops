import React from "react";

export default function QRDisplay(props: { qrBase64: string; txHash: string; copyLabel?: string }) {
  const truncated = props.txHash ? props.txHash.slice(0, 10) + "…" + props.txHash.slice(-8) : "";
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4">
      {props.qrBase64 ? (
        <img
          className="mx-auto h-48 w-48"
          src={`data:image/png;base64,${props.qrBase64}`}
          alt="QR code"
        />
      ) : (
        <div className="mx-auto flex h-48 w-48 items-center justify-center rounded-lg bg-slate-100 text-sm text-slate-500">
          QR unavailable
        </div>
      )}
      <div className="mt-3 text-center font-mono text-xs text-slate-700">{truncated}</div>
      <div className="mt-2 flex justify-center">
        <button
          className="rounded-md bg-slate-900 px-3 py-2 text-xs font-semibold text-white"
          onClick={async () => {
            await navigator.clipboard.writeText(props.txHash);
          }}
        >
          {props.copyLabel ?? "Copy hash"}
        </button>
      </div>
    </div>
  );
}

