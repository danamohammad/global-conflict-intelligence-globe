"use client";

import { useCallback, useEffect, useRef } from "react";

import { domainSymbol } from "@/lib/format";
import type { Cluster, MapEvent } from "@/lib/types";

import { useCesium } from "./useCesium";

interface Props {
  events: MapEvent[];
  clusters: Cluster[];
  showClusters: boolean;
  showUncertainty: boolean;
  sceneMode: "3D" | "2D";
  reducedPerformance: boolean;
  selectedEventId: string | null;
  onSelectEvent: (id: string | null) => void;
  onViewportChange: (viewport: {
    minLat: number;
    maxLat: number;
    minLon: number;
    maxLon: number;
    zoom: number;
  }) => void;
  flyTo?: { latitude: number; longitude: number; heightMetres?: number } | null;
}

/** Status colours, matched to the CZML palette the API emits. */
const STATUS_RGBA: Record<string, [number, number, number, number]> = {
  CONFIRMED: [80, 200, 120, 220],
  PROBABLE: [120, 180, 230, 220],
  DEVELOPING: [240, 190, 90, 220],
  UNCONFIRMED: [180, 180, 190, 200],
  DISPUTED: [235, 130, 60, 220],
  RETRACTED: [200, 70, 70, 200],
};

/**
 * Approximate a zoom level from camera height so the server can pick a
 * clustering grid. Cesium has no discrete zoom levels; this maps altitude onto
 * the 0-8 buckets the /geo/clusters endpoint understands.
 */
function heightToZoom(heightMetres: number): number {
  if (heightMetres > 15_000_000) return 0;
  if (heightMetres > 8_000_000) return 1;
  if (heightMetres > 4_000_000) return 2;
  if (heightMetres > 2_000_000) return 3;
  if (heightMetres > 1_000_000) return 4;
  if (heightMetres > 400_000) return 5;
  if (heightMetres > 150_000) return 6;
  if (heightMetres > 50_000) return 7;
  return 8;
}

export function CesiumGlobe({
  events,
  clusters,
  showClusters,
  showUncertainty,
  sceneMode,
  reducedPerformance,
  selectedEventId,
  onSelectEvent,
  onViewportChange,
  flyTo,
}: Props) {
  const loadState = useCesium();
  const containerRef = useRef<HTMLDivElement>(null);
  const viewerRef = useRef<any>(null);
  const eventSourceRef = useRef<any>(null);
  const clusterSourceRef = useRef<any>(null);
  const viewportCallbackRef = useRef(onViewportChange);
  const selectCallbackRef = useRef(onSelectEvent);

  viewportCallbackRef.current = onViewportChange;
  selectCallbackRef.current = onSelectEvent;

  const reportViewport = useCallback(() => {
    const viewer = viewerRef.current;
    const Cesium = window.Cesium;
    if (!viewer || !Cesium || viewer.isDestroyed?.()) return;

    const rectangle = viewer.camera.computeViewRectangle();
    const height = viewer.camera.positionCartographic?.height ?? 20_000_000;

    if (!rectangle) {
      // Camera sees space beyond the globe edge: treat as whole-world.
      viewportCallbackRef.current({
        minLat: -90,
        maxLat: 90,
        minLon: -180,
        maxLon: 180,
        zoom: heightToZoom(height),
      });
      return;
    }

    viewportCallbackRef.current({
      minLat: Cesium.Math.toDegrees(rectangle.south),
      maxLat: Cesium.Math.toDegrees(rectangle.north),
      minLon: Cesium.Math.toDegrees(rectangle.west),
      maxLon: Cesium.Math.toDegrees(rectangle.east),
      zoom: heightToZoom(height),
    });
  }, []);

  // --- Viewer lifecycle ---------------------------------------------------
  useEffect(() => {
    if (loadState !== "ready" || !containerRef.current || viewerRef.current) return;

    const Cesium = window.Cesium!;
    const ionToken = process.env.NEXT_PUBLIC_CESIUM_ION_TOKEN;

    // Without an Ion token, use OpenStreetMap imagery and the plain ellipsoid.
    // The globe must work with no credentials at all.
    let imageryProvider: any;
    if (ionToken) {
      Cesium.Ion.defaultAccessToken = ionToken;
      imageryProvider = undefined;
    } else {
      Cesium.Ion.defaultAccessToken = undefined as unknown as string;
      imageryProvider = new Cesium.OpenStreetMapImageryProvider({
        url: "https://tile.openstreetmap.org/",
        credit: new Cesium.Credit("© OpenStreetMap contributors", true),
      });
    }

    const viewer = new Cesium.Viewer(containerRef.current, {
      // We supply our own timeline, search and layer controls.
      animation: false,
      timeline: false,
      geocoder: false,
      homeButton: false,
      sceneModePicker: false,
      baseLayerPicker: false,
      navigationHelpButton: false,
      fullscreenButton: false,
      infoBox: false,
      selectionIndicator: false,
      ...(imageryProvider ? { imageryProvider } : {}),
      // Ellipsoid terrain by default: no token, and much lighter on a laptop.
      terrainProvider: new Cesium.EllipsoidTerrainProvider(),
      requestRenderMode: true,
      maximumRenderTimeChange: Infinity,
    });

    viewer.scene.globe.enableLighting = false;
    viewer.scene.fog.enabled = !reducedPerformance;
    viewer.scene.skyAtmosphere.show = !reducedPerformance;
    viewer.scene.globe.baseColor = Cesium.Color.fromCssColorString("#0b0f16");
    viewer.resolutionScale = reducedPerformance ? 0.6 : 1.0;

    eventSourceRef.current = new Cesium.CustomDataSource("events");
    clusterSourceRef.current = new Cesium.CustomDataSource("clusters");
    viewer.dataSources.add(eventSourceRef.current);
    viewer.dataSources.add(clusterSourceRef.current);

    // Selection: entity ids carry our event id, prefixed by kind.
    const handler = new Cesium.ScreenSpaceEventHandler(viewer.scene.canvas);
    handler.setInputAction((movement: any) => {
      const picked = viewer.scene.pick(movement.position);
      const id = picked?.id?.id as string | undefined;
      if (typeof id === "string" && id.startsWith("event:")) {
        selectCallbackRef.current(id.slice("event:".length));
      } else if (typeof id === "string" && id.startsWith("cluster:")) {
        // Zoom into a cluster rather than selecting it.
        const entity = picked.id;
        viewer.flyTo(entity, { duration: 1.0 });
      } else {
        selectCallbackRef.current(null);
      }
    }, Cesium.ScreenSpaceEventType.LEFT_CLICK);

    const removeMoveListener = viewer.camera.moveEnd.addEventListener(reportViewport);

    viewerRef.current = viewer;
    reportViewport();

    return () => {
      removeMoveListener();
      handler.destroy();
      if (!viewer.isDestroyed()) viewer.destroy();
      viewerRef.current = null;
      eventSourceRef.current = null;
      clusterSourceRef.current = null;
    };
    // reducedPerformance is applied on creation and in its own effect below.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadState, reportViewport]);

  // --- Scene mode ---------------------------------------------------------
  useEffect(() => {
    const viewer = viewerRef.current;
    const Cesium = window.Cesium;
    if (!viewer || !Cesium || viewer.isDestroyed()) return;
    if (sceneMode === "2D") viewer.scene.morphTo2D(1.0);
    else viewer.scene.morphTo3D(1.0);
  }, [sceneMode]);

  // --- Performance mode ---------------------------------------------------
  useEffect(() => {
    const viewer = viewerRef.current;
    if (!viewer || viewer.isDestroyed()) return;
    viewer.resolutionScale = reducedPerformance ? 0.6 : 1.0;
    viewer.scene.fog.enabled = !reducedPerformance;
    viewer.scene.skyAtmosphere.show = !reducedPerformance;
    viewer.scene.requestRender();
  }, [reducedPerformance]);

  // --- Event entities -----------------------------------------------------
  useEffect(() => {
    const viewer = viewerRef.current;
    const source = eventSourceRef.current;
    const Cesium = window.Cesium;
    if (!viewer || !source || !Cesium || viewer.isDestroyed()) return;

    source.entities.removeAll();

    for (const event of events) {
      const rgba = STATUS_RGBA[event.status] ?? STATUS_RGBA.UNCONFIRMED;
      const colour = Cesium.Color.fromBytes(...rgba);
      const selected = event.id === selectedEventId;

      const entity = source.entities.add({
        id: `event:${event.id}`,
        position: Cesium.Cartesian3.fromDegrees(event.lon, event.lat),
        point: {
          pixelSize: selected ? 16 : 10,
          color: colour,
          outlineColor: selected
            ? Cesium.Color.WHITE
            : Cesium.Color.fromBytes(255, 255, 255, 140),
          outlineWidth: selected ? 3 : 1,
          disableDepthTestDistance: Number.POSITIVE_INFINITY,
        },
        label: {
          // A symbol as well as colour, so status/domain survives colour blindness.
          text: domainSymbol(event.domain),
          font: "14px sans-serif",
          fillColor: Cesium.Color.WHITE,
          showBackground: false,
          pixelOffset: new Cesium.Cartesian2(0, -16),
          disableDepthTestDistance: Number.POSITIVE_INFINITY,
          // Only render symbols close in, or the globe becomes unreadable.
          distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0, 3_000_000),
        },
      });

      // The uncertainty circle is the honest part of the marker: it shows how
      // little we may know about where this happened.
      if (showUncertainty && event.accuracy_radius_m > 0) {
        entity.ellipse = {
          semiMajorAxis: event.accuracy_radius_m,
          semiMinorAxis: event.accuracy_radius_m,
          material: Cesium.Color.fromBytes(rgba[0], rgba[1], rgba[2], 30),
          outline: true,
          outlineColor: Cesium.Color.fromBytes(rgba[0], rgba[1], rgba[2], 110),
          height: 0,
        };
      }
    }

    viewer.scene.requestRender();
  }, [events, selectedEventId, showUncertainty]);

  // --- Cluster entities ---------------------------------------------------
  useEffect(() => {
    const viewer = viewerRef.current;
    const source = clusterSourceRef.current;
    const Cesium = window.Cesium;
    if (!viewer || !source || !Cesium || viewer.isDestroyed()) return;

    source.entities.removeAll();

    if (showClusters) {
      for (const cluster of clusters) {
        source.entities.add({
          id: `cluster:${cluster.latitude},${cluster.longitude}`,
          position: Cesium.Cartesian3.fromDegrees(cluster.longitude, cluster.latitude),
          point: {
            pixelSize: Math.min(18 + Math.log10(cluster.count + 1) * 14, 48),
            color: Cesium.Color.fromBytes(60, 110, 170, 200),
            outlineColor: Cesium.Color.WHITE,
            outlineWidth: 2,
            disableDepthTestDistance: Number.POSITIVE_INFINITY,
          },
          label: {
            text: String(cluster.count),
            font: "bold 13px sans-serif",
            fillColor: Cesium.Color.WHITE,
            verticalOrigin: Cesium.VerticalOrigin.CENTER,
            disableDepthTestDistance: Number.POSITIVE_INFINITY,
          },
          description: `${cluster.count} events · ${cluster.domains.join(", ")}`,
        });
      }
    }

    viewer.scene.requestRender();
  }, [clusters, showClusters]);

  // --- Fly to ------------------------------------------------------------
  useEffect(() => {
    const viewer = viewerRef.current;
    const Cesium = window.Cesium;
    if (!viewer || !Cesium || viewer.isDestroyed() || !flyTo) return;

    viewer.camera.flyTo({
      destination: Cesium.Cartesian3.fromDegrees(
        flyTo.longitude,
        flyTo.latitude,
        flyTo.heightMetres ?? 400_000
      ),
      duration: 1.5,
    });
  }, [flyTo]);

  if (loadState === "loading") {
    return (
      <div className="flex h-full items-center justify-center bg-surface" role="status">
        <p className="text-sm text-ink-muted">Loading 3D globe…</p>
      </div>
    );
  }

  if (loadState === "unsupported" || loadState === "failed") {
    // The caller renders the list fallback; this returns null so the two never
    // both claim the same space.
    return null;
  }

  return (
    <div
      ref={containerRef}
      className="h-full w-full"
      role="application"
      aria-label="Interactive 3D globe showing reported conflict events. A text list of the same events is available below."
    />
  );
}
