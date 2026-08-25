"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useAuth } from "@/context/auth-context";
import {
  archiveEvidenceApi,
  listCaseEvidenceApi,
  listEvidenceRecordsApi,
  uploadEvidenceApi,
} from "@/services/evidence-api";
import { EvidenceItem, EvidenceRecordItem } from "@/types/evidence";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { InspectorDrawer } from "@/components/ui/inspector-drawer";
import { TableSkeleton } from "@/components/ui/skeleton";
import { EvidenceIcon, CopyIcon, CheckIcon, PlusIcon, FileTextIcon } from "@/components/ui/icons";

interface EvidenceWorkspaceProps {
  caseId: string;
  caseCode?: string;
  canEdit?: boolean;
}

export function EvidenceWorkspace({ caseId, canEdit = true }: EvidenceWorkspaceProps) {
  const { accessToken } = useAuth();
  const [evidenceList, setEvidenceList] = useState<EvidenceItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);

  // Upload Form State
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [sourceTypeHint, setSourceTypeHint] = useState<string>("");
  const [evidenceTypeHint, setEvidenceTypeHint] = useState<string>("");

  // Drawer Inspector State
  const [selectedEvidence, setSelectedEvidence] = useState<EvidenceItem | null>(null);
  const [records, setRecords] = useState<EvidenceRecordItem[]>([]);
  const [recordsLoading, setRecordsLoading] = useState(false);

  const fetchEvidence = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const res = await listCaseEvidenceApi(accessToken, caseId);
      setEvidenceList(res.items);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load case evidence.");
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, caseId]);

  useEffect(() => {
    fetchEvidence();
  }, [fetchEvidence]);

  const handleCopy = (text: string, id: string) => {
    navigator.clipboard.writeText(text);
    setCopiedId(id);
    setTimeout(() => setCopiedId(null), 2000);
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!accessToken || !selectedFile) return;

    setUploading(true);
    setError(null);
    setSuccessMsg(null);

    try {
      const uploaded = await uploadEvidenceApi(
        accessToken,
        caseId,
        selectedFile,
        evidenceTypeHint || undefined,
        sourceTypeHint || undefined
      );

      setSuccessMsg(
        `Evidence file '${uploaded.filename}' (${uploaded.evidence_id}) processed successfully! ${uploaded.record_count} valid records imported.`
      );
      setSelectedFile(null);
      setSourceTypeHint("");
      setEvidenceTypeHint("");
      fetchEvidence();
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Upload failed.");
      }
    } finally {
      setUploading(false);
    }
  };

  const openInspector = async (ev: EvidenceItem) => {
    setSelectedEvidence(ev);
    setRecords([]);
    if (!accessToken) return;

    setRecordsLoading(true);
    try {
      const res = await listEvidenceRecordsApi(accessToken, ev.id, 1, 50);
      setRecords(res.items);
    } catch (err: unknown) {
      console.error("Failed to load records:", err);
    } finally {
      setRecordsLoading(false);
    }
  };

  const handleArchive = async (evId: string) => {
    if (!accessToken) return;
    if (!window.confirm("Are you sure you want to archive this evidence file?")) return;

    try {
      await archiveEvidenceApi(accessToken, evId);
      if (selectedEvidence?.id === evId) {
        setSelectedEvidence(null);
      }
      fetchEvidence();
    } catch (err: unknown) {
      alert("Failed to archive evidence.");
    }
  };

  return (
    <div className="space-y-6">
      {/* Workspace Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              Case Evidence Pipeline
            </span>
          </div>
          <h2 className="text-lg font-bold text-white tracking-tight">Evidence Ingestion & Data Grid</h2>
          <p className="text-xs text-slate-400">
            Validated evidence files, raw record provenance, SHA-256 integrity checksums.
          </p>
        </div>
      </div>

      {/* Upload Dropzone Section */}
      {canEdit && (
        <form onSubmit={handleUpload} className="rounded-lg border border-white/10 bg-[#0d1117] p-4 space-y-4">
          <div className="flex items-center justify-between border-b border-white/10 pb-3">
            <h3 className="text-xs font-mono font-semibold text-white uppercase tracking-wider flex items-center gap-2">
              <PlusIcon size={14} className="text-[#3dd3b2]" />
              <span>Ingest New Evidence File</span>
            </h3>
            <span className="text-[10px] font-mono text-slate-500">Formats: CSV, JSON, TXT</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div>
              <label className="block text-[10px] font-mono text-slate-400 mb-1">EVIDENCE FILE</label>
              <input
                type="file"
                onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                className="w-full text-xs text-slate-300 file:mr-3 file:py-1 file:px-2.5 file:rounded file:border-0 file:text-xs file:font-mono file:bg-white/10 file:text-white hover:file:bg-white/20 cursor-pointer"
              />
            </div>

            <div>
              <label className="block text-[10px] font-mono text-slate-400 mb-1">EVIDENCE TYPE HINT</label>
              <input
                type="text"
                placeholder="e.g. CALL_DETAIL_RECORD, FINANCIAL_TRANSFER"
                value={evidenceTypeHint}
                onChange={(e) => setEvidenceTypeHint(e.target.value)}
                className="w-full rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-xs text-white placeholder-slate-500 font-mono outline-none focus:border-[#3dd3b2]"
              />
            </div>

            <div>
              <label className="block text-[10px] font-mono text-slate-400 mb-1">SOURCE TYPE HINT</label>
              <input
                type="text"
                placeholder="e.g. TELECOM_OPERATOR, BANK_STATEMENT"
                value={sourceTypeHint}
                onChange={(e) => setSourceTypeHint(e.target.value)}
                className="w-full rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-xs text-white placeholder-slate-500 font-mono outline-none focus:border-[#3dd3b2]"
              />
            </div>
          </div>

          <div className="flex justify-end pt-1">
            <Button
              type="submit"
              variant="primary"
              size="sm"
              isLoading={uploading}
              disabled={!selectedFile}
              leftIcon={<EvidenceIcon size={14} />}
            >
              Upload & Process Evidence
            </Button>
          </div>
        </form>
      )}

      {/* Notifications */}
      {successMsg && (
        <div className="rounded border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-400 font-mono">
          {successMsg}
        </div>
      )}
      {error && (
        <div className="rounded border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400 font-mono">
          {error}
        </div>
      )}

      {/* Evidence Table */}
      {loading ? (
        <div className="rounded-lg border border-white/10 bg-[#0d1117] p-5">
          <TableSkeleton rows={5} columns={6} />
        </div>
      ) : evidenceList.length > 0 ? (
        <div className="overflow-hidden rounded-lg border border-white/10 bg-[#0d1117]">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="border-b border-white/10 bg-[#07090e] font-mono text-[10px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3">Evidence ID</th>
                  <th className="px-4 py-3">Filename</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Records</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">SHA-256 Checksum</th>
                  <th className="px-4 py-3 text-right">Inspector</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {evidenceList.map((ev) => (
                  <tr key={ev.id} className="transition-colors hover:bg-white/5">
                    <td className="whitespace-nowrap px-4 py-3 font-mono font-semibold text-sky-400">
                      {ev.evidence_id}
                    </td>
                    <td className="px-4 py-3 font-medium text-white flex items-center gap-2">
                      <FileTextIcon size={14} className="text-slate-400" />
                      <span>{ev.filename}</span>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">{ev.evidence_type}</td>
                    <td className="px-4 py-3 font-mono text-[#3dd3b2] font-semibold">
                      {ev.record_count} valid
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={ev.processing_status === "PROCESSED" ? "success" : "neutral"}>
                        {ev.processing_status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 font-mono text-[10px] text-slate-500">
                      <div className="flex items-center gap-1.5">
                        <span className="truncate max-w-[120px]">{ev.file_hash}</span>
                        <button
                          onClick={() => handleCopy(ev.file_hash, ev.id)}
                          className="text-slate-500 hover:text-white transition-colors"
                          title="Copy File Hash"
                        >
                          {copiedId === ev.id ? <CheckIcon size={12} className="text-emerald-400" /> : <CopyIcon size={12} />}
                        </button>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Button variant="ghost" size="sm" onClick={() => openInspector(ev)}>
                        Inspect Records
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
          <EvidenceIcon size={32} className="mx-auto text-slate-500 mb-2" />
          <p className="text-sm font-medium text-slate-300">No Evidence Files Uploaded</p>
          <p className="mt-1 text-xs text-slate-500">Upload your first evidence file above to populate the case data grid.</p>
        </div>
      )}

      {/* Record Inspector Drawer */}
      <InspectorDrawer
        isOpen={!!selectedEvidence}
        onClose={() => setSelectedEvidence(null)}
        title={`Evidence: ${selectedEvidence?.filename}`}
        subtitle={`ID: ${selectedEvidence?.evidence_id} | Type: ${selectedEvidence?.evidence_type}`}
      >
        {selectedEvidence && (
          <div className="space-y-4">
            {/* Metadata Summary */}
            <div className="rounded border border-white/10 bg-[#131922] p-3 space-y-2 font-mono text-[11px]">
              <div className="flex justify-between">
                <span className="text-slate-500">File Hash Checksum:</span>
                <span className="text-sky-400 truncate max-w-[200px]">{selectedEvidence.file_hash}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Record Count:</span>
                <span className="text-[#3dd3b2]">{selectedEvidence.record_count}</span>
              </div>
            </div>

            {/* Imported Records Stream */}
            <div>
              <h4 className="text-xs font-mono font-semibold text-white uppercase tracking-wider mb-2">
                Parsed Evidence Records
              </h4>

              {recordsLoading ? (
                <div className="py-8 text-center text-xs text-slate-400 font-mono">Loading record stream...</div>
              ) : records.length > 0 ? (
                <div className="space-y-2 max-h-80 overflow-y-auto pr-1">
                  {records.map((r, i) => (
                    <div key={r.id || i} className="rounded border border-white/10 bg-[#131922] p-2.5 text-[11px]">
                      <div className="flex justify-between font-mono text-[#3dd3b2] mb-1">
                        <span>Record Row #{r.source_row}</span>
                        <span className="text-slate-500">{r.source_type}</span>
                      </div>
                      <div className="text-[11px] font-mono text-slate-300">
                        <span>{r.entity}</span>
                        <span className="text-slate-500"> --[{r.relationship}]--&gt; </span>
                        <span>{r.target}</span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-slate-500 font-mono">No record entries available for this file.</p>
              )}
            </div>

            {/* Action Bar */}
            {canEdit && (
              <div className="pt-4 border-t border-white/10 flex justify-end">
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => selectedEvidence && handleArchive(selectedEvidence.id)}
                >
                  Archive Evidence File
                </Button>
              </div>
            )}
          </div>
        )}
      </InspectorDrawer>
    </div>
  );
}
