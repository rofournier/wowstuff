/**
 * Dégradé léger par classe WoW (bg-gradient-to-br + from/via/to).
 * Fallback déterministe si la classe n’est pas listée.
 */
const CLASS_GRADIENTS: Record<string, string> = {
  "death-knight": "from-slate-800/95 via-red-950/45 to-zinc-950",
  "demon-hunter": "from-purple-950/90 via-fuchsia-950/35 to-zinc-950",
  druid: "from-amber-950/75 via-emerald-950/45 to-zinc-950",
  hunter: "from-green-950/85 via-lime-950/25 to-zinc-950",
  mage: "from-sky-950/90 via-indigo-950/40 to-zinc-950",
  monk: "from-teal-950/85 via-cyan-950/30 to-zinc-950",
  paladin: "from-rose-950/55 via-amber-950/45 to-zinc-950",
  priest: "from-slate-700/85 via-indigo-950/45 to-zinc-950",
  rogue: "from-yellow-950/50 via-amber-950/45 to-zinc-950",
  shaman: "from-blue-950/90 via-cyan-950/35 to-zinc-950",
  warlock: "from-violet-950/90 via-purple-950/45 to-zinc-950",
  warrior: "from-stone-800/90 via-orange-950/30 to-zinc-950",
  evoker: "from-emerald-950/80 via-teal-950/40 to-zinc-950",
};

const FALLBACK_ROTATION = [
  "from-slate-800/90 via-slate-900/50 to-zinc-950",
  "from-zinc-800/90 via-neutral-900/50 to-zinc-950",
  "from-stone-800/85 via-zinc-900/45 to-zinc-950",
  "from-neutral-800/90 via-slate-900/40 to-zinc-950",
];

export function gradientForClass(classSlug: string): string {
  const key = classSlug.toLowerCase();
  if (CLASS_GRADIENTS[key]) return CLASS_GRADIENTS[key];
  let h = 0;
  for (let i = 0; i < key.length; i++) h = (h * 31 + key.charCodeAt(i)) >>> 0;
  return FALLBACK_ROTATION[h % FALLBACK_ROTATION.length];
}

/** Bandeau rôle (coin) — couleurs lisibles sur fond sombre */
export function roleRibbonClasses(role: string): string {
  const r = role.toLowerCase();
  if (r === "tank") {
    return "border-l border-b border-red-500/40 bg-red-950/95 text-red-100 shadow-sm shadow-red-950/50";
  }
  if (r === "healer" || r === "heal") {
    return "border-l border-b border-emerald-500/40 bg-emerald-950/95 text-emerald-50 shadow-sm shadow-emerald-950/50";
  }
  if (r === "dps") {
    return "border-l border-b border-amber-500/45 bg-amber-950/95 text-amber-50 shadow-sm shadow-amber-950/50";
  }
  return "border-l border-b border-slate-500/40 bg-slate-800/95 text-slate-100 shadow-sm";
}
