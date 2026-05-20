import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import Upload from "./pages/Upload";
import Dashboard from "./pages/Dashboard";
import Results from "./pages/Results";
import Verify from "./pages/Verify";

export default function App() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Routes>
        <Route path="/" element={<Upload />} />
        <Route path="/dashboard/:verificationId" element={<Dashboard />} />
        <Route path="/results/:verificationId" element={<Results />} />
        <Route path="/verify/:txHash" element={<Verify />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </div>
  );
}

