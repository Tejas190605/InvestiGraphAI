"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/context/auth-context";
import { CaseHeader } from "@/components/layout/case-header";
import { EntityWorkspace } from "@/features/entities/entity-workspace";
import { EvidenceWorkspace } from "@/features/evidence/evidence-workspace";
import { GraphWorkspace } from "@/features/graph/graph-workspace";
import { GraphAnalyticsWorkspace } from "@/features/graph/graph-analytics-workspace";
import { AnomalyWorkspace } from "@/features/anomaly/anomaly-workspace";
import { AssistantWorkspace } from "@/features/assistant/assistant-workspace";
import { ReportWorkspace } from "@/features/reports/report-workspace";
import { FindingsWorkspace } from "@/features/findings/findings-workspace";
import { archiveCaseApi, getCaseApi, updateCaseApi } from "@/services/case-api";
import { Case, CaseStatus } from "@/types/case";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { Badge } from "@/components/ui/badge";
import { CaseIcon, EvidenceIcon, EntityIcon, ShieldIcon } from "@/components/ui/icons";

interface CaseDetailProps {
  id: string;
}

export function CaseDetail({ id }: CaseDetailProps) {
  const { accessToken, user } = useAuth();
  const [caseData, setCaseData] = useState<Case | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<string>("overview");
  const [updating, setUpdating] = useState(false);

  const canEdit = user?.roles.some((r) => r === "ADMIN" || r === "ANALYST");

  const fetchCase = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await getCaseApi(accessToken, id);
      setCaseData(data);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load case details.");
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, id]);

  useEffect(() => {
    fetchCase();
  }, [fetchCase]);

  const handleStatusChange = async (newStatus: CaseStatus) => {
    if (!accessToken || !caseData) return;
    setUpdating(true);
    setError(null);
    try {
      const updated = await updateCaseApi(accessToken, caseData.case_id, { status: newStatus });
      setCaseData(updated);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to update status.");
      }
    } finally {
      setUpdating(false);
    }
  };

  const handleArchive = async () => {
    if (!accessToken || !caseData) return;
    if (!window.confirm(`Are you sure you want to archive case ${caseData.case_id}?`)) return;
    setUpdating(true);
    setError(null);
    try {
      const archived = await archiveCaseApi(accessToken, caseData.case_id);
      setCaseData(archived);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to archive case.");
      }
    } finally {
      setUpdating(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-4 p-6">
        <Skeleton className="h-28 w-full" />
        <Skeleton className="h-96 w-full" />
      </div>
    );
  }

  if (error || !caseData) {
    return (
      <div className="mx-auto max-w-xl rounded-lg border border-rose-500/30 bg-rose-500/10 p-6 text-center my-12">
        <ShieldIcon size={32} className="mx-auto text-rose-400 mb-2" />
        <h2 className="text-lg font-bold text-rose-400">Case Load Failure</h2>
        <p className="mt-2 text-xs text-slate-300 font-mono">{error || `Case '${id}' could not be located.`}</p>
        <div className="mt-6">
          <Link href="/cases">
            <Button variant="outline" size="sm">
              Return to Cases List
            </Button>
          </Link>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-7xl">
      {/* Case Workspace Header Banner */}
      <CaseHeader
        caseData={{
          id: caseData.id,
          case_id: caseData.case_id,
          name: caseData.name,
          status: caseData.status,
          priority: caseData.priority,
          description: caseData.description || undefined,
          created_at: caseData.created_at,
        }}
        activeTab={activeTab}
        onTabChange={(tab) => setActiveTab(tab)}
      />

      {/* Case Action Controls Toolbar */}
      {canEdit && (
        <div className="mb-4 flex items-center justify-between rounded border border-white/10 bg-[#0d1117] px-4 py-2 text-xs text-slate-400">
          <div className="flex items-center gap-3">
            <span className="font-mono text-[10px] text-slate-500 uppercase">Case Status Controls:</span>
            <select
              id="status-select"
              disabled={updating}
              value={caseData.status}
              onChange={(e) => handleStatusChange(e.target.value as CaseStatus)}
              className="rounded border border-white/10 bg-[#131922] px-2.5 py-1 text-xs font-semibold text-white outline-none focus:border-[#3dd3b2]"
            >
              <option value="NEW">Set Status: NEW</option>
              <option value="ACTIVE">Set Status: ACTIVE</option>
              <option value="UNDER_REVIEW">Set Status: UNDER REVIEW</option>
              <option value="COMPLETED">Set Status: COMPLETED</option>
              <option value="ARCHIVED">Set Status: ARCHIVED</option>
            </select>
          </div>

          {caseData.status !== "ARCHIVED" && (
            <Button
              variant="danger"
              size="sm"
              isLoading={updating}
              onClick={handleArchive}
            >
              Archive Case
            </Button>
          )}
        </div>
      )}

      {/* Active Tab View Rendering */}
      {activeTab === "overview" && (
        <div className="space-y-6">
          {/* Signal Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="rounded-lg border border-white/10 bg-[#0d1117] p-4">
              <span className="text-[10px] font-mono text-slate-500 uppercase">Investigation Type</span>
              <p className="mt-1 text-base font-bold text-white font-mono">{caseData.investigation_type}</p>
              <p className="mt-1 text-[11px] text-slate-400">Primary category</p>
            </div>

            <div className="rounded-lg border border-white/10 bg-[#0d1117] p-4">
              <span className="text-[10px] font-mono text-slate-500 uppercase">Case Priority</span>
              <p className="mt-1 text-base font-bold text-[#3dd3b2] font-mono">{caseData.priority}</p>
              <p className="mt-1 text-[11px] text-slate-400">Analyst triage level</p>
            </div>

            <div className="rounded-lg border border-white/10 bg-[#0d1117] p-4">
              <span className="text-[10px] font-mono text-slate-500 uppercase">Members Assigned</span>
              <p className="mt-1 text-base font-bold text-sky-400 font-mono">{caseData.members?.length ?? 1} members</p>
              <p className="mt-1 text-[11px] text-slate-400">Active investigators</p>
            </div>

            <div className="rounded-lg border border-white/10 bg-[#0d1117] p-4">
              <span className="text-[10px] font-mono text-slate-500 uppercase">Lead Investigator</span>
              <p className="mt-1 text-base font-semibold text-white truncate">{caseData.creator_username}</p>
              <p className="mt-1 text-[11px] font-mono text-slate-400">{new Date(caseData.created_at).toLocaleDateString()}</p>
            </div>
          </div>

          {/* Quick Access Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
              <div className="flex items-center justify-between border-b border-white/10 pb-3 mb-4">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <EvidenceIcon size={16} className="text-[#3dd3b2]" />
                  <span>Evidence Pipeline Status</span>
                </h3>
                <Button variant="ghost" size="sm" onClick={() => setActiveTab("evidence")}>
                  Open Evidence
                </Button>
              </div>
              <p className="text-xs text-slate-400 leading-relaxed mb-4">
                Upload synthetic or public investigation files (CDRs, IP logs, financial transfers, device logins) into the validated case evidence pipeline.
              </p>
              <div className="flex gap-2">
                <Badge variant="success">PIPELINE READY</Badge>
                <Badge variant="info">PARSER ACTIVE</Badge>
              </div>
            </div>

            <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
              <div className="flex items-center justify-between border-b border-white/10 pb-3 mb-4">
                <h3 className="text-sm font-semibold text-white flex items-center gap-2">
                  <EntityIcon size={16} className="text-[#3dd3b2]" />
                  <span>Entity Resolution Engine</span>
                </h3>
                <Button variant="ghost" size="sm" onClick={() => setActiveTab("entities")}>
                  Open Entities
                </Button>
              </div>
              <p className="text-xs text-slate-400 leading-relaxed mb-4">
                Execute exact and fuzzy deterministic matching algorithms across names, phones, emails, and identifiers to resolve canonical profiles.
              </p>
              <div className="flex gap-2">
                <Badge variant="accent">RESOLVER ACTIVE</Badge>
                <Badge variant="neutral">RULE-BASED</Badge>
              </div>
            </div>
          </div>
        </div>
      )}

      {activeTab === "evidence" && (
        <EvidenceWorkspace caseId={caseData.id} caseCode={caseData.case_id} />
      )}

      {activeTab === "entities" && (
        <EntityWorkspace caseId={caseData.id} caseCode={caseData.case_id} />
      )}

      {activeTab === "graph" && (
        <GraphWorkspace caseId={caseData.id} caseCode={caseData.case_id} />
      )}

      {activeTab === "analytics" && (
        <GraphAnalyticsWorkspace caseId={caseData.id} caseCode={caseData.case_id} />
      )}

      {activeTab === "anomaly" && (
        <AnomalyWorkspace caseId={caseData.id} caseCode={caseData.case_id} />
      )}

      {activeTab === "assistant" && (
        <AssistantWorkspace caseId={caseData.id} caseCode={caseData.case_id} />
      )}

      {activeTab === "findings" && (
        <FindingsWorkspace caseId={caseData.id} caseCode={caseData.case_id} />
      )}

      {activeTab === "reports" && (
        <ReportWorkspace caseId={caseData.id} caseCode={caseData.case_id} />
      )}
    </div>
  );
}
