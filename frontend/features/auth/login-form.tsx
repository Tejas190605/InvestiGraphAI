"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/context/auth-context";

export function LoginForm() {
  const router = useRouter();
  const { login, loginDemo, isAuthenticated, isLoading } = useAuth();
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  React.useEffect(() => {
    if (isAuthenticated && !isLoading) {
      router.push("/");
    }
  }, [isAuthenticated, isLoading, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!identifier || !password) {
      setError("Please fill in all fields.");
      return;
    }
    setError(null);
    setIsSubmitting(true);

    try {
      await login(identifier, password);
      router.push("/");
    } catch (err: unknown) {
      if (err instanceof Error) {
        setError(err.message);
      } else {
        setError("Login failed. Please check your credentials.");
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  const fillQuickUser = (email: string) => {
    setIdentifier(email);
    setError(null);
  };

  return (
    <div className="w-full max-w-md rounded-xl border border-slate-800 bg-[#101722] p-8 shadow-2xl">
      <div className="mb-6">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-[#3dd3b2]">
          Authentication
        </p>
        <h2 className="mt-2 text-2xl font-bold text-white">Sign in to InvestiGraph</h2>
        <p className="mt-1 text-sm text-slate-400">
          Access your digital investigation workspace
        </p>
      </div>

      {error && (
        <div className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-400">
          <p className="font-medium">Authentication Error</p>
          <p className="mt-0.5 text-xs opacity-90">{error}</p>
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-5">
        <div>
          <label htmlFor="identifier" className="block text-xs font-medium text-slate-300">
            Username or Email
          </label>
          <input
            id="identifier"
            type="text"
            value={identifier}
            onChange={(e) => setIdentifier(e.target.value)}
            placeholder="e.g. analyst@example.local"
            className="mt-1.5 w-full rounded-lg border border-slate-800 bg-[#0b1018] px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none transition focus:border-[#3dd3b2] focus:ring-1 focus:ring-[#3dd3b2]"
            required
          />
        </div>

        <div>
          <label htmlFor="password" className="block text-xs font-medium text-slate-300">
            Password
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="••••••••••••"
            className="mt-1.5 w-full rounded-lg border border-slate-800 bg-[#0b1018] px-3.5 py-2.5 text-sm text-white placeholder-slate-500 outline-none transition focus:border-[#3dd3b2] focus:ring-1 focus:ring-[#3dd3b2]"
            required
          />
        </div>

        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full rounded-lg bg-[#3dd3b2] px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-[#34be9f] active:scale-[0.99] disabled:opacity-50"
        >
          {isSubmitting ? "Signing in..." : "Sign in"}
        </button>

        <button
          type="button"
          disabled={isSubmitting}
          onClick={async () => {
            setError(null);
            setIsSubmitting(true);
            try {
              await loginDemo();
              router.push("/");
            } catch (err: unknown) {
              setError(err instanceof Error ? err.message : "Demo session failed.");
            } finally {
              setIsSubmitting(false);
            }
          }}
          className="w-full rounded-lg border border-[#3dd3b2]/40 bg-[#3dd3b2]/10 px-4 py-2.5 text-sm font-semibold text-[#3dd3b2] transition hover:bg-[#3dd3b2]/20 disabled:opacity-50"
        >
          Launch Demo Workspace (Restricted Analyst)
        </button>
      </form>

      <div className="mt-8 border-t border-slate-800/80 pt-5">
        <p className="text-xs font-medium text-slate-400">Development Seed Users</p>
        <div className="mt-2.5 flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => fillQuickUser("admin@example.local")}
            className="rounded-md border border-amber-500/30 bg-amber-500/10 px-2.5 py-1 text-xs font-mono text-amber-300 hover:bg-amber-500/20"
          >
            admin@example.local
          </button>
          <button
            type="button"
            onClick={() => fillQuickUser("analyst@example.local")}
            className="rounded-md border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-1 text-xs font-mono text-cyan-300 hover:bg-cyan-500/20"
          >
            analyst@example.local
          </button>
          <button
            type="button"
            onClick={() => fillQuickUser("viewer@example.local")}
            className="rounded-md border border-slate-500/30 bg-slate-500/10 px-2.5 py-1 text-xs font-mono text-slate-300 hover:bg-slate-500/20"
          >
            viewer@example.local
          </button>
        </div>
      </div>
    </div>
  );
}
