"use client";

import { useEffect, useState } from "react";

/**
 * Load CesiumJS from the static copy in /public/cesium.
 *
 * Loading the prebuilt distribution with a script tag rather than bundling it
 * keeps Cesium's workers and WASM assets working under Next.js without any
 * webpack configuration, and lets the page render (and degrade gracefully)
 * while the fairly large library downloads.
 */

declare global {
  interface Window {
    Cesium?: typeof import("cesium");
    CESIUM_BASE_URL?: string;
  }
}

export type CesiumLoadState = "loading" | "ready" | "unsupported" | "failed";

const CESIUM_SCRIPT_ID = "cesium-js";
const CESIUM_CSS_ID = "cesium-css";

/** Feature-detect WebGL before touching Cesium: it throws hard without it. */
export function detectWebGL(): boolean {
  if (typeof document === "undefined") return false;
  try {
    const canvas = document.createElement("canvas");
    const context =
      canvas.getContext("webgl2") ??
      canvas.getContext("webgl") ??
      canvas.getContext("experimental-webgl");
    return Boolean(context);
  } catch {
    return false;
  }
}

function loadStylesheet() {
  if (document.getElementById(CESIUM_CSS_ID)) return;
  const link = document.createElement("link");
  link.id = CESIUM_CSS_ID;
  link.rel = "stylesheet";
  link.href = "/cesium/Widgets/widgets.css";
  document.head.appendChild(link);
}

function loadScript(): Promise<void> {
  return new Promise((resolve, reject) => {
    if (window.Cesium) {
      resolve();
      return;
    }

    const existing = document.getElementById(CESIUM_SCRIPT_ID) as HTMLScriptElement | null;
    if (existing) {
      existing.addEventListener("load", () => resolve());
      existing.addEventListener("error", () => reject(new Error("Cesium failed to load")));
      return;
    }

    // Cesium reads this to find its workers and assets.
    window.CESIUM_BASE_URL = "/cesium";

    const script = document.createElement("script");
    script.id = CESIUM_SCRIPT_ID;
    script.src = "/cesium/Cesium.js";
    script.async = true;
    script.onload = () => resolve();
    script.onerror = () => reject(new Error("Cesium failed to load"));
    document.head.appendChild(script);
  });
}

export function useCesium() {
  const [state, setState] = useState<CesiumLoadState>("loading");

  useEffect(() => {
    let cancelled = false;

    if (!detectWebGL()) {
      setState("unsupported");
      return;
    }

    loadStylesheet();
    loadScript()
      .then(() => {
        if (cancelled) return;
        setState(window.Cesium ? "ready" : "failed");
      })
      .catch(() => {
        if (!cancelled) setState("failed");
      });

    return () => {
      cancelled = true;
    };
  }, []);

  return state;
}
