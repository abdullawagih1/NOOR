/**
 * Typed error surface for OCR RPC calls — see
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

export class OcrReviewError extends DomainError {
  constructor(message: string, code = "ocr_error") {
    super("OcrReviewError", message, code);
  }
}

const RULES: readonly ErrorRule[] = [
  extendRule(PERMISSION_DENIED_RULE, [
    "cannot review its own OCR output",
    "assigned to a different reviewer",
    "only the assigned reviewer",
    "or an authorized quality/admin override",
  ]),
  {
    code: "not_ocr_required",
    message: "An OCR request can only be created from an extraction review decided ocr_required.",
    messageIncludes: ["can only be created from an ocr_required extraction review"],
  },
  {
    code: "superseded",
    message: "This extraction review round has been superseded — a newer round exists.",
    messageIncludes: ["has been superseded by a later round", "has been superseded and is no longer eligible"],
  },
  {
    code: "run_not_succeeded",
    message: "The underlying extraction is no longer in a succeeded state.",
    messageIncludes: ["no longer succeeded"],
  },
  {
    code: "no_ocr_candidate_pages",
    message: "No pages were flagged for OCR in this extraction review.",
    messageIncludes: ["no pages were marked ocr_candidate"],
  },
  {
    code: "already_terminal",
    message: "This OCR request has already reached a final state and cannot be cancelled.",
    messageIncludesAll: ["already terminal", "cannot be cancelled"],
  },
  {
    code: "pages_not_terminal",
    message: "Every OCR page must finish processing before a review can be opened.",
    messageIncludes: ["must reach a terminal execution state before a review can be opened"],
  },
  {
    code: "not_active",
    message: "Only an active OCR review round can be reassigned.",
    messageIncludes: ["can only be (re)assigned"],
  },
  {
    code: "reviewer_lacks_permission",
    message: "That person does not hold OCR review permission in this organization.",
    messageIncludes: ["does not hold OCR review permission"],
  },
  {
    code: "already_assigned",
    message: "This OCR review round is already assigned.",
    messageIncludes: ["already assigned"],
  },
  {
    code: "not_claimable",
    message: "Only an active OCR review round can be claimed.",
    messageIncludes: ["can only be claimed"],
  },
  {
    code: "already_started",
    message: "This OCR review has already been started.",
    messageIncludes: ["can only be started from pending_review"],
  },
  {
    code: "not_in_review",
    message: "This OCR review round is not currently active.",
    messageIncludes: [
      "can only be reviewed while the round is in_review",
      "can only be created while the round is in_review",
      "can only be updated while the review round is in_review",
    ],
  },
  {
    code: "page_mismatch",
    message: "That page does not belong to this OCR request.",
    messageIncludes: ["is not part of this OCR request"],
  },
  extendRule(INVALID_VALUE_RULE, [
    "invalid OCR page review status",
    "invalid OCR finding status",
    "invalid target OCR review status",
  ]),
  {
    code: "resolution_note_required",
    message: "Dismissing or accepting the risk of a major or critical finding requires a reason.",
    messageIncludes: ["requires a resolution note"],
  },
  {
    code: "pages_not_reviewed",
    message: "Every OCR page must be marked reviewed before a decision can be submitted.",
    messageIncludes: ["every OCR page must be marked reviewed"],
  },
  {
    code: "pages_not_succeeded",
    message: "Accepted requires every requested OCR page to have succeeded.",
    messageIncludes: ["accepted requires every requested OCR page to have succeeded"],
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
    code: "reprocessing_finding_required",
    message: "Reprocessing required needs at least one supporting finding.",
    messageIncludes: ["reprocessing_required requires at least one supporting OCR finding"],
  },
  {
    code: "decision_reason_required",
    message: "A reason is required for this decision.",
    messageIncludes: ["requires a decision_reason"],
  },
  {
    code: "not_ready_to_submit",
    message: "This OCR review is not ready to be submitted.",
    messageIncludes: ["can only be submitted from in_review"],
  },
  {
    code: "immutable",
    message: "This OCR review record cannot be changed.",
    messageIncludes: [
      "immutable",
      "illegal OCR review transition",
      "frozen once the parent review round is submitted",
      "cannot be deleted",
    ],
  },
  {
    code: "not_reopenable",
    message: "Only a submitted OCR decision can be reopened.",
    messageIncludes: ["only a submitted, non-invalidated OCR decision can be reopened"],
  },
  {
    code: "not_invalidatable",
    message: "Only an accepted OCR review can be invalidated.",
    messageIncludes: ["only an accepted or accepted_with_warnings OCR review can be invalidated"],
  },
  {
    code: "reason_required",
    message: "A reason is required.",
    messageIncludes: ["requires a reason"],
  },
  NOT_FOUND_RULE,
];

export const toOcrReviewError = createErrorMapper((message, code) => new OcrReviewError(message, code), RULES);
