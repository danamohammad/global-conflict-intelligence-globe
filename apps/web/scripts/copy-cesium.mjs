/**
 * Copy the prebuilt CesiumJS distribution into public/cesium.
 *
 * Cesium ships its own workers, web assembly and asset files that must be
 * served from a real URL at runtime (window.CESIUM_BASE_URL). Copying the
 * prebuilt bundle and loading it with a plain <script> tag avoids bundling
 * Cesium through webpack entirely, which is the most common source of broken
 * Cesium + Next.js builds.
 *
 * Runs automatically before `npm run dev` and `npm run build`.
 */
import { cp, mkdir, rm, stat } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const appRoot = join(here, "..");
const source = join(appRoot, "node_modules", "cesium", "Build", "Cesium");
const destination = join(appRoot, "public", "cesium");

async function exists(path) {
  try {
    await stat(path);
    return true;
  } catch {
    return false;
  }
}

if (!(await exists(source))) {
  console.error(
    "[copy-cesium] node_modules/cesium/Build/Cesium not found. Run `npm install` first."
  );
  process.exit(1);
}

// Remove first so a Cesium version bump cannot leave stale assets behind.
await rm(destination, { recursive: true, force: true });
await mkdir(dirname(destination), { recursive: true });
await cp(source, destination, { recursive: true });

console.log(`[copy-cesium] Copied CesiumJS assets to ${destination}`);
