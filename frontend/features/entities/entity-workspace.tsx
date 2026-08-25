"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/context/auth-context";
import {
  getResolutionStatsApi,
  listCaseEntitiesApi,
  listEntityCandidatesApi,
  reviewCandidateApi,
  runEntityResolutionApi,
} from "@/services/entity-api";
import { Entity, EntityCandidate, ResolutionStats } from "@/types/entity";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { InspectorDrawer } from "@/components/ui/inspector-drawer";
import { TableSkeleton } from "@/components/ui/skeleton";
import { EntityIcon, SearchIcon, RefreshIcon, CheckIcon, CloseIcon } from "@/components/ui/icons";

interface EntityWorkspaceProps {
  caseId: string;
  caseCode?: string;
  canEdit?: boolean;
}

export function EntityWorkspace({ caseId, canEdit = true }: EntityWorkspaceProps) {
  const { accessToken } = useAuth();
  const [activeSubTab, setActiveSubTab] = useState<"entities" | "candidates">("entities");

  const [stats, setStats] = useState<ResolutionStats | null>(null);
  const [entities, setEntities] = useState<Entity[]>([]);
  const [candidates, setCandidates] = useState<EntityCandidate[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const [selectedEntity, setSelectedEntity] = useState<Entity | null>(null);

  const fetchWorkspaceData = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const statsData = await getResolutionStatsApi(accessToken, caseId);
      setStats(statsData);

      if (activeSubTab === "entities") {
        const entRes = await listCaseEntitiesApi(accessToken, caseId, {
          search: search || undefined,
          entity_type: typeFilter || undefined,
          status: statusFilter || undefined,
          page,
          page_size: 15,
        });
        setEntities(entRes.items);
        setTotalPages(entRes.pages);
      } else {
        const candRes = await listEntityCandidatesApi(accessToken, caseId, {
          status: statusFilter || undefined,
          page,
          page_size: 15,
        });
        setCandidates(candRes.items);
        setTotalPages(candRes.pages);
      }
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load entity workspace data.");
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, caseId, activeSubTab, search, typeFilter, statusFilter, page]);

  useEffect(() => {
    fetchWorkspaceData();
  }, [fetchWorkspaceData]);

  const handleRunResolution = async () => {
    if (!accessToken) return;
    setRunning(true);
    setError(null);
    setSuccessMessage(null);
    try {
      const res = await runEntityResolutionApi(accessToken, caseId);
      setSuccessMessage(
        `Created ${res.entities_created} canonical entities and ${res.candidates_created} candidates (${res.auto_resolved} auto-resolved)!`
      );
      await fetchWorkspaceData();
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Entity resolution run failed.");
      }
    } finally {
      setRunning(false);
    }
  };

  const handleReviewCandidate = async (candidateId: string, status: "CONFIRMED" | "REJECTED") => {
    if (!accessToken) return;
    try {
      await reviewCandidateApi(accessToken, candidateId, status);
      await fetchWorkspaceData();
    } catch (err: unknown) {
      alert("Failed to review candidate match.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Workspace Banner & Stats */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              Entity Resolution Engine
            </span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-tight">Canonical Intelligence Profiles</h2>
          <p className="text-xs text-slate-400">
            Deterministic matching, candidate pair resolution, and canonical identity linkage.
          </p>
        </div>

        {canEdit && (
          <Button
            variant="primary"
            size="sm"
            isLoading={running}
            onClick={handleRunResolution}
            leftIcon={<RefreshIcon size={14} />}
          >
            Run Entity Resolution
          </Button>
        )}
      </div>

      {/* Stats Overview */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Total Entities</span>
            <p className="mt-0.5 text-xl font-bold text-white font-mono">{stats.total_entities}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Resolved Profiles</span>
            <p className="mt-0.5 text-xl font-bold text-[#3dd3b2] font-mono">{stats.resolved_entities}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Review Required</span>
            <p className="mt-0.5 text-xl font-bold text-amber-400 font-mono">{stats.review_required}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">High Confidence Matches</span>
            <p className="mt-0.5 text-xl font-bold text-sky-400 font-mono">{stats.high_confidence_matches}</p>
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

      {/* Mode Sub-Tabs */}
      <div className="flex border-b border-white/10 gap-4 text-xs font-medium">
        <button
          onClick={() => {
            setActiveSubTab("entities");
            setPage(1);
          }}
          className={`pb-2 transition-colors border-b-2 font-mono ${
            activeSubTab === "entities"
              ? "border-[#3dd3b2] text-[#3dd3b2] font-semibold"
              : "border-transparent text-slate-400 hover:text-white"
          }`}
        >
          Canonical Entities ({stats?.total_entities ?? 0})
        </button>
        <button
          onClick={() => {
            setActiveSubTab("candidates");
            setPage(1);
          }}
          className={`pb-2 transition-colors border-b-2 font-mono ${
            activeSubTab === "candidates"
              ? "border-[#3dd3b2] text-[#3dd3b2] font-semibold"
              : "border-transparent text-slate-400 hover:text-white"
          }`}
        >
          Match Candidates ({stats?.review_required ?? 0})
        </button>
      </div>

      {/* SubTab 1: Entities Table */}
      {activeSubTab === "entities" && (
        <div className="space-y-4">
          <div className="flex items-center gap-3">
            <div className="relative flex-1 max-w-xs">
              <SearchIcon size={14} className="absolute left-3 top-2.5 text-slate-500" />
              <input
                type="text"
                placeholder="Search entities by name or code..."
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                className="w-full rounded border border-white/10 bg-[#131922] pl-9 pr-3 py-1.5 text-xs text-white placeholder-slate-500 font-mono outline-none focus:border-[#3dd3b2]"
              />
            </div>
          </div>

          {loading ? (
            <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
              <TableSkeleton rows={5} columns={5} />
            </div>
          ) : entities.length > 0 ? (
            <div className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1117]">
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs text-slate-300">
                  <thead className="border-b border-white/10 bg-[#07090e] font-mono text-[10px] uppercase tracking-wider text-slate-400">
                    <tr>
                      <th className="px-4 py-3">Entity ID</th>
                      <th className="px-4 py-3">Canonical Name</th>
                      <th className="px-4 py-3">Entity Type</th>
                      <th className="px-4 py-3">Confidence</th>
                      <th className="px-4 py-3">Identifiers</th>
                      <th className="px-4 py-3 text-right">Inspector</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {entities.map((ent) => (
                      <tr key={ent.id} className="transition-colors hover:bg-white/5">
                        <td className="whitespace-nowrap px-4 py-3 font-mono font-semibold text-sky-400">
                          {ent.entity_id || ent.id.slice(0, 8)}
                        </td>
                        <td className="px-4 py-3 font-medium text-white flex items-center gap-2">
                          <EntityIcon size={14} className="text-[#3dd3b2]" />
                          <span>{ent.canonical_name}</span>
                        </td>
                        <td className="px-4 py-3 font-mono text-slate-400">{ent.entity_type}</td>
                        <td className="px-4 py-3 font-mono text-[#3dd3b2] font-semibold">
                          {(ent.confidence * 100).toFixed(0)}%
                        </td>
                        <td className="px-4 py-3 font-mono text-[11px] text-slate-400">
                          {ent.identifiers?.length ?? 0} attributes
                        </td>
                        <td className="px-4 py-3 text-right">
                          <Button variant="ghost" size="sm" onClick={() => setSelectedEntity(ent)}>
                            Inspect Profile
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ) : (
            <div className="rounded-lg border border-dashed border-white/15 bg-[#0d1117] p-8 text-center">
              <EntityIcon size={32} className="mx-auto text-slate-500 mb-2" />
              <p className="text-sm font-medium text-slate-300">No Resolved Entities Found</p>
              <p className="mt-1 text-xs text-slate-500">Run entity resolution after uploading case evidence files.</p>
            </div>
          )}
        </div>
      )}

      {/* SubTab 2: Candidates Stream */}
      {activeSubTab === "candidates" && (
        <div className="space-y-4">
          {loading ? (
            <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
              <TableSkeleton rows={4} columns={4} />
            </div>
          ) : candidates.length > 0 ? (
            <div className="space-y-3">
              {candidates.map((cand) => (
                <div
                  key={cand.id}
                  className="rounded-lg border border-white/10 bg-[#0d1117] p-4 flex flex-col md:flex-row md:items-center justify-between gap-4"
                >
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <Badge variant={cand.status === "CANDIDATE" ? "warning" : "success"}>
                        MATCH CONFIDENCE: {(cand.confidence * 100).toFixed(0)}%
                      </Badge>
                      <span className="font-mono text-[11px] text-slate-500">Rule: {cand.match_type}</span>
                    </div>
                    <p className="text-xs text-slate-300">
                      Candidate match pair between <strong className="text-white">{cand.source_entity?.canonical_name || cand.source_entity_id.slice(0, 8)}</strong> and{" "}
                      <strong className="text-white">{cand.target_entity?.canonical_name || cand.target_entity_id.slice(0, 8)}</strong>
                    </p>
                    {cand.explanation && (
                      <div className="mt-2 rounded bg-black/40 border border-white/10 p-2 font-mono text-[11px] text-amber-300 flex items-start gap-1.5">
                        <span className="text-slate-500 uppercase tracking-wider text-[9px] font-semibold shrink-0">Match Signal:</span>
                        <span>{cand.explanation}</span>
                      </div>
                    )}
                  </div>

                  {canEdit && cand.status === "CANDIDATE" && (
                    <div className="flex gap-2">
                      <Button
                        variant="primary"
                        size="sm"
                        leftIcon={<CheckIcon size={13} />}
                        onClick={() => handleReviewCandidate(cand.id, "CONFIRMED")}
                      >
                        Approve Link
                      </Button>
                      <Button
                        variant="danger"
                        size="sm"
                        leftIcon={<CloseIcon size={13} />}
                        onClick={() => handleReviewCandidate(cand.id, "REJECTED")}
                      >
                        Reject Pair
                      </Button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          ) : (
            <div className="rounded-lg border border-dashed border-white/15 bg-[#0d1117] p-8 text-center">
              <p className="text-sm font-medium text-slate-300">No Candidate Matches Pending Review</p>
              <p className="mt-1 text-xs text-slate-500">All candidate entity pairs have been processed.</p>
            </div>
          )}
        </div>
      )}

      {/* Inspector Drawer */}
      <InspectorDrawer
        isOpen={!!selectedEntity}
        onClose={() => setSelectedEntity(null)}
        title={`Entity: ${selectedEntity?.canonical_name}`}
        subtitle={`Code: ${selectedEntity?.entity_id} | Type: ${selectedEntity?.entity_type}`}
      >
        {selectedEntity && (
          <div className="space-y-4">
            <div className="rounded border border-white/10 bg-[#131922] p-3 space-y-2 font-mono text-[11px]">
              <div className="flex justify-between">
                <span className="text-slate-500">Canonical Name:</span>
                <span className="text-white font-semibold">{selectedEntity.canonical_name}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Confidence Score:</span>
                <span className="text-[#3dd3b2]">{(selectedEntity.confidence * 100).toFixed(0)}%</span>
              </div>
            </div>

            <div>
              <h4 className="text-xs font-mono font-semibold text-white uppercase tracking-wider mb-2">
                Identifiers ({selectedEntity.identifiers?.length ?? 0})
              </h4>
              <div className="space-y-1.5 max-h-60 overflow-y-auto">
                {selectedEntity.identifiers?.map((attr) => (
                  <div key={attr.id} className="rounded border border-white/10 bg-[#131922] p-2 text-[11px] flex justify-between font-mono">
                    <span className="text-slate-400">{attr.identifier_type}:</span>
                    <span className="text-sky-300">{attr.normalized_value}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </InspectorDrawer>
    </div>
  );
}
