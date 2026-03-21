export interface BuildSummary {
  class_slug: string;
  spec_slug: string;
  spec_label: string | null;
  role: string;
  class_spec_role: string;
  guide_url: string | null;
  bis_gear_url: string | null;
  retrieved_at: string | null;
}

export interface SpecRoleOption {
  role: string;
  class_spec_role: string;
  guide_url: string | null;
  bis_gear_url: string | null;
  title: string | null;
}

export interface SpecDisambiguation {
  class_slug: string;
  spec_slug: string;
  spec_label: string | null;
  roles: SpecRoleOption[];
  detail: string;
}

export interface BisItem {
  item_name: string;
  source?: string | null;
  item_url?: string | null;
  item_id?: number | null;
  item_image_url?: string | null;
  item_level?: number | null;
  bind_text?: string | null;
  inventory_slot?: string | null;
  armor_type?: string | null;
  armor?: number | null;
  durability_text?: string | null;
  required_classes?: string | null;
  required_level?: number | null;
  sell_price?: string | null;
  stats_text?: string | null;
}

export interface GuideMetadata {
  title?: string | null;
  category?: string | null;
  author?: string | null;
  rating?: string | null;
  comments?: string | null;
  expansion?: string | null;
  guide_url?: string | null;
}

export interface BuildPayload {
  build: Record<string, unknown>;
  guide_metadata: GuideMetadata;
  bis_gear: {
    variants: Array<{
      variant_name: string;
      items_by_slot: Record<string, BisItem[]>;
    }>;
  };
  retrieved_at?: string | null;
}
