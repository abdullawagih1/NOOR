/**
 * Typed error surface for the document-intake flow — see
 * apps/web/lib/errors/postgrest.ts for the shared class shape, matching,
 * and the common permission-denied/not-found/invalid-value/unknown cases.
 */
import {
  CHECK_VIOLATION_SQLSTATE,
  DomainError,
  INVALID_VALUE_RULE,
  NOT_FOUND_RULE,
  PERMISSION_DENIED_RULE,
  createErrorMapper,
  withSqlStates,
  type ErrorRule,
} from "@/lib/errors/postgrest";

export class DocumentIntakeError extends DomainError {
  constructor(message: string, code = "document_intake_error") {
    super("DocumentIntakeError", message, code);
  }
}

const RULES: readonly ErrorRule[] = [
  PERMISSION_DENIED_RULE,
  {
    code: "not_eligible",
    message: "This guideline version cannot receive a new source document in its current status.",
    messageIncludes: ["not eligible for a new source document upload"],
  },
  {
    code: "already_has_primary",
    message: "This guideline version already has a source document on file.",
    messageIncludes: ["already has an active primary source document"],
  },
  {
    code: "unsupported_file_type",
    message: "Only PDF files are supported.",
    messageIncludes: ["only application/pdf"],
  },
  {
    code: "invalid_size",
    message: "The file size is outside the allowed range.",
    messageIncludes: ["expected_size_bytes must be"],
  },
  {
    code: "session_expired",
    message: "This upload session has expired. Start a new upload.",
    messageIncludes: ["upload session expired"],
  },
  {
    code: "not_cancellable",
    message: "This upload can no longer be cancelled.",
    messageIncludes: ["session can be cancelled"],
  },
  {
    code: "job_not_cancellable",
    message: "This job can no longer be cancelled.",
    messageIncludes: ["only a queued job can be cancelled"],
  },
  {
    code: "immutable",
    message: "A verified source document cannot be replaced. Create a new guideline version instead.",
    messageIncludes: ["file identity cannot be changed"],
  },
  NOT_FOUND_RULE,
  withSqlStates(INVALID_VALUE_RULE, [CHECK_VIOLATION_SQLSTATE]),
];

export const toDocumentIntakeError = createErrorMapper((message, code) => new DocumentIntakeError(message, code), RULES);
