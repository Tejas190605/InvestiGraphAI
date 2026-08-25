"use client";

import { useEffect, useState } from "react";
import { getSystemHealthApi, SystemHealthResponse } from "@/services/system-api";
import { Badge } from "@/components/ui/badge";
import { StatusIcon, DatabaseIcon, CpuIcon, ShieldIcon } from "@/components/ui/icons";

export function ServiceStatusPanel() {
  const [health, setHealth] = useState<SystemHealthResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function checkServices() {
      try {
        const data = await getSystemHealthApi();
        setHealth(data);
      } catch {
        setHealth(null);
      } finally {
        setLoading(false);
      }
    }
    void checkServices();
  }, []);

  const getBadgeVariant = (status?: string) => {
    if (status === "healthy") return "success";
    if (status === "degraded") return "warning";
    return "error";
  };

  return (
    <section className="mx-auto max-w-5xl space-y-6">
      <div className="border-b border-white/10 pb-4">
        <div className="flex items-center gap-2">
          <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
            Engineering Diagnostic Panel
          </span>
        </div>
        <h2 className="mt-1 text-2xl font-bold text-white tracking-tight">System Infrastructure Diagnostics</h2>
        <p className="mt-1 text-xs text-slate-400">
          Real-time readiness probes for PostgreSQL, Neo4j Graph, Ollama Local AI, and Evidence Storage.
        </p>
      </div>

      <div className="rounded-lg border border-white/10 bg-[#0d1117] p-6 space-y-6">
        {loading ? (
          <div className="py-12 text-center text-xs text-slate-400 font-mono">Probing infrastructure readiness...</div>
        ) : health ? (
          <div className="grid gap-4 sm:grid-cols-2">
            {/* PostgreSQL */}
            <div className="rounded border border-white/10 bg-[#131922] p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <DatabaseIcon size={20} className="text-[#3dd3b2]" />
                <div>
                  <p className="text-xs font-semibold text-white">PostgreSQL Database</p>
                  <p className="text-[10px] font-mono text-slate-500">Relational & Application Store</p>
                </div>
              </div>
              <Badge variant={getBadgeVariant(health.components.postgresql.status)}>
                {health.components.postgresql.status}
              </Badge>
            </div>

            {/* Neo4j */}
            <div className="rounded border border-white/10 bg-[#131922] p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <StatusIcon size={20} className="text-sky-400" />
                <div>
                  <p className="text-xs font-semibold text-white">Neo4j Graph Engine</p>
                  <p className="text-[10px] font-mono text-slate-500">
                    {health.components.neo4j.status === "healthy" ? "Neo4j Cypher Active" : "NetworkX Engine Active"}
                  </p>
                </div>
              </div>
              <Badge variant={getBadgeVariant(health.components.neo4j.status)}>
                {health.components.neo4j.status}
              </Badge>
            </div>

            {/* Ollama AI */}
            <div className="rounded border border-white/10 bg-[#131922] p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <CpuIcon size={20} className="text-indigo-400" />
                <div>
                  <p className="text-xs font-semibold text-white">Ollama Local AI</p>
                  <p className="text-[10px] font-mono text-slate-500">
                    {health.components.ollama.status === "healthy" ? `Model: ${health.components.ollama.model}` : "FakeLLM Fallback Active"}
                  </p>
                </div>
              </div>
              <Badge variant={getBadgeVariant(health.components.ollama.status)}>
                {health.components.ollama.status}
              </Badge>
            </div>

            {/* Storage */}
            <div className="rounded border border-white/10 bg-[#131922] p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <ShieldIcon size={20} className="text-emerald-400" />
                <div>
                  <p className="text-xs font-semibold text-white">Evidence Storage</p>
                  <p className="text-[10px] font-mono text-slate-500">Local Volume Storage Granted</p>
                </div>
              </div>
              <Badge variant={getBadgeVariant(health.components.storage.status)}>
                {health.components.storage.status}
              </Badge>
            </div>
          </div>
        ) : (
          <div className="py-12 text-center text-xs text-rose-400 font-mono">Backend diagnostic service unavailable.</div>
        )}
      </div>
    </section>
  );
}
