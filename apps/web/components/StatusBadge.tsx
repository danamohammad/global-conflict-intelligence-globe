import { STATUS_CLASSES, STATUS_DESCRIPTIONS, STATUS_LABELS } from "@/lib/format";
import type { EventStatus } from "@/lib/types";

/**
 * Status indicator.
 *
 * The glyph is decorative; the text label is the actual signal. This is
 * deliberate: colour alone must never carry meaning, for accessibility and
 * because "green means true" is exactly the misreading to avoid.
 */
const STATUS_GLYPHS: Record<EventStatus, string> = {
  DRAFT: "○",
  UNCONFIRMED: "◌",
  DEVELOPING: "◐",
  PROBABLE: "◑",
  CONFIRMED: "●",
  DISPUTED: "◭",
  RETRACTED: "⊘",
  ARCHIVED: "▣",
};

export function StatusBadge({
  status,
  size = "sm",
}: {
  status: EventStatus;
  size?: "sm" | "md";
}) {
  return (
    <span
      className={`badge ${STATUS_CLASSES[status]} ${size === "md" ? "px-3 py-1 text-sm" : ""}`}
      title={STATUS_DESCRIPTIONS[status]}
    >
      <span aria-hidden="true">{STATUS_GLYPHS[status]}</span>
      <span>{STATUS_LABELS[status]}</span>
    </span>
  );
}

export function SyntheticBadge() {
  return (
    <span className="badge border-fuchsia-500/60 bg-fuchsia-500/20 text-fuchsia-200">
      <span aria-hidden="true">⚗</span>
      <span>SYNTHETIC</span>
    </span>
  );
}
