import { z } from "zod";

/**
 * Runtime-validated shapes for everything the API returns.
 *
 * Validation is not ceremony here: an event that arrives without a status or an
 * accuracy radius must not be rendered as if it were confirmed and precisely
 * located. Parsing fails loudly instead.
 */

export const EventStatusSchema = z.enum([
  "DRAFT",
  "UNCONFIRMED",
  "DEVELOPING",
  "PROBABLE",
  "CONFIRMED",
  "DISPUTED",
  "RETRACTED",
  "ARCHIVED",
]);
export type EventStatus = z.infer<typeof EventStatusSchema>;

export const EventSchema = z.object({
  id: z.string(),
  title: z.string(),
  summary: z.string(),
  domain: z.string(),
  status: EventStatusSchema,
  confidence_score: z.number(),
  // nullish().transform() rather than default(): a default leaves the inferred
  // input type optional, which then leaks `| undefined` into every consumer.
  confidence_breakdown: z
    .record(z.unknown())
    .nullish()
    .transform((value) => value ?? {}),
  event_time: z.string().nullable(),
  created_at: z.string(),
  updated_at: z.string(),
  latitude: z.number().nullable(),
  longitude: z.number().nullable(),
  accuracy_radius_m: z.number(),
  geolocation_method: z.string().nullable(),
  sensitivity_level: z.string(),
  is_synthetic: z.boolean(),
  is_published: z.boolean(),
  publish_after: z.string().nullable().optional(),
});
export type ConflictEvent = z.infer<typeof EventSchema>;

export const EventListSchema = z.object({
  items: z.array(EventSchema),
  total: z.number(),
  page: z.number(),
  page_size: z.number(),
});
export type EventList = z.infer<typeof EventListSchema>;

export const MapEventSchema = z.object({
  id: z.string(),
  lat: z.number(),
  lon: z.number(),
  domain: z.string(),
  status: EventStatusSchema,
  confidence: z.number(),
  accuracy_radius_m: z.number(),
  event_time: z.string().nullable(),
  is_synthetic: z.boolean(),
});
export type MapEvent = z.infer<typeof MapEventSchema>;

export const ViewportEventsSchema = z.object({
  items: z.array(MapEventSchema),
  returned: z.number(),
  limit: z.number(),
});

export const ClusterSchema = z.object({
  latitude: z.number(),
  longitude: z.number(),
  count: z.number(),
  max_confidence: z.number(),
  domains: z.array(z.string()),
});
export type Cluster = z.infer<typeof ClusterSchema>;

export const EventSourceSchema = z.object({
  id: z.string(),
  url: z.string().nullable(),
  added_at: z.string(),
});
export type EventSourceRef = z.infer<typeof EventSourceSchema>;

export const SourceGraphSchema = z.object({
  total_reports: z.number(),
  independent_family_count: z.number(),
  nodes: z.array(
    z.object({
      report_id: z.string(),
      url: z.string().nullable(),
      publisher_host: z.string().nullable(),
      title: z.string().nullable(),
    })
  ),
  edges: z.array(
    z.object({
      from_report_id: z.string(),
      to_report_id: z.string(),
      relationship: z.string(),
      similarity: z.number(),
    })
  ),
});
export type SourceGraph = z.infer<typeof SourceGraphSchema>;

export const EventWeaponSchema = z.object({
  association_id: z.string(),
  weapon_id: z.string(),
  name: z.string(),
  category: z.string(),
  mention_text: z.string().nullable(),
  confidence: z.number(),
  identification_status: z.string(),
  source_citation: z.string().nullable().optional(),
  specifications_disclaimer: z.string(),
});
export type EventWeapon = z.infer<typeof EventWeaponSchema>;

export const ClaimSchema = z.object({
  report_id: z.string(),
  claim_type: z.string(),
  attributed_to: z.string().nullable(),
  text: z.string(),
  url: z.string().nullable(),
  published_at: z.string().nullable(),
});
export type Claim = z.infer<typeof ClaimSchema>;

export const CorrectionSchema = z.object({
  id: z.string(),
  field_name: z.string(),
  old_value: z.string().nullable(),
  new_value: z.string().nullable(),
  reason: z.string(),
  corrected_by: z.string().nullable(),
  created_at: z.string(),
});
export type Correction = z.infer<typeof CorrectionSchema>;

export const EventVersionSchema = z.object({
  id: z.string(),
  version_number: z.number(),
  snapshot: z.record(z.unknown()),
  changed_by: z.string().nullable(),
  change_reason: z.string().nullable(),
  created_at: z.string(),
});
export type EventVersion = z.infer<typeof EventVersionSchema>;

export const EvidenceSchema = z.object({
  event_id: z.string(),
  supporting: z.array(z.record(z.unknown())),
  contradicting: z.array(z.record(z.unknown())),
  confidence_score: z.number(),
  confidence_explanation: z.array(z.string()),
  penalties_applied: z.array(z.record(z.unknown())),
  location_accuracy_radius_m: z.number(),
  geolocation_method: z.string().nullable(),
  media_evidence: z.array(z.unknown()),
});
export type Evidence = z.infer<typeof EvidenceSchema>;

export const WeaponSchema = z.object({
  id: z.string(),
  name: z.string(),
  category: z.string(),
  source_citation: z.string().nullable(),
  notes: z.string().nullable(),
});
export type Weapon = z.infer<typeof WeaponSchema>;

export const WeaponDetailSchema = WeaponSchema.extend({
  // Required rather than defaulted: the API always sends these, and a default
  // would make the inferred type optional at every call site.
  aliases: z.array(z.string()),
  origin_country: z.string().nullable(),
  event_count: z.number(),
  specifications_disclaimer: z.string(),
});
export type WeaponDetail = z.infer<typeof WeaponDetailSchema>;

export const ActorSchema = z.object({
  id: z.string(),
  name: z.string(),
  actor_type: z.string(),
  aliases: z.array(z.string()),
});
export type Actor = z.infer<typeof ActorSchema>;

export const CountrySchema = z.object({
  id: z.string(),
  iso2: z.string(),
  iso3: z.string(),
  name: z.string(),
  centroid_lat: z.number(),
  centroid_lon: z.number(),
});
export type Country = z.infer<typeof CountrySchema>;

export const SourceRegistrySchema = z.object({
  id: z.string(),
  name: z.string(),
  source_type: z.string(),
  url: z.string().nullable(),
  reliability_tier: z.string().nullable(),
  is_active: z.boolean(),
});
export type SourceRegistryEntry = z.infer<typeof SourceRegistrySchema>;

export const CollectorStatusSchema = z.object({
  collector_name: z.string(),
  source_type: z.string(),
  health_status: z.string(),
  last_success_at: z.string().nullable(),
  last_attempt_at: z.string().nullable(),
  items_collected_total: z.number(),
  last_error: z.string().nullable().optional(),
});
export type CollectorStatus = z.infer<typeof CollectorStatusSchema>;

export const StatisticsSchema = z.object({
  total_published_events: z.number(),
  by_status: z.record(z.number()),
  by_domain: z.record(z.number()),
  synthetic_events: z.number(),
  raw_reports_total: z.number(),
  raw_reports_unprocessed: z.number(),
  last_ingestion_at: z.string().nullable(),
  generated_at: z.string(),
});
export type Statistics = z.infer<typeof StatisticsSchema>;

export const TimelineSchema = z.object({
  interval: z.string(),
  buckets: z.array(z.object({ bucket_start: z.string(), count: z.number() })),
});
export type Timeline = z.infer<typeof TimelineSchema>;

export const LiveStatusSchema = z.object({
  type: z.string().optional(),
  server_time: z.string(),
  last_ingestion_at: z.string().nullable(),
  publication_delay_minutes: z.number(),
  notice: z.string(),
});
export type LiveStatus = z.infer<typeof LiveStatusSchema>;
