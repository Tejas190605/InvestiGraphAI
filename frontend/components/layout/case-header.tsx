"use client";

import React from "react";
import { Badge } from "../ui/badge";
import {
  CaseIcon,
  EvidenceIcon,
  EntityIcon,
  GraphIcon,
  AnalyticsIcon,
  AnomalyIcon,
  FindingsIcon,
  AssistantIcon,
  ReportIcon,
  CheckIcon,
} from "../ui/icons";

export interface CaseHeaderProps {
  caseData: {
    id: string;
    case_id: string;
    name: string;
    status: string;
    priority?: string;
    description?: string;
    created_at?: string;
  };
  activeTab: string;
  onTabChange: (tab: string) => void;
}

export const CaseHeader: React.FC<CaseHeaderProps> = ({
  caseData,
  activeTab,
  onTabChange,
}) => {
  const tabs = [
    { id: "overview", label: "Overview", icon: CaseIcon },
    { id: "evidence", label: "Evidence", icon: EvidenceIcon },
    { id: "entities", label: "Entities", icon: EntityIcon },
    { id: "graph", label: "Graph Canvas", icon: GraphIcon },
    { id: "analytics", label: "Graph Analytics", icon: AnalyticsIcon },
    { id: "anomaly", label: "Anomaly Detection", icon: AnomalyIcon },
    { id: "assistant", label: "AI Copilot", icon: AssistantIcon },
    { id: "findings", label: "Case Findings", icon: FindingsIcon },
    { id: "reports", label: "Reports", icon: ReportIcon },
  ];

  const pipelineSteps = [
    { label: "EVIDENCE", status: "COMPLETE", tab: "evidence" },
    { label: "ENTITY RESOLUTION", status: "COMPLETE", tab: "entities" },
    { label: "GRAPH ENGINE", status: "COMPLETE", tab: "graph" },
    { label: "ANALYTICS", status: "COMPLETE", tab: "analytics" },
    { label: "ANOMALY SIGNAL", status: "ALERT", tab: "anomaly" },
    { label: "HUMAN FINDINGS", status: "PENDING", tab: "findings" },
    { label: "PDF REPORT", status: "READY", tab: "reports" },
  ];

  return (
    <div className="mb-6 rounded-lg border border-white/10 bg-[#0d1117] p-4 shadow-lg space-y-4">
      {/* Case Command Center Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-white/10 pb-4">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              Case Command Center
            </span>
            <span className="text-slate-600">•</span>
            <span className="font-mono text-xs text-sky-400 font-semibold">{caseData.case_id}</span>
          </div>
          <h1 className="mt-1 text-xl font-bold text-white tracking-tight">{caseData.name}</h1>
          {caseData.description && (
            <p className="mt-1 text-xs text-slate-400 max-w-2xl leading-relaxed">{caseData.description}</p>
          )}
        </div>

        <div className="flex items-center gap-2 self-start md:self-auto">
          <Badge variant={caseData.status === "ACTIVE" ? "success" : "neutral"}>
            STATUS: {caseData.status}
          </Badge>
          <Badge variant="indigo">
            PRIORITY: {caseData.priority || "NORMAL"}
          </Badge>
        </div>
      </div>

      {/* Investigation Pipeline Progress Strip */}
      <div className="rounded border border-white/10 bg-[#07090e] p-2 flex flex-wrap items-center justify-between gap-2 text-[10px] font-mono">
        <span className="text-slate-500 uppercase tracking-wider font-semibold px-2">Pipeline Readiness:</span>
        <div className="flex flex-wrap items-center gap-2 flex-1 justify-end">
          {pipelineSteps.map((step, idx) => (
            <button
              key={idx}
              onClick={() => onTabChange(step.tab)}
              className="flex items-center gap-1.5 rounded px-2 py-0.5 border border-white/10 bg-[#131922] text-slate-300 hover:border-[#3dd3b2]/50 hover:text-white transition-colors"
            >
              {step.status === "COMPLETE" && <CheckIcon size={11} className="text-[#3dd3b2]" />}
              {step.status === "ALERT" && <span className="h-1.5 w-1.5 rounded-full bg-rose-400 animate-pulse" />}
              {step.status === "PENDING" && <span className="h-1.5 w-1.5 rounded-full bg-amber-400" />}
              {step.status === "READY" && <span className="h-1.5 w-1.5 rounded-full bg-sky-400" />}
              <span className="font-semibold text-[9px]">{step.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Workspace Navigation Tabs */}
      <nav aria-label="Case workspace tabs" className="flex overflow-x-auto gap-1.5 scrollbar-none pt-1">
        {tabs.map((tab) => {
          const Icon = tab.icon;
          const isActive = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={`flex items-center gap-1.5 whitespace-nowrap rounded px-3 py-1.5 text-xs font-medium transition-all ${
                isActive
                  ? "bg-[#3dd3b2]/10 text-[#3dd3b2] border border-[#3dd3b2]/40 shadow-xs font-semibold"
                  : "text-slate-400 hover:bg-white/5 hover:text-slate-200 border border-transparent"
              }`}
            >
              <Icon size={14} />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
};
