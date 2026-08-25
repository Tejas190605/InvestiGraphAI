"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/context/auth-context";
import {
  getAnomalySummaryApi,
  getEntityAnomalyDetailApi,
  runAnomalyAnalysisApi,
} from "@/services/anomaly-api";
import {
  AnomalySummaryResponse,
  EntityAnomalyDetailResponse,
} from "@/types/anomaly";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { InspectorDrawer } from "@/components/ui/inspector-drawer";
import { TableSkeleton } from "@/components/ui/skeleton";
import { AnomalyIcon, RefreshIcon, AlertTriangleIcon } from "@/components/ui/icons";

interface AnomalyWorkspaceProps {
  caseId: string;
  caseCode?: string;
  canEdit?: boolean;
}

export function AnomalyWorkspace({ caseId, canEdit = true }: AnomalyWorkspaceProps) {
  const { accessToken } = useAuth();
  const [summary, setSummary] = useState<AnomalySummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [selectedEntityId, setSelectedEntityId] = useState<string | null>(null);
  const [entityDetail, setEntityDetail] = useState<EntityAnomalyDetailResponse | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const fetchSummary = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await getAnomalySummaryApi(accessToken, caseId);
      setSummary(data);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load anomaly detection summary.");
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, caseId]);

  useEffect(() => {
    fetchSummary();
  }, [fetchSummary]);

  const handleRunAnalysis = async () => {
    if (!accessToken) return;
    setAnalyzing(true);
    setError(null);
    try {
      await runAnomalyAnalysisApi(accessToken, caseId);
      await fetchSummary();
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to execute ML anomaly detection analysis.");
      }
    } finally {
      setAnalyzing(false);
    }
  };

  const handleInspectEntity = async (entityId: string) => {
    if (!accessToken) return;
    setSelectedEntityId(entityId);
    setLoadingDetail(true);
    try {
      const detail = await getEntityAnomalyDetailApi(accessToken, caseId, entityId);
      setEntityDetail(detail);
    } catch (err: unknown) {
      console.error("Failed to load entity anomaly detail", err);
    } finally {
      setLoadingDetail(false);
    }
  };

  const getPriorityBadgeVariant = (priority: string) => {
    switch (priority) {
      case "VERY_HIGH":
      case "HIGH":
        return "error";
      case "MODERATE":
        return "warning";
      case "LOW":
      default:
        return "neutral";
    }
  };

  return (
    <div className="space-y-6">
      {/* Workspace Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              ML Anomaly Engine
            </span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-tight">Investigation Prioritization</h2>
          <p className="text-xs text-slate-400">
            Isolation Forest feature deviations, risk indicator rules, and analytical review scores.
          </p>
        </div>

        {canEdit && (
          <Button
            variant="primary"
            size="sm"
            isLoading={analyzing}
            onClick={handleRunAnalysis}
            leftIcon={<RefreshIcon size={14} />}
          >
            Execute ML Analysis Run
          </Button>
        )}
      </div>

      {/* Analytics Disclaimer Notice */}
      <div className="rounded border border-amber-500/30 bg-amber-500/10 p-3 flex items-start gap-2.5 text-xs text-amber-300 font-mono">
        <AlertTriangleIcon size={16} className="text-amber-400 shrink-0 mt-0.5" />
        <div>
          <p className="font-semibold uppercase text-[10px]">ANALYTICAL PRIORITIZATION NOTICE</p>
          <p className="text-[11px] text-amber-300/90 leading-relaxed mt-0.5">
            Anomaly scores indicate statistical deviation from observed case baselines to assist investigator prioritization. High scores do not imply autonomous attribution or guilt.
          </p>
        </div>
      </div>

      {/* Notifications */}
      {error && (
        <div className="rounded border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400 font-mono">
          {error}
        </div>
      )}

      {/* Main Content */}
      {loading ? (
        <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
          <TableSkeleton rows={5} columns={5} />
        </div>
      ) : summary && summary.top_anomalous_entities?.length > 0 ? (
        <div className="space-y-6">
          {/* Summary Stat Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="rounded border border-white/10 bg-[#0d1117] p-3">
              <span className="text-[10px] font-mono text-slate-500 uppercase">Analyzed Entities</span>
              <p className="mt-0.5 text-xl font-bold text-white font-mono">{summary.total_entities_analyzed}</p>
            </div>
            <div className="rounded border border-white/10 bg-[#0d1117] p-3">
              <span className="text-[10px] font-mono text-slate-500 uppercase">Anomalies Count</span>
              <p className="mt-0.5 text-xl font-bold text-rose-400 font-mono">{summary.anomalous_entities_count}</p>
            </div>
            <div className="rounded border border-white/10 bg-[#0d1117] p-3">
              <span className="text-[10px] font-mono text-slate-500 uppercase">High Priority</span>
              <p className="mt-0.5 text-xl font-bold text-amber-400 font-mono">{summary.high_priority_count}</p>
            </div>
            <div className="rounded border border-white/10 bg-[#0d1117] p-3">
              <span className="text-[10px] font-mono text-slate-500 uppercase">Very High Priority</span>
              <p className="mt-0.5 text-xl font-bold text-rose-300 font-mono">{summary.very_high_priority_count}</p>
            </div>
          </div>

          {/* Anomaly Table */}
          <div className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1117]">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs text-slate-300">
                <thead className="border-b border-white/10 bg-[#07090e] font-mono text-[10px] uppercase tracking-wider text-slate-400">
                  <tr>
                    <th className="px-4 py-3">Entity ID</th>
                    <th className="px-4 py-3">Canonical Name</th>
                    <th className="px-4 py-3">Priority</th>
                    <th className="px-4 py-3">Anomaly Score</th>
                    <th className="px-4 py-3">Risk Indicators</th>
                    <th className="px-4 py-3 text-right">Inspector</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-white/5">
                  {summary.top_anomalous_entities.map((item) => (
                    <tr key={item.entity_id} className="hover:bg-white/5 transition-colors">
                      <td className="whitespace-nowrap px-4 py-3 font-mono font-semibold text-sky-400">
                        {item.entity_display_id || item.entity_id.slice(0, 8)}
                      </td>
                      <td className="px-4 py-3 font-medium text-white">{item.canonical_name || item.entity_id}</td>
                      <td className="px-4 py-3">
                        <Badge variant={getPriorityBadgeVariant(item.priority)}>
                          {item.priority}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 font-mono text-rose-400 font-semibold">
                        {(item.anomaly_score * 100).toFixed(1)}%
                      </td>
                      <td className="px-4 py-3 font-mono text-[11px] text-slate-400">
                        {item.indicators?.length ?? 0} indicators
                      </td>
                      <td className="px-4 py-3 text-right">
                        <Button variant="ghost" size="sm" onClick={() => handleInspectEntity(item.entity_id)}>
                          Inspect Breakdown
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-lg border border-dashed border-white/15 bg-[#0d1117] p-8 text-center">
          <AnomalyIcon size={32} className="mx-auto text-slate-500 mb-2" />
          <p className="text-sm font-medium text-slate-300">No Anomaly Run Available</p>
          <p className="mt-1 text-xs text-slate-500">Run Isolation Forest anomaly detection to score case entities.</p>
        </div>
      )}

      {/* Inspector Drawer */}
      <InspectorDrawer
        isOpen={!!selectedEntityId}
        onClose={() => setSelectedEntityId(null)}
        title={`Entity Breakdown: ${entityDetail?.canonical_name || selectedEntityId}`}
        subtitle={`ID: ${selectedEntityId} | Priority: ${entityDetail?.priority}`}
      >
        {loadingDetail ? (
          <div className="py-8 text-center text-xs text-slate-400 font-mono">Computing feature deviations...</div>
        ) : entityDetail ? (
          <div className="space-y-4 font-mono text-xs">
            <div className="rounded border border-white/10 bg-[#131922] p-3 space-y-2 text-[11px]">
              <div className="flex justify-between">
                <span className="text-slate-500">Anomaly Score:</span>
                <span className="text-rose-400 font-bold">{(entityDetail.anomaly_score * 100).toFixed(1)}%</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Priority Tier:</span>
                <Badge variant={getPriorityBadgeVariant(entityDetail.priority)}>{entityDetail.priority}</Badge>
              </div>
            </div>

            <div>
              <h4 className="text-xs font-mono font-semibold text-white uppercase tracking-wider mb-2">
                Triggered Risk Indicators ({entityDetail.risk_indicators?.length ?? 0})
              </h4>
              <div className="space-y-2">
                {entityDetail.risk_indicators?.map((ind, i) => (
                  <div key={i} className="rounded border border-white/10 bg-[#131922] p-2.5 text-[11px]">
                    <div className="flex justify-between font-semibold text-rose-300 mb-1">
                      <span>{ind.code}</span>
                      <span className="text-slate-400">{ind.severity}</span>
                    </div>
                    <p className="text-slate-400 text-[10px]">{ind.explanation}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        ) : null}
      </InspectorDrawer>
    </div>
  );
}
