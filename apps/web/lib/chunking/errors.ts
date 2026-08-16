/**
 * Typed error surface for chunking RPC calls — see
 * apps/web/lib/errors/postgrest.ts for the shared class shape, matching,
 * and the common permission-denied/not-found/invalid-value/unknown cases.
 */
import {
  DomainError,
  INVALID_VALUE_RULE,
  NOT_FOUND_RULE,
  PERMISSION_DENIED_RULE,
  createErrorMapper,
  extendRule,
  type ErrorRule,
} from "@/lib/errors/postgrest";

export class ChunkingReviewError extends DomainError {
  constructor(message: string, code = "chunking_error") {
    super("ChunkingReviewError", message, code);
  }
}

const RULES: readonly ErrorRule[] = [
  extendRule(PERMISSION_DENIED_RULE, [
    "cannot review its own chunking output",
    "assigned to a different reviewer",
    "only the assigned reviewer",
  ]),
  {
    code: "not_eligible",
    message: "This document is not currently eligible for chunking.",
    messageIncludes: ["not chunking-eligible", "is not registered"],
  },
  {
    code: "no_extraction_run",
    message: "No succeeded extraction run exists for this document yet.",
    messageIncludes: ["no succeeded extraction run exists"],
  },
  {
    code: "run_not_succeeded",
    message: "A chunk review can only be opened once chunking has succeeded.",
    messageIncludes: ["chunking review can only be created for a succeeded run"],
  },
  {
    code: "not_active",
    message: "Only an active chunking review round can be reassigned.",
    messageIncludes: ["can only be (re)assigned"],
  },
  {
    code: "reviewer_lacks_permission",
    message: "That person does not hold chunking review permission in this organization.",
    messageIncludes: ["does not hold chunking review permission"],
  },
  {
    code: "already_assigned",
    message: "This chunking review round is already assigned.",
    messageIncludes: ["already assigned"],
  },
  {
    code: "not_claimable",
    message: "Only an active chunking review round can be claimed.",
    messageIncludes: ["only a pending_review round can be self-claimed"],
  },
  {
    code: "already_started",
    message: "This chunking review has already been started.",
    messageIncludes: ["can only be started from pending_review"],
  },
  {
    code: "not_in_review",
    message: "This chunking review round is not currently active.",
    messageIncludes: [
      "can only be marked while the review is in_review",
      "findings can only be created while the review is in_review",
    ],
  },
  {
    code: "chunk_mismatch",
    message: "That chunk does not belong to this review.",
    messageIncludesAll: ["chunk index", "not found"],
  },
  extendRule(INVALID_VALUE_RULE, [
    "invalid chunk review status",
    "invalid finding status",
    "invalid target chunking review status",
  ]),
  {
    code: "chunks_not_reviewed",
    message: "Every chunk must be marked reviewed before a decision can be submitted.",
    messageIncludes: ["every chunk must be marked reviewed"],
  },
  {
    code: "open_findings_block_accept",
    message: "Accepted requires resolving all open critical and major findings first.",
    messageIncludes: ["accepted requires zero open critical or major"],
  },
  {
    code: "open_critical_findings_block_accept",
    message: "Accepted with warnings requires resolving all open critical findings first.",
    messageIncludes: ["accepted_with_warnings requires zero open critical"],
  },
  {
    code: "warning_summary_required",
    message: "A warning summary is required for accepted with warnings.",
    messageIncludes: ["accepted_with_warnings requires a warning_summary"],
  },
  {
    code: "rechunk_finding_required",
    message: "Rechunk required needs at least one supporting finding.",
    messageIncludes: ["rechunk_required requires at least one supporting finding"],
  },
  {
    code: "rejected_finding_required",
    message: "Rejected requires at least one major or critical finding.",
    messageIncludes: ["rejected requires at least one major or critical finding"],
  },
  {
    code: "decision_reason_required",
    message: "A reason is required for this decision.",
    messageIncludes: ["requires a decision_reason"],
  },
  {
    code: "not_ready_to_submit",
    message: "This chunking review is not ready to be submitted.",
    messageIncludes: ["can only be submitted from in_review"],
  },
  {
    code: "immutable",
    message: "This chunking review record cannot be changed.",
    messageIncludes: ["is already terminal", "immutable", "cannot be modified", "cannot be deleted"],
  },
  {
    code: "not_reopenable",
    message: "Only a submitted chunking decision can be reopened.",
    messageIncludes: ["only a submitted, non-invalidated chunking decision can be reopened"],
  },
  {
    code: "not_invalidatable",
    message: "Only a succeeded chunking run can be invalidated.",
    messageIncludes: ["only a succeeded or reused chunking run can be invalidated"],
  },
  {
    code: "reason_required",
    message: "A reason is required.",
    messageIncludes: ["requires a reason"],
  },
  NOT_FOUND_RULE,
];

export const toChunkingReviewError = createErrorMapper((message, code) => new ChunkingReviewError(message, code), RULES);
