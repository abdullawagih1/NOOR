/**
 * Minimal, dependency-free server-side error logging.
 *
 * The web app deliberately never shows a raw error to a caller (the same
 * posture the Worker takes with `error_message_safe`): user-facing copy is
 * always a controlled, safe message. That only stays defensible if the
 * suppressed cause is still recorded somewhere — otherwise a
 * misconfiguration or an outage is indistinguishable from a legitimate
 * "not found"/"denied" outcome to whoever is on call.
 *
 * Emits one structured JSON line to stderr (Vercel/Docker both collect
 * that as-is). Never pass clinical content or credentials in `context`:
 * identifiers and status codes only.
 */
export type LogContext = Readonly<Record<string, string | number | boolean | null | undefined>>;

interface ErrorLike {
  name?: unknown;
  message?: unknown;
  code?: unknown;
  status?: unknown;
  details?: unknown;
  hint?: unknown;
}

function describeError(error: unknown): LogContext {
  if (typeof error !== "object" || error === null) {
    return { error_name: "NonError", error_message: String(error) };
  }
  const candidate = error as ErrorLike;
  return {
    error_name: typeof candidate.name === "string" ? candidate.name : "Error",
    error_message: typeof candidate.message === "string" ? candidate.message : undefined,
    error_code: typeof candidate.code === "string" || typeof candidate.code === "number" ? candidate.code : undefined,
    error_status: typeof candidate.status === "number" ? candidate.status : undefined,
    error_details: typeof candidate.details === "string" ? candidate.details : undefined,
    error_hint: typeof candidate.hint === "string" ? candidate.hint : undefined,
  };
}

export function logServerError(event: string, error: unknown, context: LogContext = {}): void {
  const record: Record<string, unknown> = {
    level: "error",
    event,
    ...context,
    ...describeError(error),
  };
  for (const key of Object.keys(record)) {
    if (record[key] === undefined) delete record[key];
  }
  console.error(JSON.stringify(record));
}
