import { Link } from "react-router-dom";
import type { BuildSummary } from "../types";
import { gradientForClass, roleRibbonClasses } from "../utils/classGradients";

function formatClass(name: string) {
  return name.replace(/-/g, " ");
}

function formatRoleLabel(role: string) {
  const r = role.toLowerCase();
  if (r === "heal") return "Healer";
  return role;
}

export function BuildCard({ b }: { b: BuildSummary }) {
  const to = `/build/${encodeURIComponent(b.class_slug)}/${encodeURIComponent(b.spec_slug)}/${encodeURIComponent(b.role)}`;
  const grad = gradientForClass(b.class_slug);
  const ribbon = roleRibbonClasses(b.role);

  return (
    <Link
      to={to}
      className={`group relative block overflow-hidden rounded-xl border border-white/10 bg-gradient-to-br ${grad} p-4 pb-5 shadow-md shadow-black/30 ring-1 ring-white/5 transition hover:ring-wow-gold/30 hover:shadow-lg hover:shadow-black/40`}
    >
      {/* Voile léger pour lisibilité du texte sur dégradés */}
      <div
        className="pointer-events-none absolute inset-0 bg-gradient-to-t from-black/25 via-transparent to-white/5"
        aria-hidden
      />

      {/* Bandeau rôle — coin supérieur droit */}
      <div
        className={`absolute right-0 top-0 z-20 rounded-bl-lg px-2.5 py-1.5 text-[10px] font-bold uppercase tracking-[0.12em] ${ribbon}`}
      >
        {formatRoleLabel(b.role)}
      </div>

      <div className="relative z-10 pr-14">
        <p className="font-display text-xl font-semibold capitalize leading-tight tracking-wide text-white drop-shadow-[0_1px_2px_rgba(0,0,0,0.85)] sm:text-[1.35rem]">
          {formatClass(b.class_slug)}
        </p>
        <p className="mt-2.5 text-[15px] font-semibold leading-snug text-slate-50 sm:text-base">
          <span className="drop-shadow-sm">
            {b.spec_label || b.spec_slug.replace(/-/g, " ")}
          </span>
        </p>
      </div>

      <div className="relative z-10 mt-3 flex items-center justify-end border-t border-white/10 pt-2.5">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-wow-gold/90 transition group-hover:text-wow-gold">
          Open build →
        </span>
      </div>
    </Link>
  );
}
