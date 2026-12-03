"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, GitFork, ShieldAlert, FolderKanban, Activity } from "lucide-react";
import { useAuth } from "@/context/auth-context";
import { getApiOrigin } from "@/lib/api-base";

interface CaseItem {
  id: string;
  case_id: string;
  name: string;
  description?: string;
  priority: string;
  status: string;
}

export function DashboardPlaceholder() {
  const { accessToken, user } = useAuth();
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [graphStats, setGraphStats] = useState<{ node_count: number; relationship_count: number } | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!accessToken) {
      setLoading(false);
      return;
    }
    const apiBase = getApiOrigin();
    fetch(`${apiBase}/api/v1/cases`, {
      headers: { Authorization: `Bearer ${accessToken}` },
      credentials: "include",
    })
      .then((r) => (r.ok ? r.json() : { items: [] }))
      .then(async (data) => {
        const items: CaseItem[] = data?.items || [];
        setCases(items);
        if (items[0]?.id) {
          const sr = await fetch(`${apiBase}/api/v1/cases/${items[0].id}/graph/stats`, {
            headers: { Authorization: `Bearer ${accessToken}` },
            credentials: "include",
          });
          if (sr.ok) {
            setGraphStats(await sr.json());
          }
        }
      })
      .catch(() => {})
      .finally(() => setLoading(false));
  }, [accessToken]);

  const primaryCase = cases[0];

  return (
    <section className="mx-auto max-w-6xl space-y-8">
      <div className="flex flex-col gap-4 border-b border-slate-800/80 pb-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#3dd3b2]">
            Investigative Intelligence Workspace
          </p>
          <h2 className="mt-2 text-3xl font-semibold tracking-tight text-white">
            {primaryCase ? `${primaryCase.case_id}: ${primaryCase.name}` : "Case & Graph Command Center"}
          </h2>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
            Entity resolution, relationship graph exploration, anomaly detection, and evidence provenance powered by FastAPI, PostgreSQL, and NetworkX.
          </p>
        </div>
        {primaryCase && (
          <Link
            href={`/cases/${primaryCase.id}`}
            className="inline-flex items-center gap-2 rounded-lg bg-[#3dd3b2] px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-[#34be9f]"
          >
            <GitFork className="h-4 w-4" />
            Open Graph Workspace
            <ArrowRight className="h-4 w-4" />
          </Link>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <article className="rounded-xl border border-slate-800 bg-[#111927] p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Active Cases</span>
            <FolderKanban className="h-4 w-4 text-[#3dd3b2]" />
          </div>
          <p className="mt-3 text-2xl font-bold tabular-nums text-white">{loading ? "—" : cases.length}</p>
          <p className="mt-1 text-xs text-slate-500">Scoped to {user?.username || "analyst"}</p>
        </article>
        <article className="rounded-xl border border-slate-800 bg-[#111927] p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Graph Entities</span>
            <GitFork className="h-4 w-4 text-cyan-400" />
          </div>
          <p className="mt-3 text-2xl font-bold tabular-nums text-white">
            {graphStats ? graphStats.node_count : loading ? "—" : 0}
          </p>
          <p className="mt-1 text-xs text-slate-500">Canonical nodes in active case</p>
        </article>
        <article className="rounded-xl border border-slate-800 bg-[#111927] p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Mapped Relationships</span>
            <Activity className="h-4 w-4 text-emerald-400" />
          </div>
          <p className="mt-3 text-2xl font-bold tabular-nums text-white">
            {graphStats ? graphStats.relationship_count : loading ? "—" : 0}
          </p>
          <p className="mt-1 text-xs text-slate-500">PostgreSQL NetworkX fallback</p>
        </article>
        <article className="rounded-xl border border-slate-800 bg-[#111927] p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Case Priority</span>
            <ShieldAlert className="h-4 w-4 text-amber-400" />
          </div>
          <p className="mt-3 text-2xl font-bold text-amber-300">{primaryCase?.priority || "HIGH"}</p>
          <p className="mt-1 text-xs text-slate-500">Status: {primaryCase?.status || "ACTIVE"}</p>
        </article>
      </div>

      <div className="rounded-xl border border-slate-800 bg-[#111927] p-6">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-white">Assigned Investigation Cases</h3>
          <Link href="/cases" className="text-xs font-medium text-[#3dd3b2] hover:underline">
            View all cases →
          </Link>
        </div>
        {loading ? (
          <p className="mt-4 text-sm text-slate-400">Loading investigation cases...</p>
        ) : cases.length === 0 ? (
          <p className="mt-4 text-sm text-slate-400">No cases found for this session.</p>
        ) : (
          <div className="mt-4 divide-y divide-slate-800/80">
            {cases.map((c) => (
              <div key={c.id} className="flex flex-col gap-3 py-4 sm:flex-row sm:items-center sm:justify-between">
                <div>
                  <div className="flex items-center gap-2.5">
                    <span className="rounded bg-cyan-500/10 px-2 py-0.5 font-mono text-xs font-medium text-cyan-300">
                      {c.case_id}
                    </span>
                    <span className="font-medium text-white">{c.name}</span>
                  </div>
                  {c.description && <p className="mt-1 text-xs text-slate-400">{c.description}</p>}
                </div>
                <Link
                  href={`/cases/${c.id}`}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-800/60 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-[#3dd3b2]/50 hover:text-white"
                >
                  Inspect Case & Graph
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
