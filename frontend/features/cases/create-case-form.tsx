"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/auth-context";
import { createCaseApi } from "@/services/case-api";
import { CasePriority } from "@/types/case";

const TYPE_OPTIONS = [
  { label: "Financial Crime & Money Laundering", value: "FINANCIAL_CRIME" },
  { label: "Cyber Fraud & Identity Theft", value: "CYBER_FRAUD" },
  { label: "Organized Crime & Syndicate", value: "ORGANIZED_NETWORK" },
  { label: "General Investigation", value: "GENERAL" },
];

export function CreateCaseForm() {
  const router = useRouter();
  const { accessToken, user } = useAuth();

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [investigationType, setInvestigationType] = useState("FINANCIAL_CRIME");
  const [priority, setPriority] = useState<CasePriority>("MEDIUM");

  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canCreate = user?.roles.some((r) => r === "ADMIN" || r === "ANALYST");

  if (!canCreate && user) {
    return (
      <div className="mx-auto max-w-2xl rounded-xl border border-red-500/30 bg-red-500/10 p-8 text-center">
        <h2 className="text-xl font-bold text-red-400">Access Denied</h2>
        <p className="mt-2 text-sm text-slate-300">
          Only Analysts and Administrators are authorized to create new investigation cases.
        </p>
        <Link
          href="/cases"
          className="mt-6 inline-block rounded-lg bg-slate-800 px-4 py-2 text-sm text-white"
        >
          Return to Cases
        </Link>
      </div>
    );
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) {
      setError("Case Name is required.");
      return;
    }
    if (!accessToken) {
      setError("You must be authenticated to create a case.");
      return;
    }

    setError(null);
    setIsSubmitting(true);

    try {
      const created = await createCaseApi(accessToken, {
        name: name.trim(),
        description: description.trim() || undefined,
        investigation_type: investigationType,
        priority,
      });
      router.push(`/cases/${created.case_id}`);
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Failed to create case. Please try again.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <Link href="/cases" className="text-xs font-semibold text-[#3dd3b2] hover:underline">
            &larr; Back to Cases
          </Link>
          <h1 className="mt-2 text-2xl font-bold text-white">Create Investigation Case</h1>
          <p className="mt-1 text-sm text-slate-400">
            Initialize a new evidence correlation workspace.
          </p>
        </div>
      </div>

      {error && (
        <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-400">
          <p className="font-medium">Creation Failed</p>
          <p className="mt-0.5 text-xs opacity-90">{error}</p>
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="space-y-6 rounded-xl border border-slate-800 bg-[#101722] p-8 shadow-xl"
      >
        <div>
          <label htmlFor="name" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
            Case Name <span className="text-red-400">*</span>
          </label>
          <input
            id="name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Operation ShadowLink"
            className="mt-2 w-full rounded-lg border border-slate-800 bg-[#0b1018] px-4 py-2.5 text-sm text-white placeholder-slate-500 outline-none transition focus:border-[#3dd3b2]"
            required
          />
        </div>

        <div className="grid gap-6 md:grid-cols-2">
          <div>
            <label htmlFor="investigationType" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
              Investigation Type
            </label>
            <select
              id="investigationType"
              value={investigationType}
              onChange={(e) => setInvestigationType(e.target.value)}
              className="mt-2 w-full rounded-lg border border-slate-800 bg-[#0b1018] px-4 py-2.5 text-sm text-white outline-none focus:border-[#3dd3b2]"
            >
              {TYPE_OPTIONS.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="priority" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
              Priority Level
            </label>
            <select
              id="priority"
              value={priority}
              onChange={(e) => setPriority(e.target.value as CasePriority)}
              className="mt-2 w-full rounded-lg border border-slate-800 bg-[#0b1018] px-4 py-2.5 text-sm text-white outline-none focus:border-[#3dd3b2]"
            >
              <option value="LOW">Low</option>
              <option value="MEDIUM">Medium</option>
              <option value="HIGH">High</option>
              <option value="CRITICAL">Critical</option>
            </select>
          </div>
        </div>

        <div>
          <label htmlFor="description" className="block text-xs font-semibold uppercase tracking-wider text-slate-300">
            Case Summary & Objective
          </label>
          <textarea
            id="description"
            rows={4}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Brief overview of background context, primary entities, or objective..."
            className="mt-2 w-full rounded-lg border border-slate-800 bg-[#0b1018] px-4 py-2.5 text-sm text-white placeholder-slate-500 outline-none transition focus:border-[#3dd3b2]"
          />
        </div>

        <div className="rounded-lg border border-slate-800/80 bg-[#0b1018]/50 p-4 text-xs text-slate-400">
          <p className="font-semibold text-slate-300">Default Status</p>
          <p className="mt-1">
            Newly created cases default to status <span className="font-mono text-cyan-300">NEW</span>. Case ID will be automatically formatted (e.g. CASE-0001).
          </p>
        </div>

        <div className="flex items-center justify-end gap-3 pt-2">
          <Link
            href="/cases"
            className="rounded-lg border border-slate-800 px-4 py-2 text-sm text-slate-300 hover:bg-slate-800 hover:text-white"
          >
            Cancel
          </Link>
          <button
            type="submit"
            disabled={isSubmitting}
            className="rounded-lg bg-[#3dd3b2] px-5 py-2 text-sm font-semibold text-slate-950 transition hover:bg-[#34be9f] disabled:opacity-50"
          >
            {isSubmitting ? "Creating Case..." : "Create Case"}
          </button>
        </div>
      </form>
    </div>
  );
}
