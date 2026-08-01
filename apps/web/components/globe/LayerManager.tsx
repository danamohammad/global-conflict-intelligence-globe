"use client";

import { useEffect, useState } from "react";

import { useLocale } from "@/lib/i18n";
import { LAYERS, useGlobeStore } from "@/lib/store";

export function LayerManager() {
  const { t } = useLocale();
  const store = useGlobeStore();
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.reducedMotion = String(reducedMotion);
  }, [reducedMotion]);

  return (
    <div className="space-y-4 p-4">
      <fieldset>
        <legend className="field-label">{t("layers.title")}</legend>
        <ul className="space-y-1.5">
          {LAYERS.map((layer) => (
            <li key={layer.id}>
              <label className="flex items-center gap-2 text-sm">
                <input
                  type="checkbox"
                  checked={store.layers[layer.id] ?? false}
                  onChange={() => store.toggleLayer(layer.id)}
                />
                <span>{layer.label}</span>
              </label>
            </li>
          ))}
        </ul>
      </fieldset>

      <fieldset>
        <legend className="field-label">Display</legend>
        <div className="space-y-2">
          <div className="flex gap-1" role="group" aria-label="Scene mode">
            {(["3D", "2D"] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                aria-pressed={store.sceneMode === mode}
                onClick={() => store.setSceneMode(mode)}
                className={`flex-1 rounded border px-2 py-1.5 text-xs ${
                  store.sceneMode === mode
                    ? "border-sky-500 bg-sky-500/20 text-ink"
                    : "border-surface-border text-ink-muted hover:text-ink"
                }`}
              >
                {mode === "3D" ? "3D globe" : "2D map"}
              </button>
            ))}
          </div>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={store.reducedPerformance}
              onChange={(event) => store.setReducedPerformance(event.target.checked)}
            />
            <span>Reduced-performance mode</span>
          </label>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={reducedMotion}
              onChange={(event) => setReducedMotion(event.target.checked)}
            />
            <span>Reduce motion</span>
          </label>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={store.showArcs}
              onChange={(event) => store.setShowArcs(event.target.checked)}
            />
            <span>Show origin-to-impact arcs</span>
          </label>
          <p className="text-xs text-ink-muted">
            Arcs show a <em>reported</em> origin-to-impact relationship between two published
            locations. They are not measured flight paths and no trajectory is calculated.
          </p>
        </div>
      </fieldset>
    </div>
  );
}
