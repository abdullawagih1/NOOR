/**
 * Typed error surface for extraction-review RPC calls — see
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

export class ExtractionReviewError extends DomainError {
  constructor(message: string, code = "extraction_review_error") {
    super("ExtractionReviewError", message, code);
  }
}

const RULES: readonly ErrorRule[] = [
  extendRule(PERMISSION_DENIED_RULE, [
    "cannot review its own extraction",
    "assigned to a different reviewer",
    "only the assigned reviewer",
  ]),
  {
    code: "not_succeeded",
    message: "A review can only be opened once extraction has succeeded.",
    messageIncludes: ["can only be opened for a succeeded extraction run"],
  },
  {
    code: "reviewer_lacks_permission",
    message: "That person does not hold reviewer permission in this organization.",
    messageIncludes: ["does not hold review permission"],
  },
  {
    code: "already_assigned",
    message: "This review round is already assigned.",
    messageIncludes: ["already assigned"],
  },
  {
    code: "not_active",
    message: "Only an active review round can be reassigned.",
    messageIncludes: ["can only be (re)assigned"],
  },
  {
    code: "already_started",
    message: "This review has already been started.",
    messageIncludes: ["can only be started from pending_review"],
  },
  {
    code: "not_in_review",
    message: "This review round is not currently active.",
    messageIncludes: [
      "can only be reviewed while the round is in_review",
      "can only be created while the round is in_review",
      "can only be updated while the review round is in_review",
    ],
  },
  {
    code: "page_mismatch",
    message: "That page does not belong to this extraction run.",
    messageIncludes: ["does not belong to this review"],
  },
  extendRule(INVALID_VALUE_RULE, ['"other" finding']),
  {
    code: "resolution_note_required",
    message: "Dismissing or accepting the risk of a major or critical finding requires a reason.",
    messageIncludes: ["requires a resolution note"],
  },
  {
    code: "pages_not_reviewed",
    message: "Every page must be marked reviewed before a decision can be submitted.",
    messageIncludes: ["every page must be marked reviewed"],
  },
  {
    code: "open_findings_block_accept",
    message: "Accepted requires resolving all open critical and major findings first.",
    messageIncludes: ["accepted requires zero open"],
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
    code: "ocr_finding_required",
    message:
      "OCR required needs at least one supporting finding (image-only, suspected scanned, missing, or partial text).",
    messageIncludes: ["ocr_required requires at least one supporting finding"],
  },
  {
    code: "reprocessing_finding_required",
    message: "Reprocessing required needs at least one supporting finding.",
    messageIncludes: ["reprocessing_required requires at least one supporting finding"],
  },
  {
    code: "decision_reason_required",
    message: "A reason is required for this decision.",
    messageIncludes: ["requires a decision_reason"],
  },
  {
    code: "rejected_finding_required",
    message: "Rejected requires at least one major or critical finding.",
    messageIncludes: ["rejected requires at least one major or critical finding"],
  },
  {
    code: "not_ready_to_submit",
    message: "This review is not ready to be submitted.",
    messageIncludes: ["can only be submitted from in_review"],
  },
  {
    code: "run_not_succeeded",
    message: "The underlying extraction is no longer in a succeeded state.",
    messageIncludes: ["no longer succeeded"],
  },
  {
    code: "immutable",
    message: "This review record cannot be changed.",
    messageIncludes: ["immutable", "illegal extraction review transition", "append-only"],
  },
  {
    code: "not_reopenable",
    message: "Only a submitted decision can be reopened.",
    messageIncludes: ["only a submitted, non-invalidated decision can be reopened"],
  },
  {
    code: "not_invalidatable",
    message: "Only an accepted review can be invalidated.",
    messageIncludes: ["only an accepted or accepted_with_warnings review can be invalidated"],
  },
  {
    code: "reason_required",
    message: "A reason is required.",
    messageIncludes: ["requires a reason"],
  },
  NOT_FOUND_RULE,
];

export const toExtractionReviewError = createErrorMapper(
  (message, code) => new ExtractionReviewError(message, code),
  RULES
);
