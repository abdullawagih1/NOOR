/**
 * Shared FormData reading and error-redirect helpers for the server actions.
 *
 * Every domain's actions module used to redeclare these four helpers
 * verbatim; the semantics (trim everything, treat blank as absent, accept
 * both "on" and "true" for checkboxes, surface failures as a `?error=`
 * redirect) are a single app-wide convention, so they live here once.
 */
import { redirect } from "next/navigation";

/** Trimmed string value for `key`, or "" when absent. */
export function text(formData: FormData, key: string): string {
  return String(formData.get(key) ?? "").trim();
}

/** Trimmed string value for `key`, or undefined when absent or blank. */
export function optionalText(formData: FormData, key: string): string | undefined {
  const value = text(formData, key);
  return value.length > 0 ? value : undefined;
}

/** Checkbox semantics: HTML forms send "on", programmatic callers send "true". */
export function checkbox(formData: FormData, key: string): boolean {
  return formData.get(key) === "on" || formData.get(key) === "true";
}

/**
 * Aborts the action by redirecting back to `path` with a safe, already-mapped
 * message in the `error` query parameter — never raw database error text.
 */
export function withError(path: string, message: string): never {
  redirect(`${path}?error=${encodeURIComponent(message)}`);
}
