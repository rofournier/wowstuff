import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { buildDetailPath, fetchJson, specProbePath } from "../api";
import { ItemRow } from "../components/ItemRow";
import type { BuildPayload, SpecDisambiguation } from "../types";

export function BuildDetail() {
  const { classSlug = "", specSlug = "", role } = useParams<{
    classSlug: string;
    specSlug: string;
    role?: string;
  }>();

  const [data, setData] = useState<BuildPayload | null>(null);
  const [disambig, setDisambig] = useState<SpecDisambiguation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!classSlug || !specSlug) return;
    let cancelled = false;

    async function run() {
      setLoading(true);
      setError(null);
      setData(null);
      setDisambig(null);
      try {
        if (role) {
          const d = await fetchJson<BuildPayload>(
            buildDetailPath(classSlug, specSlug, role),
          );
          if (!cancelled) setData(d);
        } else {
          const d = await fetchJson<BuildPayload | SpecDisambiguation>(
            specProbePath(classSlug, specSlug),
          );
          if (cancelled) return;
          if ("roles" in d && Array.isArray(d.roles)) setDisambig(d);
          else setData(d as BuildPayload);
        }
      } catch (e) {
        if (!cancelled)
          setError(e instanceof Error ? e.message : String(e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    run();
    return () => {
      cancelled = true;
    };
  }, [classSlug, specSlug, role]);

  if (loading) {
    return (
      <div className="flex justify-center py-24">
        <div className="h-10 w-10 animate-spin rounded-full border-2 border-wow-gold/30 border-t-wow-gold" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <p className="text-red-400/90">{error}</p>
        <Link to="/" className="mt-6 inline-block text-wow-gold hover:underline">
          ← Back to list
        </Link>
      </div>
    );
  }

  if (disambig) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
        <Link to="/" className="text-sm text-wow-gold hover:underline">
          ← All builds
        </Link>
        <h1 className="font-display mt-6 text-3xl capitalize text-slate-100">
          {disambig.spec_label || disambig.spec_slug}
        </h1>
        <p className="mt-2 text-slate-400">{disambig.class_slug.replace(/-/g, " ")}</p>
        <p className="mt-6 text-sm text-slate-500">{disambig.detail}</p>
        <ul className="mt-8 space-y-3">
          {disambig.roles.map((r) => (
            <li key={r.class_spec_role}>
              <Link
                to={`/build/${encodeURIComponent(disambig.class_slug)}/${encodeURIComponent(disambig.spec_slug)}/${encodeURIComponent(r.role)}`}
                className="flex items-center justify-between rounded-xl border border-wow-border bg-wow-panel/80 px-4 py-4 transition hover:border-wow-gold/40"
              >
                <div>
                  <span className="font-semibold uppercase text-wow-gold">{r.role}</span>
                  {r.title && <p className="mt-1 text-sm text-slate-400">{r.title}</p>}
                </div>
                <span className="text-slate-600">→</span>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="px-4 py-16 text-center text-slate-500">
        <p>Nothing to show.</p>
        <Link to="/" className="mt-4 inline-block text-wow-gold hover:underline">
          ← Back
        </Link>
      </div>
    );
  }

  const meta = data.guide_metadata;
  const title =
    meta.title ||
    `${String(data.build?.spec_label ?? specSlug)} · ${String(data.build?.class_slug ?? classSlug)}`;

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6">
      <Link to="/" className="text-sm text-wow-gold hover:underline">
        ← All builds
      </Link>

      <div className="mt-6 border-b border-wow-border pb-8">
        <div className="flex flex-wrap items-center gap-2">
          {meta.expansion && (
            <span className="rounded-full border border-wow-gold/30 bg-wow-gold/10 px-3 py-0.5 text-xs font-semibold uppercase tracking-wide text-wow-gold">
              {meta.expansion}
            </span>
          )}
          <span className="rounded-full bg-slate-800 px-3 py-0.5 text-xs uppercase text-slate-400">
            {String(data.build?.role ?? role ?? "")}
          </span>
        </div>
        <h1 className="font-display mt-4 text-3xl font-bold text-slate-50 sm:text-4xl">{title}</h1>
        <div className="mt-4 flex flex-wrap gap-4 text-sm">
          {data.build?.guide_url && (
            <a
              href={String(data.build.guide_url)}
              target="_blank"
              rel="noreferrer"
              className="text-wow-gold hover:underline"
            >
              Guide
            </a>
          )}
          {data.build?.bis_gear_url && (
            <a
              href={String(data.build.bis_gear_url)}
              target="_blank"
              rel="noreferrer"
              className="text-slate-400 hover:text-wow-gold hover:underline"
            >
              BIS page
            </a>
          )}
        </div>
        {data.retrieved_at && (
          <p className="mt-4 text-xs text-slate-600">Data from {data.retrieved_at}</p>
        )}
      </div>

      <div className="mt-8 space-y-6 sm:mt-10">
        {data.bis_gear?.variants?.map((variant, vi) => (
          <section key={vi} className="rounded-2xl border border-wow-border bg-wow-panel/40 p-3 sm:p-4">
            <h2 className="font-display text-lg font-semibold text-wow-gold/95 sm:text-xl">
              {variant.variant_name}
            </h2>
            <div className="mt-4 space-y-5 sm:mt-5 sm:space-y-6">
              {Object.entries(variant.items_by_slot || {}).map(([slot, items]) => (
                <div key={slot}>
                  <h3 className="mb-1.5 border-b border-wow-border/80 pb-1 text-sm font-semibold uppercase tracking-wide text-slate-400">
                    {slot}
                  </h3>
                  <ul className="space-y-1">
                    {items.map((item, ii) => (
                      <li key={`${slot}-${ii}-${item.item_id ?? item.item_name}`}>
                        <ItemRow item={item} />
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
