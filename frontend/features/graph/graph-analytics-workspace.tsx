"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";
import { useAuth } from "@/context/auth-context";
import {
  fetchAnalyticsOverview,
  fetchCommunities,
  fetchEntityAnalyticsDetail,
  fetchTimelineAnalytics,
  fetchTransactionPatterns,
} from "@/services/graph-analytics-api";
import {
  AnalyticsOverviewResponse,
  CommunityItem,
  CommunityMemberItem,
  DegreeCentralityItem,
  EntityAnalyticsDetailResponse,
  EntityMetricItem,
  TimelineAnalyticsResponse,
  TransactionPatternsResponse,
} from "@/types/graph_analytics";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { InspectorDrawer } from "@/components/ui/inspector-drawer";
import { TableSkeleton } from "@/components/ui/skeleton";

interface GraphAnalyticsWorkspaceProps {
  caseId: string;
  caseCode?: string;
  onFocusEntityInGraph?: (entityId: string) => void;
}

export function GraphAnalyticsWorkspace({ caseId, caseCode, onFocusEntityInGraph }: GraphAnalyticsWorkspaceProps) {
  const { accessToken } = useAuth();
  const [overview, setOverview] = useState<AnalyticsOverviewResponse | null>(null);
  const [communities, setCommunities] = useState<CommunityItem[]>([]);
  const [transactions, setTransactions] = useState<TransactionPatternsResponse | null>(null);
  const [timeline, setTimeline] = useState<TimelineAnalyticsResponse | null>(null);
  const [selectedEntityId, setSelectedEntityId] = useState<string | null>(null);
  const [entityDetail, setEntityDetail] = useState<EntityAnalyticsDetailResponse | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "centrality" | "communities" | "transactions" | "timeline">("overview");
  const [txSubTab, setTxSubTab] = useState<"high_value" | "repeated" | "rapid" | "fan_in" | "fan_out">("high_value");

  const loadData = useCallback(async () => {
    if (!accessToken) return;
    try {
      setLoading(true);
      setError(null);

      const [ovData, commData, txData, timeData] = await Promise.all([
        fetchAnalyticsOverview(caseId, accessToken),
        fetchCommunities(caseId, accessToken),
        fetchTransactionPatterns(caseId, 10000, 24, accessToken),
        fetchTimelineAnalytics(caseId, undefined, undefined, accessToken),
      ]);

      setOverview(ovData);
      setCommunities(commData);
      setTransactions(txData);
      setTimeline(timeData);
    } catch (err: unknown) {
      const msg = err instanceof Error ? err.message : "Failed to load graph analytics.";
      setError(msg);
    } finally {
      setLoading(false);
    }
  }, [accessToken, caseId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleInspectEntity = async (entityId: string) => {
    setSelectedEntityId(entityId);
    try {
      const detail = await fetchEntityAnalyticsDetail(caseId, entityId, accessToken || undefined);
      setEntityDetail(detail);
    } catch {
      setEntityDetail(null);
    }
  };

  if (loading) {
    return (
      <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
        <TableSkeleton rows={5} columns={4} />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Workspace Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              Graph Intelligence Engine
            </span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-tight">Structural Analytics Dashboard</h2>
          <p className="text-xs text-slate-400">
            PageRank centrality, Louvain community clusters, rapid transaction bursts, and timeline velocity.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Badge variant="accent">
            ENGINE: {overview?.analytics_engine || "NETWORKX-FALLBACK"}
          </Badge>
          <Badge variant={overview?.is_stale ? "warning" : "success"}>
            PROJECTION: {overview?.is_stale ? "STALE" : "FRESH"}
          </Badge>
        </div>
      </div>

      {/* Notifications */}
      {error && (
        <div className="rounded border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400 font-mono">
          {error}
        </div>
      )}

      {/* Summary Cards */}
      {overview && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Analyzed Entities</span>
            <p className="mt-0.5 text-xl font-bold text-white font-mono">{overview.node_count}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Analyzed Edges</span>
            <p className="mt-0.5 text-xl font-bold text-sky-400 font-mono">{overview.relationship_count}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Communities Detected</span>
            <p className="mt-0.5 text-xl font-bold text-[#3dd3b2] font-mono">{overview.community_count}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Top PageRank</span>
            <p className="mt-0.5 text-xl font-bold text-amber-400 font-mono">
              {overview.top_pagerank_entities?.[0] ? (overview.top_pagerank_entities[0].score * 100).toFixed(1) + "%" : "N/A"}
            </p>
          </div>
        </div>
      )}

      {/* Workspace Analytics Mode Tabs */}
      <div className="flex border-b border-white/10 gap-4 text-xs font-medium">
        {(["overview", "centrality", "communities", "transactions", "timeline"] as const).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            className={`pb-2 transition-colors border-b-2 font-mono uppercase text-[11px] ${
              activeTab === tab
                ? "border-[#3dd3b2] text-[#3dd3b2] font-semibold"
                : "border-transparent text-slate-400 hover:text-white"
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tab 1: Overview Dashboard */}
      {activeTab === "overview" && overview && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Top PageRank Entities */}
          <div className="rounded-lg border border-white/10 bg-[#0d1117] p-4 space-y-3">
            <div className="flex justify-between items-center border-b border-white/10 pb-2">
              <h3 className="text-xs font-mono font-semibold text-white uppercase tracking-wider">Top PageRank Entities</h3>
              <Button variant="ghost" size="sm" onClick={() => setActiveTab("centrality")}>
                View All Rank
              </Button>
            </div>
            <div className="divide-y divide-white/5 text-xs">
              {overview.top_pagerank_entities.slice(0, 5).map((item: EntityMetricItem, idx: number) => (
                <div key={item.entity_id} className="py-2 flex justify-between items-center">
                  <div>
                    <span className="font-mono text-sky-400 font-semibold mr-2">#{idx + 1}</span>
                    <span className="font-medium text-white">{item.canonical_name || item.entity_id}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-[#3dd3b2] text-[11px]">{(item.score * 100).toFixed(2)}%</span>
                    <Button variant="ghost" size="sm" onClick={() => handleInspectEntity(item.entity_id)}>
                      Inspect
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Top Degree Centrality */}
          <div className="rounded-lg border border-white/10 bg-[#0d1117] p-4 space-y-3">
            <div className="flex justify-between items-center border-b border-white/10 pb-2">
              <h3 className="text-xs font-mono font-semibold text-white uppercase tracking-wider">Top Degree Hubs</h3>
              <Button variant="ghost" size="sm" onClick={() => setActiveTab("centrality")}>
                View All Hubs
              </Button>
            </div>
            <div className="divide-y divide-white/5 text-xs">
              {overview.top_degree_entities.slice(0, 5).map((item: DegreeCentralityItem, idx: number) => (
                <div key={item.entity_id} className="py-2 flex justify-between items-center">
                  <div>
                    <span className="font-mono text-amber-400 font-semibold mr-2">#{idx + 1}</span>
                    <span className="font-medium text-white">{item.canonical_name || item.entity_id}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-slate-300 text-[11px]">{item.degree} edges</span>
                    <Button variant="ghost" size="sm" onClick={() => handleInspectEntity(item.entity_id)}>
                      Inspect
                    </Button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab 2: Centrality Tables */}
      {activeTab === "centrality" && overview && (
        <div className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1117]">
          <table className="w-full text-left text-xs text-slate-300">
            <thead className="border-b border-white/10 bg-[#07090e] font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Rank</th>
                <th className="px-4 py-3">Entity ID</th>
                <th className="px-4 py-3">Canonical Name</th>
                <th className="px-4 py-3">PageRank Score</th>
                <th className="px-4 py-3 text-right">Inspector</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {overview.top_pagerank_entities.map((item: EntityMetricItem, idx: number) => (
                <tr key={item.entity_id} className="hover:bg-white/5 transition-colors">
                  <td className="px-4 py-3 font-mono font-semibold text-slate-500">#{idx + 1}</td>
                  <td className="px-4 py-3 font-mono text-sky-400">{item.entity_id}</td>
                  <td className="px-4 py-3 font-medium text-white">{item.canonical_name || item.entity_id}</td>
                  <td className="px-4 py-3 font-mono text-[#3dd3b2] font-semibold">{(item.score * 100).toFixed(4)}%</td>
                  <td className="px-4 py-3 text-right">
                    <Button variant="ghost" size="sm" onClick={() => handleInspectEntity(item.entity_id)}>
                      Inspect Detail
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Tab 3: Communities */}
      {activeTab === "communities" && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {communities.map((comm) => (
              <div key={comm.community_id} className="rounded-lg border border-white/10 bg-[#0d1117] p-4 space-y-3">
                <div className="flex justify-between items-center border-b border-white/10 pb-2">
                  <h4 className="text-xs font-mono font-semibold text-white uppercase tracking-wider">
                    Community Cluster #{comm.community_id}
                  </h4>
                  <Badge variant="indigo">{comm.member_count} Members</Badge>
                </div>
                <div className="space-y-1 text-xs">
                  {comm.representative_entities.map((m: CommunityMemberItem) => (
                    <div key={m.entity_id} className="flex justify-between font-mono text-[11px] py-1 border-b border-white/5">
                      <span className="text-slate-300">{m.canonical_name || m.entity_id}</span>
                      <span className="text-slate-500">{m.entity_type}</span>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Tab 4: Transaction Patterns */}
      {activeTab === "transactions" && transactions && (
        <div className="space-y-4">
          <div className="flex border-b border-white/10 gap-3 text-xs font-mono">
            {(["high_value", "repeated", "rapid", "fan_in", "fan_out"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTxSubTab(t)}
                className={`pb-1.5 uppercase ${
                  txSubTab === t ? "border-b-2 border-[#3dd3b2] text-[#3dd3b2] font-semibold" : "text-slate-500 hover:text-white"
                }`}
              >
                {t.replace("_", " ")}
              </button>
            ))}
          </div>

          <div className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1117] p-4">
            <p className="text-xs text-slate-400 font-mono">Displaying {txSubTab.replace("_", " ")} transactional evidence patterns.</p>
          </div>
        </div>
      )}

      {/* Tab 5: Timeline */}
      {activeTab === "timeline" && timeline && (
        <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5 space-y-4">
          <h3 className="text-xs font-mono font-semibold text-white uppercase tracking-wider">Investigation Activity Timeline</h3>
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={timeline.daily_timeline}>
                <XAxis dataKey="date" stroke="#64748b" fontSize={10} tickLine={false} />
                <YAxis stroke="#64748b" fontSize={10} tickLine={false} />
                <Tooltip contentStyle={{ backgroundColor: "#0d1117", borderColor: "rgba(255,255,255,0.1)", fontSize: "11px" }} />
                <Area type="monotone" dataKey="event_count" stroke="#3dd3b2" fill="#3dd3b2" fillOpacity={0.15} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Inspector Drawer */}
      <InspectorDrawer
        isOpen={!!selectedEntityId}
        onClose={() => setSelectedEntityId(null)}
        title={`Entity Analytics Detail`}
        subtitle={`ID: ${selectedEntityId}`}
      >
        {entityDetail ? (
          <div className="space-y-3 font-mono text-xs">
            <div className="rounded border border-white/10 bg-[#131922] p-3 space-y-1.5 text-[11px]">
              <div className="flex justify-between">
                <span className="text-slate-500">Degree:</span>
                <span className="text-white">{entityDetail.degree}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">PageRank Score:</span>
                <span className="text-[#3dd3b2]">{(entityDetail.pagerank_score * 100).toFixed(4)}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Betweenness Score:</span>
                <span className="text-sky-300">{(entityDetail.betweenness_score * 100).toFixed(4)}%</span>
              </div>
            </div>
          </div>
        ) : (
          <div className="py-8 text-center text-xs text-slate-500 font-mono">Loading entity metrics...</div>
        )}
      </InspectorDrawer>
    </div>
  );
}
