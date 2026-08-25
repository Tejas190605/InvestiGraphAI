"use client";

import React, { useEffect, useState } from "react";
import { useAuth } from "@/context/auth-context";
import { getSystemHealthApi, SystemHealthResponse } from "@/services/system-api";

export function SystemStatusWorkspace() {
  const { accessToken } = useAuth();
  const [health, setHealth] = useState<SystemHealthResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchHealth = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getSystemHealthApi(accessToken || undefined);
      setHealth(data);
    } catch (err: unknown) {
      if (err instanceof Error) setError(err.message);
      else setError("Failed to connect to backend diagnostics.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHealth();
  }, [accessToken]);

  const getStatusBadge = (status: string) => {
    switch (status) {
      case "healthy":
        return <span className="rounded bg-emerald-500/10 border border-emerald-500/30 px-2 py-0.5 text-xs font-semibold text-emerald-400">Healthy</span>;
      case "degraded":
        return <span className="rounded bg-amber-500/10 border border-amber-500/30 px-2 py-0.5 text-xs font-semibold text-amber-300">Degraded (Fallback Active)</span>;
      default:
        return <span className="rounded bg-rose-500/10 border border-rose-500/30 px-2 py-0.5 text-xs font-semibold text-rose-400">Unavailable</span>;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-xl font-bold text-white">System Diagnostics & Health</h2>
          <p className="text-xs text-slate-400">Observability status for backend dependencies and analytical engines.</p>
        </div>
        <button
          onClick={fetchHealth}
          className="rounded-lg bg-slate-800 border border-slate-700 px-3 py-1.5 text-xs font-semibold text-slate-200 hover:text-white"
        >
          Refresh Status
        </button>
      </div>

      {loading ? (
        <div className="rounded-xl border border-slate-800 bg-[#101722] p-8 text-center text-xs text-slate-400">
          Probing system diagnostics...
        </div>
      ) : error ? (
        <div className="rounded-xl border border-rose-800 bg-rose-950/20 p-6 text-xs text-rose-300">
          {error}
        </div>
      ) : health ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-xl border border-slate-800 bg-[#101722] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-400">PostgreSQL DB</span>
              {getStatusBadge(health.components.postgresql.status)}
            </div>
            <p className="text-[11px] text-slate-500">Core database & case persistence</p>
            {health.components.postgresql.latency_ms !== undefined && (
              <p className="text-[10px] font-mono text-slate-400">Latency: {health.components.postgresql.latency_ms} ms</p>
            )}
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#101722] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-400">Neo4j Graph</span>
              {getStatusBadge(health.components.neo4j.status)}
            </div>
            <p className="text-[11px] text-slate-500">
              {health.components.neo4j.status === "healthy" ? "Neo4j Active" : "NetworkX Fallback Engaged"}
            </p>
            <p className="text-[10px] font-mono text-slate-400">
              GDS Plugin: {health.components.neo4j.gds_available ? "Available" : "Not Installed"}
            </p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#101722] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-400">Ollama Local AI</span>
              {getStatusBadge(health.components.ollama.status)}
            </div>
            <p className="text-[11px] text-slate-500">
              {health.components.ollama.status === "healthy" ? `Model: ${health.components.ollama.model}` : "FakeLLM Fallback Engaged"}
            </p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#101722] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-400">Evidence Storage</span>
              {getStatusBadge(health.components.storage.status)}
            </div>
            <p className="text-[11px] text-slate-500">Local volume write access verified</p>
          </div>
        </div>
      ) : null}
    </div>
  );
}
