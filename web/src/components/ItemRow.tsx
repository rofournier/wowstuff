import type { BisItem } from "../types";

function hasItemTooltipDetails(item: BisItem): boolean {
  const checks: unknown[] = [
    item.item_level,
    item.bind_text,
    item.inventory_slot,
    item.armor_type,
    item.armor,
    item.stats_text,
    item.durability_text,
    item.required_classes,
    item.required_level,
    item.sell_price,
  ];
  return checks.some((v) => v != null && v !== "");
}

export function ItemRow({ item }: { item: BisItem }) {
  const showTip = hasItemTooltipDetails(item);

  return (
    <div
      className={`group relative grid grid-cols-[auto_1fr] items-center gap-2 rounded-lg border border-wow-border/60 bg-slate-900/40 px-2 py-1.5 sm:gap-3 sm:px-2.5 sm:py-1.5 ${showTip ? "cursor-default" : ""}`}
      tabIndex={showTip ? 0 : undefined}
    >
      {/* Icône : carré plus grand, object-contain pour remplir au max sans déformer */}
      <div className="relative aspect-square w-[4.5rem] shrink-0 overflow-hidden rounded-md border border-wow-border bg-gradient-to-b from-slate-800/90 to-black/80 sm:w-[5.25rem] md:w-24">
        {item.item_image_url ? (
          <img
            src={item.item_image_url}
            alt=""
            className="h-full w-full object-contain object-center p-0.5"
            loading="lazy"
          />
        ) : (
          <span className="absolute inset-0 flex items-center justify-center text-sm text-slate-600">?</span>
        )}
      </div>
      <div className="min-w-0 py-0.5">
        {item.item_url ? (
          <a
            href={item.item_url}
            target="_blank"
            rel="noreferrer"
            className="block text-[15px] font-medium leading-snug text-slate-100 underline-offset-2 hover:text-wow-gold hover:underline sm:text-base"
          >
            {item.item_name}
          </a>
        ) : (
          <p className="text-[15px] font-medium leading-snug text-slate-100 sm:text-base">{item.item_name}</p>
        )}
        {item.source && (
          <p className="mt-0.5 truncate text-xs leading-tight text-slate-500">{item.source}</p>
        )}
      </div>

      {showTip && (
        <div
          className="pointer-events-none invisible absolute bottom-full left-1/2 z-50 mb-2 w-[min(22rem,calc(100vw-2rem))] -translate-x-1/2 rounded border border-amber-900/80 bg-gradient-to-b from-slate-900 to-black/95 px-3 py-2 text-left text-xs text-amber-100/95 opacity-0 shadow-xl ring-1 ring-black/50 transition-opacity duration-150 group-hover:visible group-hover:opacity-100 group-focus-within:visible group-focus-within:opacity-100 sm:left-0 sm:translate-x-0"
          role="tooltip"
        >
          <div className="space-y-1 font-normal leading-snug">
            {item.item_level != null && (
              <p>
                <span className="text-amber-600/90">Item Level </span>
                <span className="text-green-400">{item.item_level}</span>
              </p>
            )}
            {item.bind_text && <p className="text-slate-200">{item.bind_text}</p>}
            {(item.inventory_slot || item.armor_type) && (
              <p className="text-slate-300">
                {[item.inventory_slot, item.armor_type].filter(Boolean).join(" ")}
              </p>
            )}
            {item.armor != null && (
              <p>
                <span className="text-green-400">{item.armor}</span> Armor
              </p>
            )}
            {item.stats_text && (
              <pre className="whitespace-pre-wrap font-sans text-[11px] text-green-300/95">{item.stats_text}</pre>
            )}
            {item.durability_text && <p className="text-slate-400">{item.durability_text}</p>}
            {item.required_classes && (
              <p>
                <span className="text-amber-600/90">Classes: </span>
                <span className="text-slate-200">{item.required_classes}</span>
              </p>
            )}
            {item.required_level != null && (
              <p>
                <span className="text-amber-600/90">Requires Level </span>
                <span className="text-green-400">{item.required_level}</span>
              </p>
            )}
            {item.sell_price && (
              <p>
                <span className="text-amber-600/90">Sell Price: </span>
                <span className="text-slate-200">{item.sell_price}</span>
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
