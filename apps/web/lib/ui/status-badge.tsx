/**
 * Shared plumbing for the per-domain status badges (documents, extraction
 * review, OCR, chunking, embeddings, retrieval evaluation, guidelines).
 *
 * Every domain maps its own DB-enforced status enum onto the existing
 * accessibility-audited 16-state palette (packages/ui/tokens/colors.ts) via
 * `labelOverride`. Only that mapping is domain knowledge; the lookup and the
 * `SemanticStatusBadge` render call are identical everywhere and live here.
 */
import { SemanticStatusBadge, type SemanticStateKey } from "@noor/ui";

export interface StatusDisplay {
  state: SemanticStateKey;
  label: string;
}

/** Renders an already-resolved display entry — for maps keyed by something other than a status. */
export function StatusDisplayBadge({ display, className }: { display: StatusDisplay; className?: string }) {
  return <SemanticStatusBadge state={display.state} labelOverride={display.label} className={className} />;
}

/** Builds a `{ status }` badge component from a status → display map. */
export function createStatusBadge<S extends string>(display: Record<S, StatusDisplay>) {
  return function StatusBadge({ status, className }: { status: S; className?: string }) {
    return <StatusDisplayBadge display={display[status]} className={className} />;
  };
}

/** Builds a `{ severity }` badge component from a severity → display map. */
export function createSeverityBadge<S extends string>(display: Record<S, StatusDisplay>) {
  return function SeverityBadge({ severity, className }: { severity: S; className?: string }) {
    return <StatusDisplayBadge display={display[severity]} className={className} />;
  };
}

/** Finding severity is a shared review vocabulary across extraction review, OCR, and chunking. */
export const FINDING_SEVERITY_DISPLAY: Record<"informational" | "minor" | "major" | "critical", StatusDisplay> = {
  informational: { state: "informational", label: "Informational" },
  minor: { state: "underReview", label: "Minor" },
  major: { state: "warning", label: "Major" },
  critical: { state: "critical", label: "Critical" },
};

/** Finding resolution status, likewise shared across the review pipelines. */
export const FINDING_STATUS_DISPLAY: Record<
  "open" | "acknowledged" | "resolved" | "accepted_risk" | "dismissed",
  StatusDisplay
> = {
  open: { state: "warning", label: "Open" },
  acknowledged: { state: "underReview", label: "Acknowledged" },
  resolved: { state: "verified", label: "Resolved" },
  accepted_risk: { state: "informational", label: "Risk Accepted" },
  dismissed: { state: "inactive", label: "Dismissed" },
};

/** Pipeline run status shared by chunking and OCR runs. */
export const PIPELINE_RUN_STATUS_DISPLAY: Record<
  "running" | "succeeded" | "failed" | "invalidated" | "reused",
  StatusDisplay
> = {
  running: { state: "processing", label: "Running" },
  succeeded: { state: "verified", label: "Succeeded" },
  failed: { state: "critical", label: "Failed" },
  invalidated: { state: "withdrawn", label: "Invalidated" },
  reused: { state: "informational", label: "Reused" },
};
