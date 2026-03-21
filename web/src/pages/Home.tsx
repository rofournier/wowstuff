import { useEffect, useMemo, useState } from "react";
import { buildListPath, fetchJson } from "../api";
import { BuildCard } from "../components/BuildCard";
import type { BuildSummary } from "../types";

function uniqSorted<T>(arr: T[], key: (x: T) => string): string[] {
  return [...new Set(arr.map(key))].sort((a, b) => a.localeCompare(b));
}

export function Home() {
  const [builds, setBuilds] = useState<BuildSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [classFilter, setClassFilter] = useState<string>("");
  const [roleFilter, setRoleFilter] = useState<string>("");

  useEffect(() => {
    let cancelled = false;
    fetchJson<BuildSummary[]>(buildListPath())
      .then((data) => {
        if (!cancelled) setBuilds(data);
      })
      .catch((e: Error) => {
        if (!cancelled) setError(e.message);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const classes = useMemo(() => {
    if (!builds) return [];
    return uniqSorted(builds, (b) => b.class_slug);
  }, [builds]);

  const roles = useMemo(() => {
    if (!builds) return [];
    return uniqSorted(builds, (b) => b.role);
  }, [builds]);

  const filtered = useMemo(() => {
    if (!builds) return [];
    return builds.filter((b) => {
      if (classFilter && b.class_slug !== classFilter) return false;
      if (roleFilter && b.role !== roleFilter) return false;
      return true;
    });
  }, [builds, classFilter, roleFilter]);

  if (error) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <p className="text-red-400/90">Could not load builds.</p>
        <p className="mt-2 text-sm text-slate-500">{error}</p>
        <p className="mt-6 text-xs text-slate-600">
          Set <code className="text-wow-gold/80">VITE_API_BASE_URL</code> before{" "}
          <code className="text-wow-gold/80">npm run build</code> (e.g. your{" "}
          <code className="text-wow-gold/80">https://host/bis-api</code>) and ensure CORS is
          enabled on the API.
        </p>
      </div>
    );
  }

  if (!builds) {
    return (
      <div className="flex justify-center py-24">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-wow-gold/30 border-t-wow-gold" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      <div className="mb-10 text-center sm:text-left">
        <h1 className="font-display text-3xl font-bold text-slate-100 sm:text-4xl">
          Best-in-slot builds
        </h1>
        <p className="mt-2 max-w-xl text-slate-400">
          Filter by class and role, then open a build to see every variant and item with Wowhead
          icons.
        </p>
      </div>

      <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-end">
        <div className="flex-1">
          <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-500">
            Class
          </label>
          <select
            value={classFilter}
            onChange={(e) => setClassFilter(e.target.value)}
            className="w-full rounded-lg border border-wow-border bg-wow-panel px-3 py-2.5 text-slate-100 focus:border-wow-gold/50 focus:outline-none focus:ring-1 focus:ring-wow-gold/30"
          >
            <option value="">All classes</option>
            {classes.map((c) => (
              <option key={c} value={c}>
                {c.replace(/-/g, " ")}
              </option>
            ))}
          </select>
        </div>
        <div className="flex-1">
          <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-500">
            Role
          </label>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="w-full rounded-lg border border-wow-border bg-wow-panel px-3 py-2.5 text-slate-100 focus:border-wow-gold/50 focus:outline-none focus:ring-1 focus:ring-wow-gold/30"
          >
            <option value="">All roles</option>
            {roles.map((r) => (
              <option key={r} value={r}>
                {r}
              </option>
            ))}
          </select>
        </div>
        <button
          type="button"
          onClick={() => {
            setClassFilter("");
            setRoleFilter("");
          }}
          className="rounded-lg border border-wow-border px-4 py-2.5 text-sm text-slate-400 transition hover:border-slate-500 hover:text-slate-200"
        >
          Reset
        </button>
      </div>

      <p className="mb-4 text-sm text-slate-500">
        {filtered.length} build{filtered.length !== 1 ? "s" : ""}
      </p>

      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {filtered.map((b) => (
          <li key={b.class_spec_role}>
            <BuildCard b={b} />
          </li>
        ))}
      </ul>
    </div>
  );
}
