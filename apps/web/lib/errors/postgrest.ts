/**
 * Shared foundation for every domain's PostgREST/Postgres error mapping
 * (guidelines, documents, extraction review, OCR, chunking, retrieval
 * evaluation, embeddings). Each domain used to repeat the same class
 * shape, the same `PostgrestErrorLike` interface, and the same
 * permission-denied/not-found/unknown fallback chain; those live here once
 * and every domain now only declares what is genuinely domain-specific.
 *
 * The database always remains the authoritative source of these rules —
 * this layer only makes a failure legible to a caller, and never leaks raw
 * SQL error text (which can include internal identifiers) beyond what the
 * declared rules produce.
 */

export interface PostgrestErrorLike {
  code?: string;
  message?: string;
}

export class DomainError extends Error {
  readonly code: string;

  constructor(name: string, message: string, code: string) {
    super(message);
    this.name = name;
    this.code = code;
  }
}

/**
 * One mapping rule: when the raw Postgres error matches, the caller's error
 * is produced with `code` and the safe `message`. A rule matches when the
 * error's SQLSTATE is one of `sqlStates`, when the raw message contains any
 * of `messageIncludes`, or when it contains all of `messageIncludesAll`.
 */
export interface ErrorRule {
  code: string;
  message: string;
  sqlStates?: readonly string[];
  messageIncludes?: readonly string[];
  /** Matches only when the raw message contains every listed fragment. */
  messageIncludesAll?: readonly string[];
}

export const PERMISSION_DENIED_RULE: ErrorRule = {
  code: "permission_denied",
  message: "You do not have permission to perform this action.",
  sqlStates: ["42501"],
  messageIncludes: ["permission denied"],
};

export const NOT_FOUND_RULE: ErrorRule = {
  code: "not_found",
  message: "The requested item could not be found.",
  messageIncludes: ["not found"],
};

/** SQLSTATE 23514 — check_violation. */
export const CHECK_VIOLATION_SQLSTATE = "23514";

/**
 * Only matches the raw check-constraint text; domains that also treat a bare
 * SQLSTATE 23514 as an invalid value opt in via
 * `withSqlStates(INVALID_VALUE_RULE, [CHECK_VIOLATION_SQLSTATE])`.
 */
export const INVALID_VALUE_RULE: ErrorRule = {
  code: "invalid_value",
  message: "One of the provided values is not valid.",
  messageIncludes: ["violates check constraint"],
};

export const UNKNOWN_ERROR_MESSAGE = "The action could not be completed. Please try again.";

/**
 * A shared rule plus the domain-specific raw fragments that mean the same
 * thing in that domain (e.g. a domain's own way of saying "permission
 * denied"), keeping the shared code/message single-sourced.
 */
export function extendRule(rule: ErrorRule, messageIncludes: readonly string[]): ErrorRule {
  return { ...rule, messageIncludes: [...(rule.messageIncludes ?? []), ...messageIncludes] };
}

/** A shared rule that additionally matches the given SQLSTATEs. */
export function withSqlStates(rule: ErrorRule, sqlStates: readonly string[]): ErrorRule {
  return { ...rule, sqlStates: [...(rule.sqlStates ?? []), ...sqlStates] };
}

function matches(rule: ErrorRule, error: PostgrestErrorLike, raw: string): boolean {
  if (rule.sqlStates?.some((state) => error.code === state)) return true;
  if (rule.messageIncludes?.some((fragment) => raw.includes(fragment))) return true;
  const all = rule.messageIncludesAll;
  return all !== undefined && all.length > 0 && all.every((fragment) => raw.includes(fragment));
}

/**
 * Builds a domain's `to<Domain>Error` mapper from an ordered rule list.
 * Rules are evaluated in order — the first match wins — so a domain can
 * place a specific rule ahead of a broader one exactly as the hand-written
 * `if` chains did. Anything unmatched becomes the generic `unknown` error,
 * never the raw database message.
 */
export function createErrorMapper<E extends DomainError>(
  construct: (message: string, code: string) => E,
  rules: readonly ErrorRule[]
): (error: PostgrestErrorLike) => E {
  return (error: PostgrestErrorLike): E => {
    const raw = error.message ?? "";
    for (const rule of rules) {
      if (matches(rule, error, raw)) return construct(rule.message, rule.code);
    }
    return construct(UNKNOWN_ERROR_MESSAGE, "unknown");
  };
}
