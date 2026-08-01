"use client";

/**
 * Admin API client.
 *
 * The bearer token is held in sessionStorage, not localStorage: it is cleared
 * when the tab closes, which is the right default for a review console that
 * may be left open on a shared machine.
 */

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

const TOKEN_KEY = "gcig.admin.token";

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number
  ) {
    super(message);
    this.name = "ApiError";
  }
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.sessionStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  window.sessionStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  window.sessionStorage.removeItem(TOKEN_KEY);
}

async function request<T>(
  path: string,
  options: { method?: string; body?: unknown; auth?: boolean } = {}
): Promise<T> {
  const { method = "GET", body, auth = true } = options;

  const headers: Record<string, string> = { Accept: "application/json" };
  if (body !== undefined) headers["Content-Type"] = "application/json";

  if (auth) {
    const token = getToken();
    if (!token) throw new ApiError("Not signed in", 401);
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  if (response.status === 401) {
    clearToken();
    throw new ApiError("Session expired. Please sign in again.", 401);
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const payload = await response.json();
      if (typeof payload?.detail === "string") detail = payload.detail;
    } catch {
      // Keep the generic message.
    }
    throw new ApiError(detail, response.status);
  }

  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export interface AdminEvent {
  id: string;
  title: string;
  summary: string;
  domain: string;
  status: string;
  confidence_score: number;
  confidence_breakdown: Record<string, unknown>;
  event_time: string | null;
  created_at: string;
  updated_at: string;
  latitude: number | null;
  longitude: number | null;
  accuracy_radius_m: number;
  geolocation_method: string | null;
  sensitivity_level: string;
  is_synthetic: boolean;
  is_published: boolean;
  publish_after: string | null;
}

export interface CollectorRow {
  collector_name: string;
  source_type: string;
  health_status: string;
  last_success_at: string | null;
  last_attempt_at: string | null;
  last_error: string | null;
  items_collected_total: number;
  checkpoint_data: Record<string, unknown>;
}

export interface AuditRow {
  event_id: string;
  version_number: number;
  action: string | null;
  changed_by: string | null;
  change_reason: string | null;
  created_at: string;
  snapshot: Record<string, unknown>;
}

export interface SourceRow {
  id: string;
  name: string;
  source_type: string;
  url: string | null;
  reliability_tier: string | null;
  is_active: boolean;
}

export const adminApi = {
  setupStatus: () => request<{ needs_setup: boolean }>("/api/v1/admin/setup/status", { auth: false }),

  setup: (email: string, password: string) =>
    request<{ access_token: string }>("/api/v1/admin/setup", {
      method: "POST",
      body: { email, password },
      auth: false,
    }),

  login: (email: string, password: string) =>
    request<{ access_token: string }>("/api/v1/admin/login", {
      method: "POST",
      body: { email, password },
      auth: false,
    }),

  me: () => request<{ id: string; email: string; role: string }>("/api/v1/admin/me"),

  reviewQueue: () => request<AdminEvent[]>("/api/v1/admin/review-queue"),

  listEvents: (query = "") =>
    request<{ items: AdminEvent[]; total: number }>(`/api/v1/admin/events${query}`),

  getEvent: (id: string) => request<AdminEvent>(`/api/v1/admin/events/${id}`),

  rawReports: (id: string) =>
    request<
      {
        id: string;
        collector_name: string;
        title: string | null;
        url: string | null;
        published_at: string | null;
        relevance_label: string | null;
        is_synthetic: boolean;
      }[]
    >(`/api/v1/admin/events/${id}/raw-reports`),

  approve: (id: string, reason: string, newStatus?: string) =>
    request<AdminEvent>(`/api/v1/admin/events/${id}/approve`, {
      method: "POST",
      body: { reason, new_status: newStatus ?? null },
    }),

  reject: (id: string, reason: string) =>
    request<AdminEvent>(`/api/v1/admin/events/${id}/reject`, {
      method: "POST",
      body: { reason },
    }),

  retract: (id: string, reason: string) =>
    request<AdminEvent>(`/api/v1/admin/events/${id}/retract`, {
      method: "POST",
      body: { reason },
    }),

  unpublish: (id: string, reason: string) =>
    request<AdminEvent>(`/api/v1/admin/events/${id}/unpublish`, {
      method: "POST",
      body: { reason },
    }),

  changeStatus: (id: string, newStatus: string, reason: string) =>
    request<AdminEvent>(`/api/v1/admin/events/${id}/status`, {
      method: "POST",
      body: { new_status: newStatus, reason },
    }),

  correct: (id: string, fieldName: string, newValue: string, reason: string) =>
    request<AdminEvent>(`/api/v1/admin/events/${id}/correct`, {
      method: "POST",
      body: { field_name: fieldName, new_value: newValue, reason },
    }),

  setLocation: (
    id: string,
    latitude: number,
    longitude: number,
    accuracyRadiusM: number,
    reason: string
  ) =>
    request<AdminEvent>(`/api/v1/admin/events/${id}/location`, {
      method: "POST",
      body: {
        latitude,
        longitude,
        accuracy_radius_m: accuracyRadiusM,
        reason,
      },
    }),

  setPublicationDelay: (id: string, delayMinutes: number, reason: string) =>
    request<AdminEvent>(`/api/v1/admin/events/${id}/publication-delay`, {
      method: "POST",
      body: { delay_minutes: delayMinutes, reason },
    }),

  associateWeapon: (id: string, weaponId: string, confidence: number, mentionText?: string) =>
    request<{ status: string; weapon: string }>(`/api/v1/admin/events/${id}/weapons`, {
      method: "POST",
      body: { weapon_id: weaponId, confidence, mention_text: mentionText ?? null },
    }),

  removeWeapon: (eventId: string, associationId: string) =>
    request<{ status: string }>(`/api/v1/admin/events/${eventId}/weapons/${associationId}`, {
      method: "DELETE",
    }),

  eventWeapons: (id: string) =>
    request<
      {
        association_id: string;
        weapon_id: string;
        name: string;
        category: string;
        confidence: number;
        identification_status: string;
        mention_text: string | null;
      }[]
    >(`/api/v1/events/${id}/weapons`, { auth: false }),

  createEvent: (payload: Record<string, unknown>) =>
    request<AdminEvent>("/api/v1/admin/events", { method: "POST", body: payload }),

  collectors: () => request<CollectorRow[]>("/api/v1/admin/collectors"),

  resetCheckpoint: (name: string) =>
    request<{ status: string }>(`/api/v1/admin/collectors/${name}/reset-checkpoint`, {
      method: "POST",
    }),

  sources: () => request<SourceRow[]>("/api/v1/admin/sources"),

  toggleSource: (id: string) =>
    request<SourceRow>(`/api/v1/admin/sources/${id}/toggle`, { method: "POST" }),

  auditLog: () => request<AuditRow[]>("/api/v1/admin/audit-log"),

  weapons: () =>
    request<{ id: string; name: string; category: string }[]>("/api/v1/weapons", { auth: false }),

  statistics: () =>
    request<{
      total_published_events: number;
      raw_reports_total: number;
      raw_reports_unprocessed: number;
      by_status: Record<string, number>;
      last_ingestion_at: string | null;
    }>("/api/v1/system/statistics", { auth: false }),
};
