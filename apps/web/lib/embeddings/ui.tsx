import { createStatusBadge, type StatusDisplay } from "@/lib/ui/status-badge";
import type { DocumentEmbeddingRunStatus } from "@/lib/embeddings/queries";

const DOCUMENT_EMBEDDING_RUN_STATUS_DISPLAY: Record<DocumentEmbeddingRunStatus, StatusDisplay> = {
  created: { state: "informational", label: "Created" },
  queued: { state: "queued", label: "Queued" },
  processing: { state: "processing", label: "Processing" },
  succeeded: { state: "verified", label: "Succeeded" },
  succeeded_with_reuse: { state: "verified", label: "Succeeded (reused)" },
  failed: { state: "failed", label: "Failed" },
  // No dedicated "cancelled" semantic state exists — "inactive" is the
  // closest existing meaning, same convention as
  // RetrievalEvaluationRunStatusBadge.
  cancelled: { state: "inactive", label: "Cancelled" },
  invalidated: { state: "withdrawn", label: "Invalidated" },
  reused: { state: "informational", label: "Reused" },
};

export const DocumentEmbeddingRunStatusBadge = createStatusBadge(DOCUMENT_EMBEDDING_RUN_STATUS_DISPLAY);
