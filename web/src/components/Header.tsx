import { Link } from "react-router-dom";
import { getApiBase } from "../api";

export function Header() {
  const apiBase = getApiBase();
  const docsUrl = apiBase ? `${apiBase}/docs` : "#";

  return (
    <header className="border-b border-wow-border/80 bg-wow-panel/50 backdrop-blur-sm sticky top-0 z-40">
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-4 sm:px-6">
        <Link to="/" className="group flex items-baseline gap-3">
          <span className="font-display text-xl font-bold tracking-wide text-wow-gold sm:text-2xl">
            BIS Explorer
          </span>
          <span className="hidden text-xs text-slate-500 group-hover:text-slate-400 sm:inline">
            Wowhead builds showcase
          </span>
        </Link>
        <a
          href={docsUrl}
          target="_blank"
          rel="noreferrer"
          className="text-xs text-slate-500 underline-offset-4 hover:text-wow-gold hover:underline"
        >
          Swagger
        </a>
      </div>
    </header>
  );
}
