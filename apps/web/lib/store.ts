"use client";

import { create } from "zustand";

import type { QueryParams } from "./api";

export type TimePreset =
  | "15m"
  | "1h"
  | "6h"
  | "24h"
  | "7d"
  | "30d"
  | "all"
  | "custom";

export const TIME_PRESETS: { id: TimePreset; label: string; minutes: number | null }[] = [
  { id: "15m", label: "Last 15 minutes", minutes: 15 },
  { id: "1h", label: "Last hour", minutes: 60 },
  { id: "6h", label: "Last 6 hours", minutes: 360 },
  { id: "24h", label: "Last 24 hours", minutes: 1440 },
  { id: "7d", label: "Last 7 days", minutes: 10080 },
  { id: "30d", label: "Last 30 days", minutes: 43200 },
  { id: "all", label: "All time", minutes: null },
];

export const LAYERS = [
  { id: "events", label: "Reported events", defaultOn: true },
  { id: "uncertainty", label: "Location uncertainty circles", defaultOn: true },
  { id: "clusters", label: "Cluster markers at low zoom", defaultOn: true },
  { id: "heatmap", label: "Event-density heatmap", defaultOn: false },
  { id: "confirmed", label: "Confirmed events", defaultOn: true },
  { id: "disputed", label: "Disputed events", defaultOn: true },
  { id: "retracted", label: "Retracted reports", defaultOn: true },
  { id: "synthetic", label: "Synthetic test fixtures", defaultOn: true },
] as const;

export type LayerId = (typeof LAYERS)[number]["id"];

export interface Viewport {
  minLat: number;
  maxLat: number;
  minLon: number;
  maxLon: number;
  zoom: number;
}

interface GlobeState {
  // --- Filters ---
  timePreset: TimePreset;
  customStart: string | null;
  customEnd: string | null;
  domain: string | null;
  status: string | null;
  country: string | null;
  minConfidence: number;
  search: string;
  includeSynthetic: boolean;

  // --- Map ---
  layers: Record<string, boolean>;
  viewport: Viewport | null;
  sceneMode: "3D" | "2D";
  reducedPerformance: boolean;
  showArcs: boolean;

  // --- Selection ---
  selectedEventId: string | null;

  // --- Live ---
  liveEnabled: boolean;

  setTimePreset: (preset: TimePreset) => void;
  setCustomRange: (start: string | null, end: string | null) => void;
  setFilter: (
    key: "domain" | "status" | "country" | "search",
    value: string | null
  ) => void;
  setMinConfidence: (value: number) => void;
  setIncludeSynthetic: (value: boolean) => void;
  toggleLayer: (id: string) => void;
  setViewport: (viewport: Viewport) => void;
  setSceneMode: (mode: "3D" | "2D") => void;
  setReducedPerformance: (value: boolean) => void;
  setShowArcs: (value: boolean) => void;
  selectEvent: (id: string | null) => void;
  setLiveEnabled: (value: boolean) => void;
  resetFilters: () => void;
}

const defaultLayers = Object.fromEntries(
  LAYERS.map((layer) => [layer.id, layer.defaultOn])
) as Record<string, boolean>;

export const useGlobeStore = create<GlobeState>((set) => ({
  timePreset: "7d",
  customStart: null,
  customEnd: null,
  domain: null,
  status: null,
  country: null,
  minConfidence: 0,
  search: "",
  includeSynthetic: true,

  layers: { ...defaultLayers },
  viewport: null,
  sceneMode: "3D",
  reducedPerformance: false,
  showArcs: true,

  selectedEventId: null,
  liveEnabled: true,

  setTimePreset: (preset) => set({ timePreset: preset }),
  setCustomRange: (customStart, customEnd) =>
    set({ customStart, customEnd, timePreset: "custom" }),
  setFilter: (key, value) => set({ [key]: value } as Partial<GlobeState>),
  setMinConfidence: (minConfidence) => set({ minConfidence }),
  setIncludeSynthetic: (includeSynthetic) => set({ includeSynthetic }),
  toggleLayer: (id) =>
    set((state) => ({ layers: { ...state.layers, [id]: !state.layers[id] } })),
  setViewport: (viewport) => set({ viewport }),
  setSceneMode: (sceneMode) => set({ sceneMode }),
  setReducedPerformance: (reducedPerformance) => set({ reducedPerformance }),
  setShowArcs: (showArcs) => set({ showArcs }),
  selectEvent: (selectedEventId) => set({ selectedEventId }),
  setLiveEnabled: (liveEnabled) => set({ liveEnabled }),
  resetFilters: () =>
    set({
      timePreset: "7d",
      customStart: null,
      customEnd: null,
      domain: null,
      status: null,
      country: null,
      minConfidence: 0,
      search: "",
      includeSynthetic: true,
    }),
}));

/** Translate the current filter state into API query parameters. */
export function filtersToParams(state: GlobeState): QueryParams {
  const params: QueryParams = {
    domain: state.domain,
    status: state.status,
    country: state.country,
    search: state.search || null,
    include_synthetic: state.includeSynthetic,
  };

  if (state.minConfidence > 0) params.min_confidence = state.minConfidence;

  if (state.timePreset === "custom") {
    params.start_date = state.customStart;
    params.end_date = state.customEnd;
  } else {
    const preset = TIME_PRESETS.find((p) => p.id === state.timePreset);
    if (preset?.minutes) {
      params.start_date = new Date(Date.now() - preset.minutes * 60_000).toISOString();
    }
  }

  if (state.viewport) {
    params.min_lat = state.viewport.minLat;
    params.max_lat = state.viewport.maxLat;
    params.min_lon = state.viewport.minLon;
    params.max_lon = state.viewport.maxLon;
  }

  return params;
}
