"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { useAuth } from "@/context/auth-context";
import {
  findShortestPathApi,
  getCaseGraphApi,
  getGraphStatsApi,
  projectCaseGraphApi,
} from "@/services/graph-api";
import { GraphData, GraphNode, GraphStats, PathData } from "@/types/graph";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { InspectorDrawer } from "@/components/ui/inspector-drawer";
import { GraphIcon, SearchIcon, RefreshIcon } from "@/components/ui/icons";

interface GraphWorkspaceProps {
  caseId: string;
  caseCode?: string;
  canEdit?: boolean;
}

const TYPE_COLORS: Record<string, { bg: string; border: string; text: string }> = {
  PERSON: { bg: "bg-amber-950/40", border: "border-amber-500/40", text: "text-amber-300" },
  PHONE: { bg: "bg-[#3dd3b2]/10", border: "border-[#3dd3b2]/40", text: "text-[#3dd3b2]" },
  EMAIL: { bg: "bg-emerald-950/40", border: "border-emerald-500/40", text: "text-emerald-300" },
  WALLET: { bg: "bg-purple-950/40", border: "border-purple-500/40", text: "text-purple-300" },
  DEVICE: { bg: "bg-rose-950/40", border: "border-rose-500/40", text: "text-rose-300" },
  IP: { bg: "bg-sky-950/40", border: "border-sky-500/40", text: "text-sky-300" },
  LOCATION: { bg: "bg-indigo-950/40", border: "border-indigo-500/40", text: "text-indigo-300" },
  EVIDENCE: { bg: "bg-slate-900/80", border: "border-slate-700", text: "text-slate-300" },
};

export function GraphWorkspace({ caseId, canEdit = true }: GraphWorkspaceProps) {
  const { accessToken } = useAuth();
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], edges: [] });
  const [stats, setStats] = useState<GraphStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [projecting, setProjecting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState("");
  const [selectedType, setSelectedType] = useState<string>("ALL");
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);

  const [pathSource, setPathSource] = useState<string>("");
  const [pathTarget, setPathTarget] = useState<string>("");
  const [pathResult, setPathResult] = useState<PathData | null>(null);
  const [calculatingPath, setCalculatingPath] = useState(false);

  const loadGraph = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await getCaseGraphApi(caseId, 200, accessToken || undefined);
      setGraphData(data);
      const statsData = await getGraphStatsApi(caseId, accessToken || undefined).catch(() => null);
      setStats(statsData);
    } catch (err: unknown) {
      setError((err as Error)?.message || "Failed to load graph data.");
    } finally {
      setLoading(false);
    }
  }, [caseId, accessToken]);

  useEffect(() => {
    loadGraph();
  }, [loadGraph]);

  const handleProjectGraph = async () => {
    setProjecting(true);
    setError(null);
    setSuccessMessage(null);
    try {
      const res = await projectCaseGraphApi(caseId, accessToken || undefined);
      setSuccessMessage(
        `Projected ${res.nodes_created} nodes and ${res.relationships_created} relationships into Neo4j in ${res.duration_ms}ms!`
      );
      await loadGraph();
    } catch (err: unknown) {
      setError((err as Error)?.message || "Failed to project graph.");
    } finally {
      setProjecting(false);
    }
  };

  const handleFindPath = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!pathSource || !pathTarget) return;
    setCalculatingPath(true);
    try {
      const res = await findShortestPathApi(caseId, pathSource, pathTarget, 5, accessToken || undefined);
      setPathResult(res);
    } catch (err: unknown) {
      setError((err as Error)?.message || "Failed to compute shortest path.");
    } finally {
      setCalculatingPath(false);
    }
  };

  const filteredNodes = useMemo(() => {
    return graphData.nodes.filter((node) => {
      const matchesSearch =
        searchQuery.trim() === "" ||
        node.label.toLowerCase().includes(searchQuery.toLowerCase()) ||
        node.id.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesType = selectedType === "ALL" || node.type === selectedType;
      return matchesSearch && matchesType;
    });
  }, [graphData.nodes, searchQuery, selectedType]);

  const nodeTypes = useMemo(() => {
    const types = new Set<string>();
    graphData.nodes.forEach((n) => types.add(n.type));
    return Array.from(types);
  }, [graphData.nodes]);

  return (
    <div className="space-y-6">
      {/* Workspace Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              Graph Projection Engine
            </span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-tight">Case Investigation Graph</h2>
          <p className="text-xs text-slate-400">
            Interactive node relationships, shortest path analysis, and graph projection controls.
          </p>
        </div>

        {canEdit && (
          <Button
            variant="primary"
            size="sm"
            isLoading={projecting}
            onClick={handleProjectGraph}
            leftIcon={<RefreshIcon size={14} />}
          >
            Project Graph to Neo4j
          </Button>
        )}
      </div>

      {/* Stats Cards */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Graph Nodes</span>
            <p className="mt-0.5 text-xl font-bold text-white font-mono">{stats.node_count}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Relationships</span>
            <p className="mt-0.5 text-xl font-bold text-sky-400 font-mono">{stats.relationship_count}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Entity Nodes</span>
            <p className="mt-0.5 text-xl font-bold text-[#3dd3b2] font-mono">{stats.entity_count}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Projection Status</span>
            <div className="mt-1 flex items-center gap-1.5">
              <Badge variant="accent">CASE SCOPED</Badge>
            </div>
          </div>
        </div>
      )}

      {/* Notifications */}
      {successMessage && (
        <div className="rounded border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-400 font-mono">
          {successMessage}
        </div>
      )}
      {error && (
        <div className="rounded border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400 font-mono">
          {error}
        </div>
      )}

      {/* Graph Toolbar & Controls */}
      <div className="flex flex-col md:flex-row items-center justify-between gap-3 rounded-lg border border-white/10 bg-[#0d1117] p-3">
        <div className="flex items-center gap-3 w-full md:w-auto">
          <div className="relative flex-1 md:w-64">
            <SearchIcon size={14} className="absolute left-3 top-2.5 text-slate-500" />
            <input
              type="text"
              placeholder="Search graph nodes..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full rounded border border-white/10 bg-[#131922] pl-9 pr-3 py-1.5 text-xs text-white placeholder-slate-500 font-mono outline-none focus:border-[#3dd3b2]"
            />
          </div>

          <select
            value={selectedType}
            onChange={(e) => setSelectedType(e.target.value)}
            className="rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-xs text-slate-300 font-mono outline-none focus:border-[#3dd3b2]"
          >
            <option value="ALL">All Entity Types</option>
            {nodeTypes.map((t) => (
              <option key={t} value={t}>
                {t}
              </option>
            ))}
          </select>
        </div>

        {/* Shortest Path Form */}
        <form onSubmit={handleFindPath} className="flex items-center gap-2 w-full md:w-auto">
          <span className="text-[10px] font-mono text-slate-500">Path:</span>
          <input
            type="text"
            placeholder="Source ID"
            value={pathSource}
            onChange={(e) => setPathSource(e.target.value)}
            className="w-24 rounded border border-white/10 bg-[#131922] px-2 py-1 text-xs text-white placeholder-slate-500 font-mono outline-none"
          />
          <span className="text-slate-500">&rarr;</span>
          <input
            type="text"
            placeholder="Target ID"
            value={pathTarget}
            onChange={(e) => setPathTarget(e.target.value)}
            className="w-24 rounded border border-white/10 bg-[#131922] px-2 py-1 text-xs text-white placeholder-slate-500 font-mono outline-none"
          />
          <Button type="submit" variant="secondary" size="sm" isLoading={calculatingPath}>
            Find Path
          </Button>
        </form>
      </div>

      {/* Path Result Banner */}
      {pathResult && (
        <div className="rounded border border-sky-500/30 bg-sky-500/10 p-3 text-xs text-sky-300 font-mono">
          <p className="font-semibold">Shortest Path Result (Length: {pathResult.path_length}):</p>
          <p className="mt-1">{pathResult.nodes.map((n) => n.label || n.id).join(" → ")}</p>
        </div>
      )}

      {/* Graph Visual Canvas / Nodes List */}
      <div className="rounded-lg border border-white/10 bg-[#0d1117] p-4 min-h-[400px]">
        {loading ? (
          <div className="py-24 text-center text-xs text-slate-400 font-mono">Loading graph canvas...</div>
        ) : filteredNodes.length > 0 ? (
          <div>
            <div className="flex items-center justify-between border-b border-white/10 pb-3 mb-4">
              <span className="text-xs font-mono font-semibold text-slate-400 uppercase tracking-wider">
                Graph Nodes Stream ({filteredNodes.length} visible)
              </span>
              <span className="text-[10px] font-mono text-slate-500">Click node to inspect relationships</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-3 max-h-[500px] overflow-y-auto pr-1">
              {filteredNodes.map((node) => {
                const style = TYPE_COLORS[node.type] || TYPE_COLORS.EVIDENCE;
                return (
                  <div
                    key={node.id}
                    onClick={() => setSelectedNode(node)}
                    className={`cursor-pointer rounded border ${style.border} ${style.bg} p-3 transition-all hover:scale-[1.02] shadow-xs`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className={`text-[10px] font-mono font-semibold ${style.text}`}>{node.type}</span>
                      <span className="text-[9px] font-mono text-slate-500">{node.id.slice(0, 8)}</span>
                    </div>
                    <p className="text-xs font-semibold text-white truncate">{node.label}</p>
                  </div>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="py-24 text-center">
            <GraphIcon size={32} className="mx-auto text-slate-500 mb-2" />
            <p className="text-sm font-medium text-slate-300">No Graph Projection Available</p>
            <p className="mt-1 text-xs text-slate-500">Project resolved case entities into Neo4j using the button above.</p>
          </div>
        )}
      </div>

      {/* Inspector Drawer */}
      <InspectorDrawer
        isOpen={!!selectedNode}
        onClose={() => setSelectedNode(null)}
        title={`Node: ${selectedNode?.label}`}
        subtitle={`ID: ${selectedNode?.id} | Type: ${selectedNode?.type}`}
      >
        {selectedNode && (
          <div className="space-y-4 font-mono text-xs">
            <div className="rounded border border-white/10 bg-[#131922] p-3 space-y-2 text-[11px]">
              <div className="flex justify-between">
                <span className="text-slate-500">Entity Type:</span>
                <span className="text-[#3dd3b2] font-semibold">{selectedNode.type}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Internal ID:</span>
                <span className="text-sky-300">{selectedNode.id}</span>
              </div>
            </div>

            <div>
              <h4 className="text-xs font-mono font-semibold text-white uppercase tracking-wider mb-2">Node Properties</h4>
              <pre className="overflow-x-auto text-[10px] font-mono text-slate-300 bg-black/40 p-2.5 rounded border border-white/10">
                {JSON.stringify(selectedNode.properties || {}, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </InspectorDrawer>
    </div>
  );
}
