/**
 * Typed error surface for embedding RPC calls (migration 0016, ADR 0016) —
 * see apps/web/lib/errors/postgrest.ts for the shared class shape,
 * matching, and the common permission-denied/not-found/unknown cases.
 */
import {
  DomainError,
  NOT_FOUND_RULE,
  PERMISSION_DENIED_RULE,
  createErrorMapper,
  extendRule,
  type ErrorRule,
} from "@/lib/errors/postgrest";

export class EmbeddingError extends DomainError {
  constructor(message: string, code = "embedding_error") {
    super("EmbeddingError", message, code);
  }
}

const RULES: readonly ErrorRule[] = [
  extendRule(PERMISSION_DENIED_RULE, ["authentication required"]),
  {
    code: "embedding_input_not_ready",
    message: "This document does not have a succeeded, accepted chunking run yet — it is not ready for embedding.",
    messageIncludes: ["embedding_input_not_ready"],
  },
  {
    code: "embedding_configuration_not_approved",
    message: "No approved embedding configuration exists. Contact an administrator.",
    messageIncludes: ["embedding_configuration_not_approved"],
  },
  {
    code: "reason_required",
    message: "A reason is required.",
    messageIncludes: ["cancelling an embedding run requires a reason", "requires a reason"],
  },
  {
    code: "not_cancellable",
    message: "Only a created, queued, or processing embedding run can be cancelled.",
    messageIncludes: ["only a created, queued, or processing embedding run can be cancelled"],
  },
  {
    code: "immutable",
    message: "This record cannot be changed.",
    messageIncludes: ["is already terminal", "is immutable once succeeded", "cannot be modified"],
  },
  {
    code: "invalidation_reason_required",
    message: "Invalidating this record requires a reason.",
    messageIncludes: ["invalidating an embedding run requires", "invalidating a chunk embedding requires"],
  },
  {
    code: "vector_checksum_conflict",
    message:
      "A conflicting vector was recorded for this identity — this record cannot be trusted and must be re-generated.",
    messageIncludes: ["embedding_vector_checksum_failed"],
  },
  {
    code: "vector_empty",
    message: "No vector was produced for this item.",
    messageIncludes: ["embedding_vector_empty"],
  },
  {
    code: "vector_dimension_mismatch",
    message: "The produced vector does not match the approved configuration's dimension.",
    messageIncludes: ["embedding_dimension_mismatch"],
  },
  {
    code: "embedding_coverage_incomplete",
    message: "Not every chunk in this run has a succeeded embedding yet.",
    messageIncludes: ["embedding_coverage_incomplete"],
  },
  NOT_FOUND_RULE,
];

export const toEmbeddingError = createErrorMapper((message, code) => new EmbeddingError(message, code), RULES);
