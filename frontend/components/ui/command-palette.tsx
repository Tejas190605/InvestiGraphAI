"use client";

import React, { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  SearchIcon,
  CaseIcon,
  EvidenceIcon,
  EntityIcon,
  GraphIcon,
  AnalyticsIcon,
  AnomalyIcon,
  AssistantIcon,
  ReportIcon,
  StatusIcon,
  CloseIcon,
  FindingsIcon,
} from "./icons";

export interface CommandPaletteProps {
  caseId?: string;
  isOpen: boolean;
  onClose: () => void;
}

interface CommandGroup {
  category: string;
  items: {
    label: string;
    description: string;
    icon: React.FC<{ size?: number; className?: string }>;
    path: string;
    shortcut?: string;
  }[];
}

export const CommandPalette: React.FC<CommandPaletteProps> = ({
  caseId,
  isOpen,
  onClose,
}) => {
  const router = useRouter();
  const [query, setQuery] = useState("");

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const navigateTo = (path: string) => {
    router.push(path);
    onClose();
  };

  const commandGroups: CommandGroup[] = [
    {
      category: "Global Workspaces",
      items: [
        { label: "Cases Dashboard", description: "View all active investigation cases", icon: CaseIcon, path: "/cases", shortcut: "G C" },
        { label: "System Status & Health", description: "Monitor backend services and database readiness", icon: StatusIcon, path: "/status", shortcut: "G S" },
      ],
    },
  ];

  if (caseId) {
    commandGroups.unshift({
      category: "Case Investigation Workspaces",
      items: [
        { label: "Case Overview", description: "High-level metrics and investigator triage", icon: CaseIcon, path: `/cases/${caseId}`, shortcut: "G O" },
        { label: "Evidence Laboratory", description: "Ingest and inspect raw CSV/JSON records", icon: EvidenceIcon, path: `/cases/${caseId}?tab=evidence`, shortcut: "G E" },
        { label: "Resolved Entities", description: "Canonical identity profiles and candidate pairs", icon: EntityIcon, path: `/cases/${caseId}?tab=entities`, shortcut: "G N" },
        { label: "Graph Topology Canvas", description: "Interactive Neo4j graph canvas & shortest path", icon: GraphIcon, path: `/cases/${caseId}?tab=graph`, shortcut: "G G" },
        { label: "Graph Intelligence", description: "PageRank centrality, Louvain communities & bursts", icon: AnalyticsIcon, path: `/cases/${caseId}?tab=analytics`, shortcut: "G A" },
        { label: "ML Anomaly Detection", description: "Isolation Forest scores & risk indicators", icon: AnomalyIcon, path: `/cases/${caseId}?tab=anomaly`, shortcut: "G M" },
        { label: "Grounded AI Copilot", description: "GraphRAG assistant with evidence citations", icon: AssistantIcon, path: `/cases/${caseId}?tab=assistant`, shortcut: "G I" },
        { label: "Case Findings", description: "Human analyst verified investigation leads", icon: FindingsIcon, path: `/cases/${caseId}?tab=findings`, shortcut: "G F" },
        { label: "Investigation Reports", description: "Versioned PDF reports with SHA-256 integrity", icon: ReportIcon, path: `/cases/${caseId}?tab=reports`, shortcut: "G R" },
      ],
    });
  }

  const filteredGroups = commandGroups
    .map((group) => ({
      ...group,
      items: group.items.filter(
        (item) =>
          item.label.toLowerCase().includes(query.toLowerCase()) ||
          item.description.toLowerCase().includes(query.toLowerCase())
      ),
    }))
    .filter((group) => group.items.length > 0);

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center pt-16 md:pt-24 bg-black/75 backdrop-blur-xs p-4">
      <div className="fixed inset-0" onClick={onClose} aria-hidden="true" />
      <div className="relative z-10 w-full max-w-xl rounded-lg border border-white/15 bg-[#0d1117] shadow-2xl overflow-hidden">
        {/* Search Header Bar */}
        <div className="flex items-center border-b border-white/10 px-4 py-3.5 bg-[#07090e]">
          <SearchIcon size={18} className="text-[#3dd3b2] mr-3 shrink-0" />
          <input
            type="text"
            className="w-full bg-transparent text-xs text-white placeholder-slate-500 focus:outline-none font-mono"
            placeholder="Type a command, query, or jump to workspace..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            autoFocus
          />
          <button onClick={onClose} className="text-slate-400 hover:text-white transition-colors">
            <CloseIcon size={16} />
          </button>
        </div>

        {/* Command List View */}
        <div className="max-h-80 overflow-y-auto p-2 divide-y divide-white/5">
          {filteredGroups.length === 0 ? (
            <div className="py-8 text-center text-xs text-slate-500 font-mono">No matching commands or workspaces found</div>
          ) : (
            filteredGroups.map((group, groupIdx) => (
              <div key={groupIdx} className="py-2 first:pt-0 last:pb-0">
                <span className="block px-3 py-1 text-[10px] font-mono font-semibold uppercase tracking-wider text-slate-500">
                  {group.category}
                </span>
                <div className="space-y-0.5 mt-1">
                  {group.items.map((item, idx) => {
                    const Icon = item.icon;
                    return (
                      <button
                        key={idx}
                        onClick={() => navigateTo(item.path)}
                        className="w-full flex items-center justify-between px-3 py-2 text-xs text-slate-300 hover:bg-white/10 hover:text-white rounded transition-colors group"
                      >
                        <div className="flex items-center gap-3">
                          <div className="flex h-6 w-6 items-center justify-center rounded bg-white/5 text-slate-400 group-hover:text-[#3dd3b2] group-hover:bg-[#3dd3b2]/10 transition-colors">
                            <Icon size={14} />
                          </div>
                          <div className="text-left">
                            <p className="font-medium text-white group-hover:text-[#3dd3b2] transition-colors">{item.label}</p>
                            <p className="text-[10px] text-slate-500 truncate max-w-[280px]">{item.description}</p>
                          </div>
                        </div>

                        {item.shortcut && (
                          <kbd className="rounded border border-white/10 bg-black/40 px-1.5 py-0.5 text-[9px] font-mono text-slate-400">
                            {item.shortcut}
                          </kbd>
                        )}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))
          )}
        </div>

        {/* Command Palette Footer */}
        <div className="border-t border-white/10 bg-[#07090e] px-4 py-2 flex items-center justify-between text-[10px] font-mono text-slate-500">
          <div className="flex items-center gap-3">
            <span><kbd className="text-slate-400">↑↓</kbd> navigate</span>
            <span><kbd className="text-slate-400">↵</kbd> select</span>
            <span><kbd className="text-slate-400">esc</kbd> close</span>
          </div>
          <span>InvestiGraph AI Workbench</span>
        </div>
      </div>
    </div>
  );
};
