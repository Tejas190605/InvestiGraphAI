"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useAuth } from "@/context/auth-context";
import { listCasesApi } from "@/services/case-api";
import { Case, CaseListResponse, CasePriority, CaseStatus } from "@/types/case";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { TableSkeleton } from "@/components/ui/skeleton";
import { CaseIcon, PlusIcon, SearchIcon, FilterIcon, ChevronRightIcon } from "@/components/ui/icons";

const STATUS_OPTIONS: { label: string; value: string }[] = [
  { label: "All Statuses", value: "ALL" },
  { label: "New", value: "NEW" },
  { label: "Active", value: "ACTIVE" },
  { label: "Under Review", value: "UNDER_REVIEW" },
  { label: "Completed", value: "COMPLETED" },
  { label: "Archived", value: "ARCHIVED" },
];

const PRIORITY_OPTIONS: { label: string; value: string }[] = [
  { label: "All Priorities", value: "ALL" },
  { label: "Critical", value: "CRITICAL" },
  { label: "High", value: "HIGH" },
  { label: "Medium", value: "MEDIUM" },
  { label: "Low", value: "LOW" },
];

export function CaseList() {
  const { user, accessToken } = useAuth();
  const [data, setData] = useState<CaseListResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [priorityFilter, setPriorityFilter] = useState("ALL");
  const [page, setPage] = useState(1);

  const canCreate = user?.roles.some((r) => r === "ADMIN" || r === "ANALYST");

  const fetchCases = useCallback(async () => {
    if (!accessToken) return;
    setLoading(true);
    setError(null);
    try {
      const res = await listCasesApi(accessToken, {
        search: search.trim() || undefined,
        status: statusFilter,
        priority: priorityFilter,
        page,
        page_size: 10,
      });
      setData(res);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to load investigation cases.");
      }
    } finally {
      setLoading(false);
    }
  }, [accessToken, search, statusFilter, priorityFilter, page]);

  useEffect(() => {
    fetchCases();
  }, [fetchCases]);

  const getPriorityBadgeVariant = (priority: CasePriority) => {
    switch (priority) {
      case "CRITICAL":
        return "error";
      case "HIGH":
        return "warning";
      case "MEDIUM":
        return "info";
      case "LOW":
      default:
        return "neutral";
    }
  };

  const getStatusBadgeVariant = (status: CaseStatus) => {
    switch (status) {
      case "NEW":
        return "info";
      case "ACTIVE":
        return "success";
      case "UNDER_REVIEW":
        return "indigo";
      case "COMPLETED":
        return "accent";
      case "ARCHIVED":
      default:
        return "neutral";
    }
  };

  return (
    <div className="mx-auto max-w-7xl">
      {/* Header */}
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between border-b border-white/10 pb-5">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[10px] font-mono font-semibold uppercase tracking-wider text-[#3dd3b2]">
              Case Management
            </span>
          </div>
          <h1 className="mt-1 text-2xl font-bold text-white tracking-tight">Investigation Cases</h1>
          <p className="mt-1 text-xs text-slate-400">
            Active digital evidence investigations, lead correlation, and analyst assignments.
          </p>
        </div>

        {canCreate && (
          <Link href="/cases/new">
            <Button variant="primary" leftIcon={<PlusIcon size={14} />}>
              Create New Case
            </Button>
          </Link>
        )}
      </div>

      {/* Filters Bar */}
      <div className="mt-6 flex flex-col gap-3 rounded-lg border border-white/10 bg-[#0d1117] p-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex flex-1 flex-col gap-3 sm:flex-row sm:items-center">
          <div className="relative flex-1 sm:max-w-xs">
            <SearchIcon size={15} className="absolute left-3 top-2.5 text-slate-500" />
            <input
              type="text"
              placeholder="Search by name, ID, or type..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              className="w-full rounded border border-white/10 bg-[#131922] pl-9 pr-3 py-1.5 text-xs text-white placeholder-slate-500 font-mono outline-none focus:border-[#3dd3b2]"
            />
          </div>

          <div className="flex items-center gap-2">
            <FilterIcon size={14} className="text-slate-500" />
            <select
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
              className="rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-xs text-slate-300 outline-none focus:border-[#3dd3b2]"
            >
              {STATUS_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>

            <select
              value={priorityFilter}
              onChange={(e) => {
                setPriorityFilter(e.target.value);
                setPage(1);
              }}
              className="rounded border border-white/10 bg-[#131922] px-2.5 py-1.5 text-xs text-slate-300 outline-none focus:border-[#3dd3b2]"
            >
              {PRIORITY_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        </div>
      </div>

      {/* Error State */}
      {error && (
        <div className="mt-4 rounded border border-rose-500/30 bg-rose-500/10 p-3 text-xs text-rose-400">
          <p className="font-semibold">Error Loading Cases</p>
          <p className="mt-0.5 font-mono text-[11px] opacity-90">{error}</p>
        </div>
      )}

      {/* Table / Skeleton */}
      {loading ? (
        <div className="mt-6 rounded-lg border border-white/10 bg-[#0d1117] p-5">
          <TableSkeleton rows={5} columns={6} />
        </div>
      ) : data && data.items.length > 0 ? (
        <div className="mt-6 overflow-hidden rounded-lg border border-white/10 bg-[#0d1117]">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs text-slate-300">
              <thead className="border-b border-white/10 bg-[#07090e] font-mono text-[10px] uppercase tracking-wider text-slate-400">
                <tr>
                  <th className="px-4 py-3">Case ID</th>
                  <th className="px-4 py-3">Case Title</th>
                  <th className="px-4 py-3">Investigation Type</th>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Created</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {data.items.map((item: Case) => (
                  <tr key={item.id} className="transition-colors hover:bg-white/5">
                    <td className="whitespace-nowrap px-4 py-3 font-mono font-semibold text-sky-400">
                      {item.case_id}
                    </td>
                    <td className="px-4 py-3">
                      <Link
                        href={`/cases/${item.id}`}
                        className="font-medium text-white hover:text-[#3dd3b2] transition-colors"
                      >
                        {item.name}
                      </Link>
                      {item.description && (
                        <p className="text-[11px] text-slate-500 truncate max-w-xs">{item.description}</p>
                      )}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400">{item.investigation_type}</td>
                    <td className="px-4 py-3">
                      <Badge variant={getPriorityBadgeVariant(item.priority)}>
                        {item.priority}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant={getStatusBadgeVariant(item.status)}>
                        {item.status}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-400 text-[11px]">
                      {new Date(item.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link href={`/cases/${item.id}`}>
                        <Button variant="ghost" size="sm" leftIcon={<ChevronRightIcon size={14} />}>
                          Open Case
                        </Button>
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div className="flex items-center justify-between border-t border-white/10 bg-[#07090e] px-4 py-2.5 text-xs text-slate-400 font-mono">
            <span>
              Page {data.page} of {data.pages} ({data.total} total cases)
            </span>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={data.page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={data.page >= data.pages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </div>
      ) : (
        <div className="mt-8 rounded-lg border border-dashed border-white/15 bg-[#0d1117] p-8 text-center">
          <CaseIcon size={32} className="mx-auto text-slate-500 mb-2" />
          <p className="text-sm font-medium text-slate-300">No Investigation Cases Found</p>
          <p className="mt-1 text-xs text-slate-500">Create a case or adjust your search filters to begin.</p>
          {canCreate && (
            <div className="mt-4">
              <Link href="/cases/new">
                <Button variant="primary" size="sm" leftIcon={<PlusIcon size={14} />}>
                  Create New Case
                </Button>
              </Link>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
