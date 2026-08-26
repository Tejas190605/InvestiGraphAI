"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/context/auth-context";
import {
  createReportApi,
  downloadReportPdfApi,
  getReportApi,
  listReportsApi,
} from "@/services/reports-api";
import { InvestigationReport, ReportSummary } from "@/types/reports";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { InspectorDrawer } from "@/components/ui/inspector-drawer";
import { TableSkeleton } from "@/components/ui/skeleton";
import { ReportIcon, PlusIcon, CloseIcon } from "@/components/ui/icons";

interface ReportWorkspaceProps {
  caseId: string;
  caseCode?: string;
}

export function ReportWorkspace({ caseId }: ReportWorkspaceProps) {
  const { accessToken, user } = useAuth();
  const [reports, setReports] = useState<ReportSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showGenerateModal, setShowGenerateModal] = useState(false);
  const [reportTitle, setReportTitle] = useState("Investigation Intelligence Report");
  const [includeAiSummary, setIncludeAiSummary] = useState(true);
  const [entityLimit, setEntityLimit] = useState(50);
  const [previewReport, setPreviewReport] = useState<InvestigationReport | null>(null);

  const canGenerate = user?.roles.some((r) => r === "ADMIN" || r === "ANALYST");

  const fetchReports = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const data = await listReportsApi(accessToken, caseId);
      setReports(data.reports);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load investigation reports.");
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, caseId]);

  useEffect(() => {
    fetchReports();
  }, [fetchReports]);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!accessToken) return;
    setGenerating(true);
    setError(null);
    try {
      await createReportApi(accessToken, caseId, {
        title: reportTitle,
        include_ai_summary: includeAiSummary,
        entity_limit: entityLimit,
      });
      setShowGenerateModal(false);
      await fetchReports();
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to generate report.");
      }
    } finally {
      setGenerating(false);
    }
  };

  const handleDownload = async (reportId: string, reportCode: string, version: number) => {
    if (!accessToken) return;
    try {
      const filename = `${reportCode}_v${version}.pdf`;
      await downloadReportPdfApi(accessToken, reportId, filename);
    } catch (err: unknown) {
      alert(err instanceof Error ? err.message : "Download failed");
    }
  };

  const handlePreview = async (reportId: string) => {
    if (!accessToken) return;
    try {
      const fullReport = await getReportApi(accessToken, reportId);
      setPreviewReport(fullReport);
    } catch (err: unknown) {
      alert("Failed to preview report.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Workspace Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              Case Document Generator
            </span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-tight">Investigation Reports</h2>
          <p className="text-xs text-slate-400">
            Reproducible PDF artifacts, SHA-256 integrity checksums, and versioned report history.
          </p>
        </div>

        {canGenerate && (
          <Button
            variant="primary"
            size="sm"
            onClick={() => setShowGenerateModal(true)}
            leftIcon={<PlusIcon size={14} />}
          >
            Generate Case Report
          </Button>
        )}
      </div>

      {/* Notifications */}
      {error && (
        <div className="rounded border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400 font-mono">
          {error}
        </div>
      )}

      {/* Report Version Table */}
      {loading ? (
        <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
          <TableSkeleton rows={4} columns={5} />
        </div>
      ) : reports.length > 0 ? (
        <div className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1117]">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="border-b border-white/10 bg-[#07090e] font-mono text-[10px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3">Report ID</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Version</th>
                  <th className="px-4 py-3">Generated</th>
                  <th className="px-4 py-3">SHA-256 Checksum</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {reports.map((rpt) => (
                  <tr key={rpt.id} className="hover:bg-white/5 transition-colors">
                    <td className="whitespace-nowrap px-4 py-3 font-mono font-semibold text-sky-400">
                      {rpt.report_id}
                    </td>
                    <td className="px-4 py-3 font-medium text-white">{rpt.title}</td>
                    <td className="px-4 py-3 font-mono text-slate-400">v{rpt.version}</td>
                    <td className="px-4 py-3 font-mono text-[11px] text-slate-400">
                      {new Date(rpt.generated_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3 font-mono text-[10px] text-slate-500 truncate max-w-[120px]">
                      {rpt.report_hash || "N/A"}
                    </td>
                    <td className="px-4 py-3 text-right flex items-center justify-end gap-2">
                      <Button variant="ghost" size="sm" onClick={() => handlePreview(rpt.id)}>
                        Preview
                      </Button>
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => handleDownload(rpt.id, rpt.report_id, rpt.version)}
                      >
                        Download PDF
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
          <ReportIcon size={32} className="mx-auto text-slate-500 mb-2" />
          <p className="text-sm font-medium text-slate-300">No Reports Generated Yet</p>
          <p className="mt-1 text-xs text-slate-500">Generate an investigation report PDF to document case leads.</p>
        </div>
      )}

      {/* Configuration Modal */}
      {showGenerateModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-xs p-4">
          <div className="w-full max-w-md rounded-lg border border-white/15 bg-[#0d1117] p-6 shadow-2xl space-y-4">
            <div className="border-b border-white/10 pb-3 flex justify-between items-center">
              <h3 className="text-sm font-semibold text-white">Generate Investigation Report</h3>
              <button onClick={() => setShowGenerateModal(false)} className="text-slate-400 hover:text-white">
                <CloseIcon size={16} />
              </button>
            </div>

            <form onSubmit={handleGenerate} className="space-y-4">
              <div>
                <label className="block text-[10px] font-mono text-slate-400 mb-1">REPORT TITLE</label>
                <input
                  type="text"
                  value={reportTitle}
                  onChange={(e) => setReportTitle(e.target.value)}
                  className="w-full rounded border border-white/10 bg-[#131922] px-3 py-1.5 text-xs text-white font-mono outline-none focus:border-[#3dd3b2]"
                />
              </div>

              <div className="flex items-center gap-2">
                <input
                  type="checkbox"
                  id="include-ai"
                  checked={includeAiSummary}
                  onChange={(e) => setIncludeAiSummary(e.target.checked)}
                  className="rounded border-white/10 bg-[#131922] text-[#3dd3b2]"
                />
                <label htmlFor="include-ai" className="text-xs text-slate-300 font-mono">
                  Include AI Assistant Grounded Summary
                </label>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button variant="ghost" size="sm" type="button" onClick={() => setShowGenerateModal(false)}>
                  Cancel
                </Button>
                <Button variant="primary" size="sm" type="submit" isLoading={generating}>
                  Generate Report PDF
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Preview Inspector Drawer */}
      <InspectorDrawer
        isOpen={!!previewReport}
        onClose={() => setPreviewReport(null)}
        title={`Report Preview: ${previewReport?.title}`}
        subtitle={`ID: ${previewReport?.report_id} | Version: v${previewReport?.version}`}
      >
        {previewReport && (
          <div className="space-y-4 font-mono text-xs">
            <div className="rounded border border-white/10 bg-[#131922] p-3 space-y-2 text-[11px]">
              <div className="flex justify-between">
                <span className="text-slate-500">Generated Date:</span>
                <span className="text-white">{new Date(previewReport.generated_at).toLocaleString()}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">SHA-256 Checksum:</span>
                <span className="text-sky-300 truncate max-w-[180px]">{previewReport.report_hash || "N/A"}</span>
              </div>
            </div>
          </div>
        )}
      </InspectorDrawer>
    </div>
  );
}
