import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ConfidenceMeter } from "@/components/ConfidenceMeter";
import { StatusBadge, SyntheticBadge } from "@/components/StatusBadge";

describe("StatusBadge", () => {
  it("renders a text label, not colour alone", () => {
    render(<StatusBadge status="CONFIRMED" />);
    expect(screen.getByText("Corroborated")).toBeInTheDocument();
  });

  it("does not present an unconfirmed event as confirmed", () => {
    render(<StatusBadge status="UNCONFIRMED" />);
    expect(screen.getByText(/unconfirmed/i)).toBeInTheDocument();
  });

  it("labels retracted events explicitly", () => {
    render(<StatusBadge status="RETRACTED" />);
    expect(screen.getByText("Retracted")).toBeInTheDocument();
  });
});

describe("SyntheticBadge", () => {
  it("marks synthetic fixtures unmistakably", () => {
    render(<SyntheticBadge />);
    expect(screen.getByText("SYNTHETIC")).toBeInTheDocument();
  });
});

describe("ConfidenceMeter", () => {
  it("exposes the score to assistive technology as a meter", () => {
    render(<ConfidenceMeter score={72} />);
    const meter = screen.getByRole("meter");
    expect(meter).toHaveAttribute("aria-valuenow", "72");
    expect(meter).toHaveAttribute("aria-valuemax", "100");
  });

  it("shows the numeric score and its band", () => {
    render(<ConfidenceMeter score={72} />);
    expect(screen.getByText("72/100")).toBeInTheDocument();
    expect(screen.getByText(/moderate corroboration/i)).toBeInTheDocument();
  });

  it("reports independent source families rather than raw article count", () => {
    render(
      <ConfidenceMeter
        score={60}
        breakdown={{
          source_independence: { total_reports: 8, independent_family_count: 2 },
        }}
      />
    );
    expect(screen.getByText(/2 independent source families/i)).toBeInTheDocument();
    expect(screen.getByText(/from 8 reports/i)).toBeInTheDocument();
  });

  it("offers the score explanation when a breakdown is present", () => {
    render(
      <ConfidenceMeter
        score={55}
        breakdown={{ explanation: ["Source diversity: 40/100"], penalties: [] }}
      />
    );
    expect(screen.getByRole("button", { name: /how this score was calculated/i })).toBeInTheDocument();
  });
});
