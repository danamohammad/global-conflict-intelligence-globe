import { z } from "zod";

import {
  ActorSchema,
  ClaimSchema,
  ClusterSchema,
  CollectorStatusSchema,
  CorrectionSchema,
  CountrySchema,
  EvidenceSchema,
  EventListSchema,
  EventSchema,
  EventSourceSchema,
  EventVersionSchema,
  EventWeaponSchema,
  LiveStatusSchema,
  SourceGraphSchema,
  SourceRegistrySchema,
  StatisticsSchema,
  TimelineSchema,
  ViewportEventsSchema,
  WeaponDetailSchema,
  WeaponSchema,
} from "./types";

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export type QueryParams = Record<
  string,
  string | number | boolean | null | undefined
>;

export function buildQuery(params: QueryParams = {}): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === null || value === undefined || value === "") continue;
    search.set(key, String(value));
  }
  const query = search.toString();
  return query ? `?${query}` : "";
}

// Generic over the schema, not its result: with `z.ZodType<T>` TypeScript can
// unify T with a schema's *input* type wherever a transform is involved, which
// silently reintroduces `undefined` into parsed values.
async function request<S extends z.ZodTypeAny>(
  path: string,
  schema: S,
  params?: QueryParams,
  init?: RequestInit
): Promise<z.output<S>> {
  const response = await fetch(`${API_BASE_URL}${path}${buildQuery(params)}`, {
    headers: { Accept: "application/json" },
    ...init,
  });

  if (!response.ok) {
    let detail = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      if (typeof body?.detail === "string") detail = body.detail;
    } catch {
      // Non-JSON error body; keep the generic message.
    }
    throw new ApiError(detail, response.status);
  }

  // Parse rather than cast: a malformed event must not reach the globe.
  return schema.parse(await response.json());
}

export const api = {
  listEvents: (params?: QueryParams) => request("/api/v1/events", EventListSchema, params),

  getEvent: (id: string) => request(`/api/v1/events/${id}`, EventSchema),

  getEventSources: (id: string) =>
    request(`/api/v1/events/${id}/sources`, z.array(EventSourceSchema)),

  getEventSourceGraph: (id: string) =>
    request(`/api/v1/events/${id}/source-graph`, SourceGraphSchema),

  getEventWeapons: (id: string) =>
    request(`/api/v1/events/${id}/weapons`, z.array(EventWeaponSchema)),

  getEventClaims: (id: string) => request(`/api/v1/events/${id}/claims`, z.array(ClaimSchema)),

  getEventEvidence: (id: string) => request(`/api/v1/events/${id}/evidence`, EvidenceSchema),

  getEventCorrections: (id: string) =>
    request(`/api/v1/events/${id}/corrections`, z.array(CorrectionSchema)),

  getEventHistory: (id: string) =>
    request(`/api/v1/events/${id}/history`, z.array(EventVersionSchema)),

  getViewportEvents: (params?: QueryParams) =>
    request("/api/v1/geo/events", ViewportEventsSchema, params),

  getClusters: (params?: QueryParams) =>
    request("/api/v1/geo/clusters", z.array(ClusterSchema), params),

  getHeatmap: (params?: QueryParams) =>
    request(
      "/api/v1/geo/heatmap",
      z.object({
        metric: z.string(),
        cell_degrees: z.number(),
        cells: z.array(z.object({ lat: z.number(), lon: z.number(), value: z.number() })),
      }),
      params
    ),

  listWeapons: (params?: QueryParams) => request("/api/v1/weapons", z.array(WeaponSchema), params),

  getWeapon: (id: string) => request(`/api/v1/weapons/${id}`, WeaponDetailSchema),

  listPlatforms: () => request("/api/v1/platforms", z.array(WeaponSchema)),

  listActors: () => request("/api/v1/actors", z.array(ActorSchema)),

  listCountries: () => request("/api/v1/countries", z.array(CountrySchema)),

  getCountry: (iso2: string) => request(`/api/v1/countries/${iso2}`, CountrySchema),

  listSources: () => request("/api/v1/sources", z.array(SourceRegistrySchema)),

  getCollectors: () => request("/api/v1/system/collectors", z.array(CollectorStatusSchema)),

  getStatistics: () => request("/api/v1/system/statistics", StatisticsSchema),

  getTimeline: (params?: QueryParams) => request("/api/v1/system/timeline", TimelineSchema, params),

  getLiveStatus: () => request("/api/v1/live/status", LiveStatusSchema),
};

/** Absolute URL for an export, used for download links. */
export function exportUrl(format: "json" | "geojson" | "csv" | "kml", params?: QueryParams) {
  return `${API_BASE_URL}/api/v1/export/${format}${buildQuery(params)}`;
}
