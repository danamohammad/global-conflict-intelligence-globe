import { describe, expect, it } from "vitest";

import {
  STATUS_DESCRIPTIONS,
  STATUS_LABELS,
  confidenceBand,
  domainSymbol,
  formatAccuracy,
  formatUtc,
  geolocationLabel,
} from "@/lib/format";
import { EventSchema } from "@/lib/types";

describe("accuracy formatting", () => {
  it("never implies precision when no radius is recorded", () => {
    expect(formatAccuracy(0)).toBe("Accuracy not recorded");
  });

  it("shows metres below a kilometre", () => {
    expect(formatAccuracy(500)).toBe("±500 m");
  });

  it("shows kilometres above a kilometre", () => {
    expect(formatAccuracy(250_000)).toBe("±250 km");
  });
});

describe("geolocation labels", () => {
  it("explains that a country centroid is not a specific location", () => {
    expect(geolocationLabel("country_centroid")).toMatch(/not a specific location/i);
  });

  it("falls back to a no-location message when the method is missing", () => {
    expect(geolocationLabel(null)).toBe("No location established");
  });
});

describe("status vocabulary", () => {
  it("has a label and a description for every status", () => {
    for (const status of Object.keys(STATUS_LABELS)) {
      expect(STATUS_LABELS[status as keyof typeof STATUS_LABELS]).toBeTruthy();
      expect(STATUS_DESCRIPTIONS[status as keyof typeof STATUS_DESCRIPTIONS]).toBeTruthy();
    }
  });

  it("does not describe UNCONFIRMED as confirmed", () => {
    expect(STATUS_LABELS.UNCONFIRMED.toLowerCase()).toContain("unconfirmed");
  });

  it("keeps retracted events visible by policy", () => {
    expect(STATUS_DESCRIPTIONS.RETRACTED).toMatch(/kept visible/i);
  });
});

describe("confidence bands", () => {
  it("never claims certainty at the top of the scale", () => {
    expect(confidenceBand(100).toLowerCase()).not.toContain("certain");
    expect(confidenceBand(100)).toBe("Strong corroboration");
  });

  it("degrades wording as the score falls", () => {
    expect(confidenceBand(10)).toBe("Minimal corroboration");
    expect(confidenceBand(50)).toBe("Limited corroboration");
  });
});

describe("domain symbols", () => {
  it("provides a distinct symbol so colour is never the only cue", () => {
    expect(domainSymbol("airstrike")).not.toBe(domainSymbol("naval_incident"));
  });

  it("falls back for an unknown domain", () => {
    expect(domainSymbol("something_new")).toBe(domainSymbol("unclassified"));
  });
});

describe("time formatting", () => {
  it("marks UTC explicitly", () => {
    expect(formatUtc("2026-07-31T08:00:00Z")).toBe("2026-07-31 08:00 UTC");
  });

  it("handles a missing timestamp", () => {
    expect(formatUtc(null)).toBe("Unknown");
  });
});

describe("event validation", () => {
  const valid = {
    id: "e1",
    title: "Reported explosion",
    summary: "A summary",
    domain: "shelling",
    status: "UNCONFIRMED",
    confidence_score: 40,
    confidence_breakdown: {},
    event_time: "2026-07-31T08:00:00Z",
    created_at: "2026-07-31T08:05:00Z",
    updated_at: "2026-07-31T08:05:00Z",
    latitude: 49.99,
    longitude: 36.23,
    accuracy_radius_m: 10000,
    geolocation_method: "gazetteer_city",
    sensitivity_level: "STANDARD",
    is_synthetic: false,
    is_published: true,
  };

  it("accepts a well-formed event", () => {
    expect(() => EventSchema.parse(valid)).not.toThrow();
  });

  it("rejects an event with an unknown status rather than rendering it", () => {
    expect(() => EventSchema.parse({ ...valid, status: "TOTALLY_FINE" })).toThrow();
  });

  it("rejects an event with no accuracy radius field", () => {
    const { accuracy_radius_m, ...withoutRadius } = valid;
    expect(() => EventSchema.parse(withoutRadius)).toThrow();
  });

  it("allows an event with no established location", () => {
    const parsed = EventSchema.parse({
      ...valid,
      latitude: null,
      longitude: null,
      geolocation_method: "none",
    });
    expect(parsed.latitude).toBeNull();
  });
});
