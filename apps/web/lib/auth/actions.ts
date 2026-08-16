"use server";

import { redirect } from "next/navigation";
import { createClient } from "@/lib/supabase/server";
import { sanitizeNextPath, resolvePostLoginDestination } from "@/lib/auth/redirect";
import { getAuthenticatedContext, toPostLoginAccess } from "@/lib/auth/context";
import { getPublicEnv } from "@/lib/env/public";
import { logServerError } from "@/lib/observability/log";

/**
 * A failed sign-in is only reported as a credential problem when the Auth
 * service actually rejected the credentials. Anything else (Auth
 * unreachable, rate limit, misconfigured project) previously showed the
 * same "Invalid email or password" — telling a clinician their password
 * is wrong during an outage, and leaving no record of the real cause.
 */
const CREDENTIAL_REJECTION_CODES = new Set([
  "invalid_credentials",
  "invalid_grant",
  "email_not_confirmed",
  "user_not_found",
]);

function isCredentialRejection(error: { code?: string; status?: number }): boolean {
  if (error.code) return CREDENTIAL_REJECTION_CODES.has(error.code);
  return error.status === 400;
}

export async function signInWithPassword(formData: FormData): Promise<void> {
  const email = String(formData.get("email") ?? "").trim();
  const password = String(formData.get("password") ?? "");
  const next = sanitizeNextPath(String(formData.get("next") ?? ""));

  if (!email || !password) {
    redirect(`/login?error=${encodeURIComponent("Email and password are required.")}&next=${encodeURIComponent(next)}`);
  }

  const supabase = await createClient();
  const { error } = await supabase.auth.signInWithPassword({ email, password });

  if (error) {
    logServerError("auth.sign_in_failed", error);
    const message = isCredentialRejection(error)
      ? "Invalid email or password."
      : "Sign-in is temporarily unavailable. Try again shortly.";
    redirect(`/login?error=${encodeURIComponent(message)}&next=${encodeURIComponent(next)}`);
  }

  // LX-1.2: a successful sign-in must never default to "/" — the
  // reported defect (mission §3.3/§23). The session cookie was just
  // set by signInWithPassword above, so getAuthenticatedContext() here
  // resolves the caller's real membership/permissions, not a stale
  // pre-login state.
  const access = await getAuthenticatedContext();
  if (access.kind === "resolution_failed") {
    // Credentials were accepted, but the membership read failed (already
    // logged). Returning to /login with a neutral message keeps the caller
    // out of /access-denied, which would claim a denial nobody decided.
    redirect(
      `/login?error=${encodeURIComponent("Sign-in could not be completed. Try again shortly.")}&next=${encodeURIComponent(next)}`
    );
  }
  redirect(resolvePostLoginDestination(next, toPostLoginAccess(access)));
}

export async function signOut(): Promise<void> {
  const supabase = await createClient();
  const { error } = await supabase.auth.signOut();
  // The redirect is unconditional — a caller who asked to sign out always
  // ends up at /login — but a server-side revocation that did not happen
  // is recorded rather than dropped.
  if (error) logServerError("auth.sign_out_failed", error);
  redirect("/login");
}

function getAppUrl(): string {
  return getPublicEnv().NEXT_PUBLIC_APP_URL;
}

/**
 * Always redirects to the same generic success message whether or not the
 * email matches an account — Supabase's resetPasswordForEmail itself does
 * not leak existence either, but this guards against ever changing that
 * without noticing (no account-enumeration oracle).
 *
 * The response stays identical on failure for the same reason; the failure
 * itself is logged, because a broken mail sender otherwise looks exactly
 * like a successful send to everyone — including whoever is on call.
 */
export async function requestPasswordReset(formData: FormData): Promise<void> {
  const email = String(formData.get("email") ?? "").trim();

  if (!email) {
    redirect(`/forgot-password?error=${encodeURIComponent("Enter your email address.")}`);
  }

  const supabase = await createClient();
  const { error } = await supabase.auth.resetPasswordForEmail(email, {
    redirectTo: `${getAppUrl()}/auth/callback?next=${encodeURIComponent("/update-password")}`,
  });
  if (error) logServerError("auth.password_reset_request_failed", error);

  redirect("/forgot-password?sent=1");
}

export async function updatePassword(formData: FormData): Promise<void> {
  const password = String(formData.get("password") ?? "");
  const confirmPassword = String(formData.get("confirmPassword") ?? "");

  if (password.length < 8) {
    redirect(`/update-password?error=${encodeURIComponent("Password must be at least 8 characters.")}`);
  }
  if (password !== confirmPassword) {
    redirect(`/update-password?error=${encodeURIComponent("Passwords do not match.")}`);
  }

  const supabase = await createClient();
  const {
    data: { user },
    error: userError,
  } = await supabase.auth.getUser();

  if (userError) logServerError("auth.get_user_failed", userError);

  if (!user) {
    redirect(`/forgot-password?error=${encodeURIComponent("Your reset link expired. Request a new one.")}`);
  }

  const { error } = await supabase.auth.updateUser({ password });

  if (error) {
    logServerError("auth.password_update_failed", error);
    redirect(`/update-password?error=${encodeURIComponent("Could not update your password. Try again.")}`);
  }

  redirect("/login?notice=" + encodeURIComponent("Password updated. Sign in with your new password."));
}
