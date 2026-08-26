"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/context/auth-context";
import {
  generateFindingsApi,
  getFindingDetailApi,
  listFindingsApi,
  reviewFindingApi,
} from "@/services/findings-api";
import { FindingListResponse, FindingSummary, InvestigationFinding } from "@/types/findings";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { InspectorDrawer } from "@/components/ui/inspector-drawer";
import { TableSkeleton } from "@/components/ui/skeleton";
import { FindingsIcon, RefreshIcon } from "@/components/ui/icons";

interface FindingsWorkspaceProps {
  caseId: string;
  caseCode?: string;
}

export function FindingsWorkspace({ caseId }: FindingsWorkspaceProps) {
  const { accessToken, user } = useAuth();
  const [data, setData] = useState<FindingListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [statusFilter, setStatusFilter] = useState<string>("");
  const [severityFilter, setSeverityFilter] = useState<string>("");
  const [typeFilter, setTypeFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");

  const [selectedFinding, setSelectedFinding] = useState<InvestigationFinding | null>(null);
  const [reviewModalFinding, setReviewModalFinding] = useState<FindingSummary | null>(null);
  const [reviewAction, setReviewAction] = useState<"CONFIRM" | "REJECT" | "SUBMIT_FOR_REVIEW">("CONFIRM");
  const [reviewNotes, setReviewNotes] = useState("");
  const [reviewSubmitting, setReviewSubmitting] = useState(false);

  const canEdit = user?.roles.some((r) => r === "ADMIN" || r === "ANALYST");

  const fetchFindings = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const res = await listFindingsApi(accessToken, caseId, {
        status: statusFilter || undefined,
        severity: severityFilter || undefined,
        finding_type: typeFilter || undefined,
        search: searchQuery || undefined,
      });
      setData(res);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load findings.");
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, caseId, statusFilter, severityFilter, typeFilter, searchQuery]);

  useEffect(() => {
    fetchFindings();
  }, [fetchFindings]);

  const handleGenerate = async () => {
    if (!accessToken) return;
    setGenerating(true);
    setError(null);
    try {
      await generateFindingsApi(accessToken, caseId, { include_ai_drafts: true });
      await fetchFindings();
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to generate findings.");
      }
    } finally {
      setGenerating(false);
    }
  };

  const handleOpenDetail = async (findingId: string) => {
    if (!accessToken) return;
    try {
      const detail = await getFindingDetailApi(accessToken, caseId, findingId);
      setSelectedFinding(detail);
    } catch (err: unknown) {
      alert("Failed to load finding detail.");
    }
  };

  const handleSubmitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!accessToken || !reviewModalFinding) return;
    setReviewSubmitting(true);
    try {
      await reviewFindingApi(accessToken, caseId, reviewModalFinding.id, {
        action: reviewAction,
        notes: reviewNotes.trim() || undefined,
      });
      setReviewModalFinding(null);
      setReviewNotes("");
      await fetchFindings();
    } catch (err: unknown) {
      alert("Failed to submit review.");
    } finally {
      setReviewSubmitting(false);
    }
  };

  const getStatusBadgeVariant = (status: string) => {
    switch (status) {
      case "CONFIRMED":
        return "success";
      case "PENDING_REVIEW":
        return "warning";
      case "REJECTED":
        return "error";
      case "DRAFT":
      default:
        return "neutral";
    }
  };

  const getSeverityBadgeVariant = (severity: string) => {
    switch (severity) {
      case "CRITICAL":
      case "HIGH":
        return "error";
      case "MEDIUM":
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
              Human Review & Case Intelligence
            </span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-tight">Structured Case Findings</h2>
          <p className="text-xs text-slate-400">
            Rule-generated investigation leads, analyst confirmations, and SHA-256 deduplicated findings.
          </p>
        </div>

        {canEdit && (
          <Button
            variant="primary"
            size="sm"
            isLoading={generating}
            onClick={handleGenerate}
            leftIcon={<RefreshIcon size={14} />}
          >
            Generate Findings
          </Button>
        )}
      </div>

      {/* Notifications */}
      {error && (
        <div className="rounded border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400 font-mono">
          {error}
        </div>
      )}

      {/* Summary Cards */}
      {data && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Total Findings</span>
            <p className="mt-0.5 text-xl font-bold text-white font-mono">{data.total}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Confirmed Leads</span>
            <p className="mt-0.5 text-xl font-bold text-[#3dd3b2] font-mono">{data.total_confirmed}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Pending Review</span>
            <p className="mt-0.5 text-xl font-bold text-amber-400 font-mono">{data.total_pending}</p>
          </div>
          <div className="rounded border border-white/10 bg-[#0d1117] p-3">
            <span className="text-[10px] font-mono text-slate-500 uppercase">Review Status</span>
            <div className="mt-1">
              <Badge variant="accent">ANALYST VERIFIED</Badge>
            </div>
          </div>
        </div>
      )}

      {/* Findings Table */}
      {loading ? (
        <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
          <TableSkeleton rows={5} columns={6} />
        </div>
      ) : data && data.findings.length > 0 ? (
        <div className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1117]">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="border-b border-white/10 bg-[#07090e] font-mono text-[10px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3">Finding ID</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Severity</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Review Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {data.findings.map((item: FindingSummary) => (
                  <tr key={item.id} className="hover:bg-white/5 transition-colors">
                    <td className="whitespace-nowrap px-4 py-3 font-mono font-semibold text-sky-400">
                      {item.finding_id || item.id.slice(0, 8)}
                    </td>
                    <td className="px-4 py-3 font-medium text-white">{item.title}</td>
                    <td className="px-4 py-3 font-mono text-slate-400">{item.finding_type}</td>
                    <td className="px-4 py-3">
                      <Badge variant={getSeverityBadgeVariant(item.severity)}>
                        {item.severity}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={getStatusBadgeVariant(item.status)}>
                        {item.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-right flex items-center justify-end gap-2">
                      <Button variant="ghost" size="sm" onClick={() => handleOpenDetail(item.id)}>
                        Inspect
                      </Button>
                      {canEdit && (
                        <Button variant="outline" size="sm" onClick={() => setReviewModalFinding(item)}>
                          Review
                        </Button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      ) : (
        <div className="rounded-lg border border-dashed border-white/15 bg-[#0d1117] p-8 text-center">
          <FindingsIcon size={32} className="mx-auto text-slate-500 mb-2" />
          <p className="text-sm font-medium text-slate-300">No Investigation Findings Generated</p>
          <p className="mt-1 text-xs text-slate-500">Generate findings from case analytics and entity resolution signals above.</p>
        </div>
      )}

      {/* Review Modal */}
      {reviewModalFinding && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-xs p-4">
          <div className="w-full max-w-md rounded-lg border border-white/15 bg-[#0d1117] p-6 shadow-2xl space-y-4">
            <div className="border-b border-white/10 pb-3">
              <h3 className="text-sm font-semibold text-white">Review Finding</h3>
              <p className="text-xs text-slate-400 font-mono mt-0.5">{reviewModalFinding.title}</p>
            </div>

            <form onSubmit={handleSubmitReview} className="space-y-4">
              <div>
                <label className="block text-[10px] font-mono text-slate-400 mb-1">REVIEW ACTION</label>
                <select
                  value={reviewAction}
                  onChange={(e) => setReviewAction(e.target.value as "CONFIRM" | "REJECT" | "SUBMIT_FOR_REVIEW")}
                  className="w-full rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-xs text-white font-mono outline-none"
                >
                  <option value="CONFIRM">CONFIRM FINDING (VERIFIED LEAD)</option>
                  <option value="REJECT">REJECT FINDING (FALSE POSITIVE)</option>
                  <option value="SUBMIT_FOR_REVIEW">SUBMIT FOR SECOND REVIEW</option>
                </select>
              </div>

              <div>
                <label className="block text-[10px] font-mono text-slate-400 mb-1">ANALYST NOTES</label>
                <textarea
                  rows={3}
                  placeholder="Rationale for review decision..."
                  value={reviewNotes}
                  onChange={(e) => setReviewNotes(e.target.value)}
                  className="w-full rounded border border-white/10 bg-[#131922] p-2.5 text-xs text-white placeholder-slate-500 font-mono outline-none"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button variant="ghost" size="sm" type="button" onClick={() => setReviewModalFinding(null)}>
                  Cancel
                </Button>
                <Button variant="primary" size="sm" type="submit" isLoading={reviewSubmitting}>
                  Submit Decision
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Inspector Drawer */}
      <InspectorDrawer
        isOpen={!!selectedFinding}
        onClose={() => setSelectedFinding(null)}
        title={`Finding: ${selectedFinding?.title}`}
        subtitle={`Type: ${selectedFinding?.finding_type} | Severity: ${selectedFinding?.severity}`}
      >
        {selectedFinding && (
          <div className="space-y-4 font-mono text-xs">
            <div className="rounded border border-white/10 bg-[#131922] p-3 space-y-2 text-[11px]">
              <div className="flex justify-between">
                <span className="text-slate-500">Status:</span>
                <Badge variant={getStatusBadgeVariant(selectedFinding.status)}>{selectedFinding.status}</Badge>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Fingerprint SHA-256:</span>
                <span className="text-sky-300 truncate max-w-[180px]">{selectedFinding.fingerprint}</span>
              </div>
            </div>

            <div>
              <h4 className="text-xs font-mono font-semibold text-white uppercase tracking-wider mb-2">Summary Observation</h4>
              <p className="text-slate-300 text-xs bg-black/40 p-3 rounded border border-white/10 leading-relaxed">
                {selectedFinding.summary}
              </p>
            </div>

            {selectedFinding.sources && selectedFinding.sources.length > 0 && (
              <div>
                <h4 className="text-xs font-mono font-semibold text-white uppercase tracking-wider mb-2">
                  Evidence Sources ({selectedFinding.sources.length})
                </h4>
                <div className="space-y-1.5 max-h-40 overflow-y-auto">
                  {selectedFinding.sources.map((src) => (
                    <div key={src.id} className="rounded border border-white/10 bg-[#131922] p-2 text-[11px] flex justify-between font-mono">
                      <span className="text-slate-400">{src.source_type}:</span>
                      <span className="text-sky-300 truncate max-w-[180px]">{src.reference_id}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {selectedFinding.reviews && selectedFinding.reviews.length > 0 && (
              <div>
                <h4 className="text-xs font-mono font-semibold text-white uppercase tracking-wider mb-2">
                  Analyst Review Audit Trail ({selectedFinding.reviews.length})
                </h4>
                <div className="space-y-1.5">
                  {selectedFinding.reviews.map((rev) => (
                    <div key={rev.id} className="rounded border border-white/10 bg-[#131922] p-2.5 text-[11px] space-y-1 font-mono">
                      <div className="flex justify-between text-[#3dd3b2] font-semibold">
                        <span>Action: {rev.action}</span>
                        <span className="text-slate-500">{new Date(rev.created_at).toLocaleDateString()}</span>
                      </div>
                      {rev.notes && <p className="text-slate-300 text-[10px]">Notes: {rev.notes}</p>}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </InspectorDrawer>
    </div>
  );
}
