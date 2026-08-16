/**
 * Typed error surface for the guideline registry application layer.
 * Wraps PostgREST/Postgres error shapes (returned by supabase.rpc calls)
 * into a stable, safe-to-display message — never leaks raw SQL error text
 * (which can include internal identifiers) to the client beyond what these
 * known cases produce. The database is always the authoritative source of
 * these rules (migration 0005) — the rules below only make the failure
 * legible to a caller.
 *
 * Class shape, matching, and the shared permission-denied/not-found/
 * invalid-value/unknown cases live in apps/web/lib/errors/postgrest.ts.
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

export class GuidelineRegistryError extends DomainError {
  constructor(message: string, code = "guideline_registry_error") {
    super("GuidelineRegistryError", message, code);
  }
}

const RULES: readonly ErrorRule[] = [
  PERMISSION_DENIED_RULE,
  {
    code: "duplicate",
    message: "That code or label is already in use.",
    sqlStates: ["23505"],
    messageIncludes: ["duplicate key"],
  },
  {
    code: "illegal_transition",
    message: "That status change is not allowed from the current state.",
    messageIncludes: ["illegal lifecycle transition"],
  },
  {
    code: "review_required",
    message: "This version needs a review recommending approval before it can be approved.",
    messageIncludes: ["approval requires at least one review"],
  },
  {
    code: "self_action_blocked",
    message: "You cannot review or approve a version you authored.",
    messageIncludes: ["self-approval is not permitted", "cannot be reviewed by its own creator"],
  },
  {
    code: "reason_required",
    message: "A reason is required for this action.",
    messageIncludes: ["reason is required", "withdrawal reason is required"],
  },
  NOT_FOUND_RULE,
  withSqlStates(INVALID_VALUE_RULE, [CHECK_VIOLATION_SQLSTATE]),
];

export const toGuidelineRegistryError = createErrorMapper(
  (message, code) => new GuidelineRegistryError(message, code),
  RULES
);
