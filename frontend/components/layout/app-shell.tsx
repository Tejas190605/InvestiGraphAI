"use client";

import React, { useState, useEffect } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/context/auth-context";
import { CommandPalette } from "../ui/command-palette";
import {
  CaseIcon,
  GraphIcon,
  StatusIcon,
  CommandIcon,
  UserIcon,
} from "../ui/icons";

export function AppShell({ children }: Readonly<{ children: React.ReactNode }>) {
  const router = useRouter();
  const pathname = usePathname();
  const { user, isAuthenticated, isLoading, logout } = useAuth();
  const [isCommandOpen, setIsCommandOpen] = useState(false);

  // Extract caseId from pathname if viewing a case detail page e.g. /cases/123
  const caseIdMatch = pathname.match(/^\/cases\/([^\/]+)/);
  const activeCaseId = caseIdMatch ? caseIdMatch[1] : undefined;

  // Global Keyboard listener for Cmd+K / Ctrl+K
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        setIsCommandOpen((prev) => !prev);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  useEffect(() => {
    if (!isLoading && !isAuthenticated) {
      router.push("/login");
    }
  }, [isLoading, isAuthenticated, router]);

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#07090e] text-slate-400">
        <div className="flex flex-col items-center gap-3">
          <div className="h-8 w-8 animate-spin rounded-full border-2 border-[#3dd3b2] border-t-transparent" />
          <p className="text-xs font-mono tracking-wider text-slate-400">AUTHENTICATING WORKBENCH SESSION...</p>
        </div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return null;
  }

  const isCasesActive = pathname.startsWith("/cases");
  const isStatusActive = pathname.startsWith("/status");

  return (
    <div className="min-h-screen bg-[#07090e] text-slate-200 lg:grid lg:grid-cols-[230px_1fr]">
      {/* Command Palette */}
      <CommandPalette caseId={activeCaseId} isOpen={isCommandOpen} onClose={() => setIsCommandOpen(false)} />

      {/* Persistent Analyst Sidebar (Level 1 Surface) */}
      <aside className="flex flex-col justify-between border-b border-white/10 bg-[#0d1117] p-4 lg:min-h-screen lg:border-b-0 lg:border-r">
        <div>
          {/* Brand Header */}
          <div className="mb-6 border-b border-white/10 pb-4">
            <div className="flex items-center gap-2.5">
              <div className="flex h-7 w-7 items-center justify-center rounded bg-[#3dd3b2]/10 border border-[#3dd3b2]/40 text-[#3dd3b2] shrink-0">
                <GraphIcon size={15} />
              </div>
              <div>
                <h1 className="text-sm font-bold text-white tracking-tight">InvestiGraph AI</h1>
                <p className="text-[10px] font-mono text-slate-400">Evidence Workbench</p>
              </div>
            </div>

            {/* Quick Command Trigger */}
            <button
              onClick={() => setIsCommandOpen(true)}
              className="mt-4 flex w-full items-center justify-between rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-xs text-slate-400 hover:border-white/20 hover:text-slate-200 transition-all"
            >
              <span className="flex items-center gap-1.5">
                <CommandIcon size={13} className="text-[#3dd3b2]" />
                <span className="text-[11px] font-medium">Command Palette</span>
              </span>
              <kbd className="rounded bg-black/40 px-1.5 py-0.5 text-[9px] font-mono text-slate-400">⌘K</kbd>
            </button>
          </div>

          {/* Navigation Groups */}
          <nav aria-label="Workbench navigation" className="space-y-6">
            {/* WORKSPACE */}
            <div>
              <p className="mb-2 px-2 text-[10px] font-mono font-semibold uppercase tracking-wider text-slate-500">
                Workspace
              </p>
              <div className="space-y-1">
                <Link
                  href="/cases"
                  className={`flex items-center justify-between rounded-r px-2.5 py-1.5 text-xs transition-colors ${
                    isCasesActive
                      ? "border-l-2 border-[#3dd3b2] bg-[#3dd3b2]/10 text-white font-semibold"
                      : "text-slate-400 hover:bg-white/5 hover:text-slate-200"
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <CaseIcon size={14} className={isCasesActive ? "text-[#3dd3b2]" : "text-slate-400"} />
                    <span>Cases Dashboard</span>
                  </div>
                </Link>
              </div>
            </div>

            {/* SYSTEM */}
            <div>
              <p className="mb-2 px-2 text-[10px] font-mono font-semibold uppercase tracking-wider text-slate-500">
                System Diagnostics
              </p>
              <div className="space-y-1">
                <Link
                  href="/status"
                  className={`flex items-center justify-between rounded-r px-2.5 py-1.5 text-xs transition-colors ${
                    isStatusActive
                      ? "border-l-2 border-[#3dd3b2] bg-[#3dd3b2]/10 text-white font-semibold"
                      : "text-slate-400 hover:bg-white/5 hover:text-slate-200"
                  }`}
                >
                  <div className="flex items-center gap-2.5">
                    <StatusIcon size={14} className={isStatusActive ? "text-[#3dd3b2]" : "text-slate-400"} />
                    <span>Service Control Panel</span>
                  </div>
                </Link>
              </div>
            </div>
          </nav>
        </div>

        {/* Footer User Profile & Logout */}
        <div className="mt-8 border-t border-white/10 pt-4">
          {user && (
            <div className="mb-3 rounded border border-white/10 bg-[#131922] p-2.5 space-y-2">
              <div className="flex items-center gap-2">
                <div className="flex h-6 w-6 items-center justify-center rounded bg-slate-800 text-slate-300 shrink-0">
                  <UserIcon size={13} />
                </div>
                <div className="overflow-hidden">
                  <p className="truncate text-xs font-semibold text-white">{user.username}</p>
                  <p className="truncate text-[10px] font-mono text-slate-400">{user.email}</p>
                </div>
              </div>
              <div className="flex flex-wrap gap-1 pt-1">
                {user.roles.map((role) => (
                  <span
                    key={role}
                    className="inline-block rounded border border-[#3dd3b2]/30 bg-[#3dd3b2]/10 px-1.5 py-0.5 text-[9px] font-mono text-[#3dd3b2]"
                  >
                    {role}
                  </span>
                ))}
              </div>
            </div>
          )}

          <button
            onClick={() => logout()}
            className="w-full rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-left text-xs font-medium text-slate-400 transition hover:bg-rose-500/10 hover:text-rose-400 hover:border-rose-500/30"
          >
            Sign out session
          </button>
        </div>
      </aside>

      {/* Main Content View (Level 0 Canvas) */}
      <main className="p-4 md:p-6 lg:p-8 overflow-x-hidden">{children}</main>
    </div>
  );
}
