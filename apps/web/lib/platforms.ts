/**
 * Where this platform sits among the operator's other public work.
 *
 * The globe is served from its own origin (WebGL and a great deal of JavaScript) while
 * the API Bazaar's storefront ships no JavaScript at all and sits beside a live payment
 * system. They are presented as one body of work and run as two independent systems, so
 * a fault in one cannot reach the other.
 *
 * Mirrors src/lib/platforms.ts on dana-edu.pp.ua. Kept as a small duplicated constant
 * rather than a shared package: these are two separately deployed repositories, and a
 * build-time dependency between them would mean the globe could not be built without
 * the other checkout present.
 */

export const HUB_URL = "https://dana-edu.pp.ua";

export const SIBLING_PLATFORMS = [
  {
    key: "apis",
    shortName: "API Bazaar",
    name: "Dana API Bazaar",
    href: `${HUB_URL}/apis`,
    external: true,
  },
  {
    key: "intel",
    shortName: "Conflict Globe",
    name: "Global Conflict Intelligence Globe",
    href: "/",
    external: false,
  },
] as const;

export const OPERATOR = {
  name: "Dana Mohammad Khidhir",
  shortName: "Dana Khidhir",
  email: "danamohammadkhidhir@gmail.com",
  /** The overview page for this platform on the hub domain. */
  overviewUrl: `${HUB_URL}/intel`,
} as const;
