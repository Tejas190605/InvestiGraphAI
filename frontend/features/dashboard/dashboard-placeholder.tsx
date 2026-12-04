"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/context/auth-context";
import { getApiOrigin } from "@/lib/api-base";

interface CaseItem {
  id: string;
  case_id: string;
  name: string;
  description?: string;
  investigation_type?: string;
  priority: string;
  status: string;
}

export function DashboardPlaceholder() {
  const { accessToken, user } = useAuth();
  const [cases, setCases] = useState<CaseItem[]>([]);
  const [graphStats, setGraphStats] = useState<{ node_count: number; relationship_count: number } | null>(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [groupFilter, setGroupFilter] = useState("ALL");
  const [compareA, setCompareA] = useState<string>("");
  const [compareB, setCompareB] = useState<string>("");

  useEffect(() => {
    if (!accessToken) {
      setLoading(false);
      return;
    }
    const apiBase = getApiOrigin();
    Promise.all([
      fetch(`${apiBase}/api/v1/cases?page=1`, { headers: { Authorization: `Bearer ${accessToken}` }, credentials: "include" }).then((r) => (r.ok ? r.json() : { items: [] })),
      fetch(`${apiBase}/api/v1/cases?page=2`, { headers: { Authorization: `Bearer ${accessToken}` }, credentials: "include" }).then((r) => (r.ok ? r.json() : { items: [] })),
    ])
      .then(async ([p1, p2]) => {
        const merged = [...(p1?.items || []), ...(p2?.items || [])];
        const items: CaseItem[] = Array.from(new Map(merged.map((c: CaseItem) => [c.id, c])).values());
        setCases(items);
        if (items[0]?.id) {
          setCompareA(items[0].id);
          setCompareB(items[1]?.id || items[0].id);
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
  const groups = useMemo(
    () => ["ALL", ...Array.from(new Set(cases.map((c) => c.investigation_type || "GENERAL"))).sort()],
    [cases]
  );

  const filteredCases = useMemo(() => {
    const q = search.trim().toLowerCase();
    return cases.filter((c) => {
      const grpOk = groupFilter === "ALL" || (c.investigation_type || "GENERAL") === groupFilter;
      const qOk =
        !q ||
        c.case_id.toLowerCase().includes(q) ||
        c.name.toLowerCase().includes(q) ||
        (c.description || "").toLowerCase().includes(q);
      return grpOk && qOk;
    });
  }, [cases, groupFilter, search]);

  const caseObjA = cases.find((c) => c.id === compareA) || cases[0];
  const caseObjB = cases.find((c) => c.id === compareB) || cases[1] || cases[0];

  return (
    <section className="mx-auto max-w-6xl space-y-8">
      <div className="flex flex-col gap-4 border-b border-slate-800/80 pb-6 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-[#3dd3b2]">
            Investigative Intelligence Workspace
          </p>
          <h2 className="mt-2 text-3xl font-semibold tracking-tight text-white">
            {cases.length > 0 ? `${cases.length} Investigation Scenarios Loaded` : "Case & Graph Command Center"}
          </h2>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
            Browse 25 fictional investigation cases across 5 analytical groups, inspect NetworkX graphs, and compare entity topologies.
          </p>
        </div>
        {primaryCase && (
          <Link
            href={`/cases/${primaryCase.id}`}
            className="inline-flex items-center gap-2 rounded-lg bg-[#3dd3b2] px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-[#34be9f]"
          >
            Open Graph Workspace →
          </Link>
        )}
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <article className="rounded-xl border border-slate-800 bg-[#111927] p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Active Cases</span>
            <span className="text-[#3dd3b2]">●</span>
          </div>
          <p className="mt-3 text-2xl font-bold tabular-nums text-white">{loading ? "—" : cases.length}</p>
          <p className="mt-1 text-xs text-slate-500">Scoped to {user?.username || "analyst"}</p>
        </article>
        <article className="rounded-xl border border-slate-800 bg-[#111927] p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Lead Case Nodes</span>
            <span className="text-cyan-400">◆</span>
          </div>
          <p className="mt-3 text-2xl font-bold tabular-nums text-white">{graphStats ? graphStats.node_count : "—"}</p>
          <p className="mt-1 text-xs text-slate-500">Canonical nodes in active graph</p>
        </article>
        <article className="rounded-xl border border-slate-800 bg-[#111927] p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Lead Case Edges</span>
            <span className="text-emerald-400">⇄</span>
          </div>
          <p className="mt-3 text-2xl font-bold tabular-nums text-white">{graphStats ? graphStats.relationship_count : "—"}</p>
          <p className="mt-1 text-xs text-slate-500">PostgreSQL NetworkX fallback</p>
        </article>
        <article className="rounded-xl border border-slate-800 bg-[#111927] p-5">
          <div className="flex items-center justify-between text-xs font-medium text-slate-400">
            <span>Portfolio Entities</span>
            <span className="text-amber-400">▲</span>
          </div>
          <p className="mt-3 text-2xl font-bold tabular-nums text-white">{cases.length * 5}</p>
          <p className="mt-1 text-xs text-slate-500">Synthetic entities across cases</p>
        </article>
      </div>

      {/* Case Comparison */}
      {caseObjA && caseObjB && (
        <div className="rounded-xl border border-slate-800 bg-[#111927] p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-white">Compare Investigation Cases</h3>
            <div className="flex flex-wrap gap-2">
              <select
                value={caseObjA.id}
                onChange={(e) => setCompareA(e.target.value)}
                className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1 text-xs text-slate-200"
              >
                {cases.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.case_id}: {c.name}
                  </option>
                ))}
              </select>
              <select
                value={caseObjB.id}
                onChange={(e) => setCompareB(e.target.value)}
                className="rounded-lg bg-slate-950 border border-slate-700 px-2.5 py-1 text-xs text-slate-200"
              >
                {cases.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.case_id}: {c.name}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
            {[caseObjA, caseObjB].map((c) => (
              <div key={c.id} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[#3dd3b2] font-bold">{c.case_id}</span>
                  <span className="text-slate-400">{c.priority} • {c.investigation_type || "GENERAL"}</span>
                </div>
                <div className="font-semibold text-white">{c.name}</div>
                <div className="text-slate-400">{c.description}</div>
                <Link href={`/cases/${c.id}`} className="inline-block text-[#3dd3b2] hover:underline pt-1">
                  Inspect {c.case_id} Graph →
                </Link>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Search & Filterable 25-Case Library */}
      <div className="rounded-xl border border-slate-800 bg-[#111927] p-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <h3 className="text-base font-semibold text-white">
            Investigation Library ({filteredCases.length} of {cases.length})
          </h3>
          <div className="flex flex-wrap gap-2">
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search CASE ID or scenario..."
              className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-xs text-slate-200"
            />
            <select
              value={groupFilter}
              onChange={(e) => setGroupFilter(e.target.value)}
              className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-xs text-slate-200"
            >
              {groups.map((g) => (
                <option key={g} value={g}>
                  {g === "ALL" ? "All 5 Investigation Groups" : g}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-4 space-y-3">
          {filteredCases.length > 0 ? (
            filteredCases.map((c) => (
              <div
                key={c.id}
                className="flex flex-col justify-between gap-3 rounded-lg border border-slate-800 bg-slate-900/60 p-4 sm:flex-row sm:items-center"
              >
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded bg-[#3dd3b2]/15 px-2 py-0.5 text-xs font-mono font-semibold text-[#3dd3b2]">
                      {c.case_id}
                    </span>
                    <span className="text-[11px] text-slate-400">{c.investigation_type}</span>
                    <span className="text-sm font-medium text-white">{c.name}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-400">{c.description}</p>
                </div>
                <Link
                  href={`/cases/${c.id}`}
                  className="shrink-0 rounded-md border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-[#3dd3b2] hover:text-white"
                >
                  Inspect Case &amp; Graph →
                </Link>
              </div>
            ))
          ) : (
            <p className="text-sm text-slate-400">
              {loading ? "Loading synthetic investigation cases..." : "No matching cases found."}
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
